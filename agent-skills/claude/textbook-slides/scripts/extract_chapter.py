#!/usr/bin/env python3
"""Extract one chapter of an EPUB or PDF textbook into structured Markdown.

Usage:
  extract_chapter.py BOOK CHAPTER -o OUTDIR [--pages A-B] [--level N]

CHAPTER is a TOC index from list_chapters.py ("10"), a chapter number ("ch:3"),
or a unique title substring ("Transport Layer").  For a PDF without bookmarks,
pass CHAPTER as a label and --pages START-END.

Writes:
  OUTDIR/chapter.md      headings, paragraphs, lists, tables, figure links,
                         <!-- page N --> markers, [EXAMPLE]/[TABLE] tags
  OUTDIR/manifest.json   metadata, outline, figures, tables, examples,
                         key terms, page/word counts
  OUTDIR/images/         figures referenced by the chapter

The Markdown is *working material for planning slides*, not slide content:
slides must paraphrase and condense it (see references/pedagogy.md).
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bookio import Epub, Node, Pdf, open_book, parse_html, select_chapter  # noqa: E402

FIG_RE = re.compile(r"^\s*(fig(?:ure)?\.?\s*\d+[\.\-–]?\d*[a-z]?)", re.I)
TAB_RE = re.compile(r"^\s*(table\s*\d+[\.\-–]?\d*)", re.I)
EX_RE = re.compile(r"^\s*(example|worked example|exercise)\s*\d+([\.\-–]\d+)?\b", re.I)

BLOCK_TAGS = {"p", "div", "section", "article", "aside", "header", "footer", "figure", "figcaption",
              "ul", "ol", "li", "table", "blockquote", "pre", "h1", "h2", "h3", "h4", "h5", "h6",
              "dl", "dt", "dd", "hr", "body", "nav", "main"}
SKIP_TAGS = {"script", "style", "head", "title", "meta", "link"}


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def heading_level(n: Node) -> int | None:
    if re.fullmatch(r"h[1-6]", n.tag):
        return int(n.tag[1])
    c = n.cls()
    # publisher class conventions: *_ha, *_hb ... (A-head, B-head), "chapterhead", "section-title"
    m = re.search(r"(?:^|[\s_-])h([a-f])(?:$|[\s_-])", c)
    if m:
        return "abcdef".index(m.group(1)) + 2
    m = re.search(r"\b(?:head|heading|title)[-_]?([1-6])\b", c)
    if m:
        return int(m.group(1))
    return None


class EpubExtractor:
    """Linearise XHTML into Markdown blocks, remembering which ids each block holds."""

    def __init__(self, epub: Epub, outdir: str):
        self.epub = epub
        self.outdir = outdir
        self.imgdir = os.path.join(outdir, "images")
        os.makedirs(self.imgdir, exist_ok=True)
        self.blocks: list[tuple[set, str, str]] = []  # (ids, kind, markdown)
        self.pending_ids: set = set()
        self.figures, self.tables, self.examples, self.key_terms = [], [], [], []
        self.pages: list[str] = []
        self.pending_table_caps: list[str] = []
        self._skip_figures = False  # "Table X.Y ..." captions awaiting their <table>
        self.cur_file = ""

    # ---------------- inline
    def inline(self, n) -> str:
        if isinstance(n, str):
            return n
        if n.tag in SKIP_TAGS:
            return ""
        self._collect_ids(n)
        c = n.cls()
        if n.tag == "span" and "page-number" in c:
            return ""
        if n.tag == "br":
            return " "
        if n.tag == "figure" and self._skip_figures:
            return ""  # handled separately by table()
        if n.tag == "img":
            p = self.copy_image(n.attrs.get("src", ""))
            alt = squash(n.attrs.get("alt", "")) or "inline image"
            return f"![{alt}]({p})" if p else ""
        if n.tag == "math":
            alt = n.attrs.get("alttext")
            return f" `{squash(alt or n.text())}` "
        inner = "".join(self.inline(ch) for ch in n.children)
        if not inner.strip():
            return inner
        short = len(inner.strip()) <= 8  # "sub_italic" can also mean a subtitle style
        if n.tag == "sub" or (short and re.search(r"(?:^|\s)sub(?:$|[\s_-])", c)):
            return f"~{inner.strip()}~"
        if n.tag == "sup" or (short and re.search(r"(?:^|\s)sup(?:$|[\s_-])", c)):
            return f"^{inner.strip()}^"
        bold = n.tag in ("b", "strong") or re.search(r"\bbold", c)
        ital = n.tag in ("i", "em", "cite") or re.search(r"ital", c)
        if bold and ital:
            return f"***{inner.strip()}***"
        if bold:
            return f"**{inner.strip()}**"
        if ital:
            return f"*{inner.strip()}*"
        if n.tag == "code":
            return f"`{inner.strip()}`"
        return inner

    def _collect_ids(self, n: Node):
        if "id" in n.attrs:
            self.pending_ids.add(n.attrs["id"])

    def emit(self, kind: str, md: str):
        md = md.strip("\n")
        if not md.strip():
            return
        self.blocks.append((self.pending_ids, kind, md))
        self.pending_ids = set()

    # ---------------- images
    def copy_image(self, src: str) -> str | None:
        if not src or src.startswith("data:"):
            return None
        path = posixpath.normpath(posixpath.join(posixpath.dirname(self.cur_file), src))
        try:
            data = self.epub.zf.read(path)
        except KeyError:
            return None
        name = posixpath.basename(path)
        with open(os.path.join(self.imgdir, name), "wb") as f:
            f.write(data)
        return f"images/{name}"

    # ---------------- blocks
    def block(self, n, ctx=None):
        if isinstance(n, str):
            return
        if n.tag in SKIP_TAGS:
            return
        self._collect_ids(n)
        c = n.cls()

        # page markers
        pn = self._page_number(n)
        if pn:
            self.pages.append(pn)
            self.emit("page", f"<!-- page {pn} -->")
            return

        if n.tag == "figure" or (n.tag in ("p", "div") and re.search(r"\b(fg|figure|fig)\b", c)
                                 and self._find(n, "img")):
            self.figure(n)
            return

        if n.tag == "table":
            self.table(n)
            return

        lvl = heading_level(n)
        text = squash(self.inline(n))
        if lvl and text:
            if re.search(r"_kt\b|keyterm|key-term", c):
                lvl = None
            else:
                plain = re.sub(r"(?<!\\)[*~^]", "", text).strip()
                self.emit("heading", f"{'#' * min(lvl, 6)} {plain}")
                return

        if re.search(r"ea_tt|example-?title", c) or (n.tag == "p" and EX_RE.match(text) and len(text) < 40):
            self.examples.append(text)
            self.emit("example", f"**[EXAMPLE] {text}**")
            return
        if re.search(r"_kt\b|keyterm|key-term", c):
            self.key_terms.append(text)
            self.emit("keyterm", f"- {text}")
            return
        if re.search(r"(fgct|caption|tbtt|tb_tt)", c):
            if TAB_RE.match(re.sub(r"[*_]", "", text)):
                self.pending_table_caps.append(text)
            self.emit("caption", f"*{text}*")
            return
        if re.search(r"(_nm|_tt|chapter-?num|chapter-?title)\b", c) and n.tag == "p":
            return  # chapter number/title: we print the TOC title ourselves

        if n.tag in ("ul", "ol"):
            for i, li in enumerate([x for x in n.children if isinstance(x, Node) and x.tag == "li"], 1):
                # tables, figures and their captions can be nested inside a list item:
                # keep the item's own text as the bullet, and handle those as blocks
                nested = [ch for ch in li.children if isinstance(ch, Node) and self._is_nested_block(ch)]
                body = squash("".join(self.inline(ch) for ch in li.children
                                      if not (isinstance(ch, Node) and ch in nested)))
                bullet = f"{i}." if n.tag == "ol" else "-"
                self.emit("list", f"{bullet} {body}")
                for ch in nested:
                    self.block(ch)
            return

        if n.tag in ("pre",):
            self.emit("code", "```\n" + n.text().strip("\n") + "\n```")
            return

        if n.tag == "blockquote":
            self.emit("quote", "> " + text)
            return

        # containers: recurse if they hold block children, otherwise treat as paragraph
        if any(isinstance(ch, Node) and (ch.tag in BLOCK_TAGS or self._page_number(ch)) for ch in n.children) \
                or n.tag in ("section", "body", "div", "article", "#root", "html", "main", "nav", "aside"):
            buf = []
            for ch in n.children:
                if isinstance(ch, Node) and (ch.tag in BLOCK_TAGS or self._page_number(ch)):
                    if squash("".join(buf)):
                        self.emit("para", squash("".join(buf)))
                    buf = []
                    self.block(ch)
                else:
                    buf.append(self.inline(ch))
            if squash("".join(buf)):
                self.emit("para", squash("".join(buf)))
            return

        if text:
            self.emit("para", text)

    def _is_nested_block(self, n: Node) -> bool:
        if n.tag in ("table", "figure", "ul", "ol"):
            return True
        return n.tag in ("p", "div") and bool(re.search(r"fgct|caption|tbtt|tb_tt|\bfg\b", n.cls()))

    @staticmethod
    def _page_number(n: Node) -> str | None:
        if not isinstance(n, Node):
            return None
        etype = n.attrs.get("epub:type", "") + " " + n.attrs.get("role", "")
        if "pagebreak" in etype:
            return n.attrs.get("title") or n.attrs.get("aria-label") or squash(n.text()) or n.attrs.get("id")
        if "page-right" in n.cls() or "page-left" in n.cls() or n.cls() == "page-number":
            m = re.search(r"(\d+|[ivxlc]+)\s*$", squash(n.text()), re.I)
            return m.group(1) if m else None
        return None

    def _find(self, n: Node, tag: str):
        for ch in n.children:
            if isinstance(ch, Node):
                if ch.tag == tag:
                    return ch
                r = self._find(ch, tag)
                if r is not None:
                    return r
        return None

    def _find_all(self, n: Node, tag: str, out=None):
        out = [] if out is None else out
        for ch in n.children:
            if isinstance(ch, Node):
                if ch.tag == tag:
                    out.append(ch)
                self._find_all(ch, tag, out)
        return out

    def figure(self, n: Node):
        imgs = self._find_all(n, "img")
        cap_node = None
        for ch in n.children:
            if isinstance(ch, Node) and (ch.tag == "figcaption" or re.search(r"fgct|caption", ch.cls())):
                cap_node = ch
        caption = squash(self.inline(cap_node)) if cap_node is not None else ""
        if not caption:
            # caption may be the previous emitted block
            if self.blocks and self.blocks[-1][1] == "caption":
                caption = self.blocks.pop()[2].strip("*")
        self._collect_ids(n)
        cap_plain = re.sub(r"[*_]", "", caption).strip()
        tab = TAB_RE.match(cap_plain)
        if tab:
            # a table typeset as an image (caption "Table X.Y", no <table>)
            if caption in self.pending_table_caps:
                self.pending_table_caps.remove(caption)
            for img in imgs:
                p = self.copy_image(img.attrs.get("src", ""))
                if not p:
                    continue
                self.tables.append({"label": tab.group(1).strip(), "caption": cap_plain, "rows": None,
                                    "cols": None, "path": p, "page": self.pages[-1] if self.pages else None})
                self.emit("table", f"[TABLE] *{cap_plain}*\n\n![{cap_plain}]({p})")
            return
        label = (FIG_RE.match(cap_plain) or [None])[0]
        for img in imgs:
            p = self.copy_image(img.attrs.get("src", ""))
            if not p:
                continue
            alt = squash(img.attrs.get("alt", ""))
            cap_clean = re.sub(r"[*_]", "", caption)
            self.figures.append({"label": label.strip() if label else None, "caption": cap_clean,
                                 "alt": alt, "path": p, "page": self.pages[-1] if self.pages else None})
            self.emit("figure", f"![{cap_clean or alt or 'figure'}]({p})")

    def table(self, n: Node):
        # figures nested in table cells (e.g. practice-problem layouts) are pulled out
        nested_figs = self._find_all(n, "figure")
        try:
            self._skip_figures = True
            self._table_rows(n)
        finally:
            self._skip_figures = False
        for fig in nested_figs:
            self.figure(fig)

    def _table_rows(self, n: Node):
        rows = []
        for tr in self._find_all(n, "tr"):
            cells = [squash(self.inline(td)).replace("|", "\\|") for td in tr.children
                     if isinstance(td, Node) and td.tag in ("td", "th")]
            if any(cells):
                rows.append(cells)
        if not rows:
            return
        # end-of-chapter question tables (number cell + text cell) read better as lines
        trimmed = [[x for x in r if x] for r in rows]
        if all(len(r) <= 2 for r in trimmed) and any(re.match(r"^\*?\*?[A-Z]?\d+[-.]\d+", r[0]) for r in rows):
            for r in trimmed:
                self.emit("list", "- " + " ".join(r))
            return
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        md = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
        md += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        # captions can be separated from their table by a page break or a figure
        cap = self.pending_table_caps.pop(0) if self.pending_table_caps else ""
        label = TAB_RE.match(re.sub(r"[*_]", "", cap))
        self.tables.append({"label": label.group(1).strip() if label else None,
                            "caption": re.sub(r"[*_]", "", cap).strip(),
                            "rows": len(rows), "cols": width,
                            "page": self.pages[-1] if self.pages else None})
        self.emit("table", "[TABLE]\n" + "\n".join(md))

    # ---------------- run
    def run_file(self, path: str):
        self.cur_file = path
        root = parse_html(self.epub.read(path))
        body = self._find(root, "body") or root
        self.block(body)


def extract_epub(epub: Epub, ch, outdir: str):
    start_file, _, start_frag = ch.start.partition("#")
    end_file, end_frag = (None, None)
    if ch.end:
        end_file, _, end_frag = ch.end.partition("#")
    spine = epub.spine
    try:
        i0 = spine.index(start_file)
    except ValueError:
        raise SystemExit(f"{start_file} not in spine")
    i1 = spine.index(end_file) if end_file in spine else len(spine)
    files = spine[i0:i1 + 1] if end_frag else spine[i0:i1]
    if not files:
        files = [start_file]

    ex = EpubExtractor(epub, outdir)
    marks = []  # index into ex.blocks where each file begins
    for f in files:
        marks.append((f, len(ex.blocks)))
        ex.run_file(f)

    blocks = ex.blocks
    lo, hi = 0, len(blocks)
    if start_frag:
        for k, (ids, _, _) in enumerate(blocks):
            if start_frag in ids:
                lo = k
                break
    if end_frag:
        file_start = dict(marks).get(end_file, 0)
        for k in range(file_start, len(blocks)):
            if end_frag in blocks[k][0]:
                hi = k
                break
    elif end_file and end_file in dict(marks):
        hi = dict(marks)[end_file]
    blocks = blocks[lo:hi]
    return ex, blocks


# --------------------------------------------------------------------------- PDF

def extract_pdf(pdf: Pdf, start: int, end: int, outdir: str, toc_sections):
    imgdir = os.path.join(outdir, "images")
    os.makedirs(imgdir, exist_ok=True)
    blocks, figures, tables, examples = [], [], [], []
    pages = [str(p) for p in range(start, end + 1)]
    heads = {}
    for lvl, title, page in toc_sections:
        heads.setdefault(int(page), []).append((lvl, title))

    if pdf.doc is None:
        if not shutil.which("pdftotext"):
            raise SystemExit("Need PyMuPDF (pip install pymupdf) or pdftotext (poppler-utils) for PDFs.")
        txt = subprocess.run(["pdftotext", "-f", str(start), "-l", str(end), "-layout", pdf.path, "-"],
                             capture_output=True, text=True).stdout
        for k, page_txt in enumerate(txt.split("\f")):
            p = start + k
            if p > end:
                break
            blocks.append(("page", f"<!-- page {p} -->"))
            for lvl, t in heads.get(p, []):
                blocks.append(("heading", "#" * min(lvl + 1, 6) + " " + t))
            for para in re.split(r"\n\s*\n", page_txt):
                para = squash(para)
                if para:
                    _tag_pdf_para(para, p, blocks, figures, tables, examples, None)
        return blocks, figures, tables, examples, pages

    doc = pdf.doc
    # body font size = most common span size in the range
    sizes = Counter()
    for pno in range(start - 1, end):
        for b in doc[pno].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    sizes[round(s["size"])] += len(s["text"])
    body = sizes.most_common(1)[0][0] if sizes else 10
    bigger = sorted({s for s in sizes if s >= body * 1.15}, reverse=True)

    seen_xrefs = set()
    for pno in range(start - 1, end):
        page = doc[pno]
        p = pno + 1
        blocks.append(("page", f"<!-- page {p} -->"))
        toc_titles = {squash(t).lower() for _, t in heads.get(p, [])}
        for lvl, t in heads.get(p, []):
            blocks.append(("heading", "#" * min(lvl + 1, 6) + " " + t))
        last_img = None
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") == 1:
                continue
            text = squash(" ".join(s["text"] for l in b.get("lines", []) for s in l["spans"]))
            if not text:
                continue
            spans = [s for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
            size = max((round(s["size"]) for s in spans), default=body)
            is_bold = all("bold" in s["font"].lower() or (s["flags"] & 16) for s in spans)
            if text.lower() in toc_titles:
                continue
            if size in bigger and len(text) < 120:
                lvl = min(bigger.index(size) + 2, 6)
                blocks.append(("heading", "#" * lvl + " " + text))
            elif is_bold and len(text) < 80 and not FIG_RE.match(text) and not EX_RE.match(text):
                blocks.append(("heading", "#### " + text))
            else:
                last_img = _tag_pdf_para(text, p, blocks, figures, tables, examples, last_img)
        # images on the page
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                pix = pdf.fitz.Pixmap(doc, xref)
                if pix.width < 120 or pix.height < 80:
                    continue
                if pix.n - pix.alpha >= 4:
                    pix = pdf.fitz.Pixmap(pdf.fitz.csRGB, pix)
                name = f"p{p:04d}-x{xref}.png"
                pix.save(os.path.join(imgdir, name))
            except Exception:
                continue
            cap = next((f["caption"] for f in reversed(figures) if f["page"] == str(p) and not f["path"]), "")
            rec = next((f for f in reversed(figures) if f["page"] == str(p) and not f["path"]), None)
            if rec:
                rec["path"] = f"images/{name}"
            else:
                figures.append({"label": None, "caption": "", "alt": "", "path": f"images/{name}", "page": str(p)})
            blocks.append(("figure", f"![{cap or 'figure on page ' + str(p)}](images/{name})"))
    return blocks, figures, tables, examples, pages


def _tag_pdf_para(text, p, blocks, figures, tables, examples, last_img):
    if FIG_RE.match(text) and len(text) < 300:
        figures.append({"label": FIG_RE.match(text).group(1), "caption": text, "alt": "", "path": None, "page": str(p)})
        blocks.append(("caption", f"*{text}*"))
    elif TAB_RE.match(text) and len(text) < 300:
        tables.append({"label": TAB_RE.match(text).group(1), "caption": text})
        blocks.append(("caption", f"*[TABLE] {text}*"))
    elif EX_RE.match(text) and len(text) < 60:
        examples.append(text)
        blocks.append(("example", f"**[EXAMPLE] {text}**"))
    else:
        blocks.append(("para", text))
    return last_img


# --------------------------------------------------------------------------- main

def parse_range(s):
    a, _, b = s.partition("-")
    return int(a), int(b or a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("book")
    ap.add_argument("chapter")
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument("--pages", help="PDF page range START-END (overrides the outline)")
    ap.add_argument("--level", type=int, default=1, help="PDF outline level treated as chapters")
    a = ap.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    book = open_book(a.book)
    meta = book.metadata()
    key_terms = []

    if isinstance(book, Epub):
        ch = select_chapter(book.chapters(), a.chapter)
        ex, blocks = extract_epub(book, ch, a.outdir)
        kinds_md = [(k, md) for _, k, md in blocks]
        # keep only stats for blocks that survived slicing
        kept = "\n".join(md for _, md in kinds_md)
        figures = [f for f in ex.figures if f["path"] in kept]
        kept_plain = re.sub(r"[*_]", "", kept)
        tables = [t for t in ex.tables if not t["caption"] or t["caption"] in kept_plain]
        examples = [e for e in ex.examples if e in kept]
        key_terms = [k for k in ex.key_terms if f"- {k}" in kept]
        pages = [m for m in re.findall(r"<!-- page (\S+) -->", kept)]
        title = ch.title
        outline = [{"level": l, "title": t} for l, t, _ in ch.sections]
        source = {"format": "epub", "start": ch.start, "end": ch.end}
        # drop images not referenced by the kept blocks
        imgdir = os.path.join(a.outdir, "images")
        for fn in os.listdir(imgdir):
            if f"images/{fn}" not in kept:
                os.remove(os.path.join(imgdir, fn))
    else:
        if a.pages:
            start, end = parse_range(a.pages)
            title, sections = a.chapter, [(l, t, g) for l, t, g in
                                          ((l - 0, t, str(p)) for l, t, p in book.toc())
                                          if start <= int(g) <= end]
        else:
            chs = book.chapters(a.level)
            if not chs:
                raise SystemExit("PDF has no outline; pass --pages START-END")
            ch = select_chapter(chs, a.chapter)
            start, end = int(ch.start), int(ch.end)
            title, sections = ch.title, ch.sections
        kinds_md, figures, tables, examples, pages = extract_pdf(book, start, end, a.outdir, sections)
        outline = [{"level": l, "title": t} for l, t, _ in sections]
        source = {"format": "pdf", "pages": f"{start}-{end}"}

    body = []
    for kind, md in kinds_md:
        body.append(md)
    text = f"# {title}\n\n" + "\n\n".join(body) + "\n"
    with open(os.path.join(a.outdir, "chapter.md"), "w", encoding="utf-8") as f:
        f.write(text)

    words = len(re.findall(r"[A-Za-z0-9]+", re.sub(r"!\[[^\]]*\]\([^)]*\)|<!--.*?-->", "", text)))
    numeric_pages = [int(p) for p in pages if p.isdigit()]
    n_pages = (max(numeric_pages) - min(numeric_pages) + 1) if numeric_pages else max(1, round(words / 450))
    headings = [(len(m.group(1)), m.group(2)) for m in re.finditer(r"^(#{2,6}) (.+)$", text, re.M)]
    manifest = {
        "book": meta,
        "chapter": title,
        "source": source,
        "pages": {"first": pages[0] if pages else None, "last": pages[-1] if pages else None,
                  "count": n_pages, "estimated": not numeric_pages},
        "words": words,
        "outline": outline or [{"level": l, "title": t} for l, t in headings],
        "figures": figures,
        "tables": tables,
        "examples": examples,
        "key_terms": key_terms,
    }
    with open(os.path.join(a.outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"Chapter: {title}")
    print(f"  pages: {n_pages}{' (estimated)' if not numeric_pages else ''}   words: {words}")
    print(f"  sections: {len(manifest['outline'])}   figures: {len(figures)}   tables: {len(tables)}   "
          f"examples: {len(examples)}   key terms: {len(key_terms)}")
    print(f"  -> {os.path.join(a.outdir, 'chapter.md')}, manifest.json, images/")


if __name__ == "__main__":
    main()
