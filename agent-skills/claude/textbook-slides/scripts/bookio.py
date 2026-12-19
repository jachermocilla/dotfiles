"""Shared helpers for reading textbooks (EPUB or PDF) chapter by chapter.

Standard library only for EPUB. PDF support uses PyMuPDF (`pymupdf`/`fitz`)
when available and falls back to the `pdftotext` CLI (poppler-utils).
"""
from __future__ import annotations

import os
import posixpath
import re
import shutil
import subprocess
import urllib.parse
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

NS = {
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "ncx": "http://www.daisy.org/z3986/2005/ncx/",
    "xhtml": "http://www.w3.org/1999/xhtml",
    "epub": "http://www.idpf.org/2007/ops",
    "cnt": "urn:oasis:names:tc:opendocument:xmlns:container",
}

FRONT_RE = re.compile(
    r"^(cover|half.?title|title|copyright|dedication|contents|brief contents|table of contents|"
    r"preface|foreword|acknowledg|about the author|trademark|list of)", re.I)
BACK_RE = re.compile(r"^(glossary|index|references|bibliography|acronyms|credits|answers)", re.I)
APPX_RE = re.compile(r"^appendix\b", re.I)
CHAP_RE = re.compile(r"^(chapter|part|unit|lesson|module)\s*\d+|^\d+[\s.:]", re.I)


def classify(title: str) -> str:
    t = title.strip()
    if FRONT_RE.search(t):
        return "front"
    if BACK_RE.search(t):
        return "back"
    if APPX_RE.search(t):
        return "appendix"
    if CHAP_RE.search(t):
        return "chapter"
    return "other"


@dataclass
class Chapter:
    index: int            # 1-based position in the top-level TOC
    title: str
    kind: str             # chapter | appendix | front | back | other
    start: str            # EPUB: "path#frag"; PDF: start page (1-based) as str
    end: str | None = None  # EPUB: next entry "path#frag"; PDF: last page
    sections: list = field(default_factory=list)  # [(level, title, target)]

    def as_dict(self):
        return {
            "index": self.index, "title": self.title, "kind": self.kind,
            "start": self.start, "end": self.end,
            "sections": [{"level": l, "title": t, "target": g} for l, t, g in self.sections],
        }


# --------------------------------------------------------------------------- EPUB

class Epub:
    def __init__(self, path: str):
        self.path = path
        self.zf = zipfile.ZipFile(path)
        container = ET.fromstring(self.zf.read("META-INF/container.xml"))
        rootfile = container.find(".//cnt:rootfile", NS).get("full-path")
        self.opf_path = rootfile
        self.opf_dir = posixpath.dirname(rootfile)
        self.opf = ET.fromstring(self.zf.read(rootfile))
        self.manifest = {}
        self.props = {}
        for item in self.opf.findall(".//opf:manifest/opf:item", NS):
            href = self._join(self.opf_dir, item.get("href"))
            self.manifest[item.get("id")] = (href, item.get("media-type"))
            self.props[item.get("id")] = item.get("properties") or ""
        self.spine = [self.manifest[i.get("idref")][0]
                      for i in self.opf.findall(".//opf:spine/opf:itemref", NS)
                      if i.get("idref") in self.manifest]

    @staticmethod
    def _join(base: str, href: str) -> str:
        href = urllib.parse.unquote(href)
        return posixpath.normpath(posixpath.join(base, href)) if base else posixpath.normpath(href)

    def metadata(self) -> dict:
        md = self.opf.find("opf:metadata", NS)
        get = lambda tag: [e.text.strip() for e in md.findall(f"dc:{tag}", NS) if e.text]
        return {
            "title": (get("title") or [""])[0],
            "creators": [c.rstrip(";").strip() for c in get("creator")],
            "publisher": (get("publisher") or [""])[0],
            "source": (get("source") or [""])[0],
        }

    def read(self, path: str) -> str:
        return self.zf.read(path).decode("utf-8", errors="replace")

    # -- TOC
    def toc(self) -> list:
        """Return nested TOC as list of (title, target, children)."""
        nav_id = next((i for i, p in self.props.items() if "nav" in p.split()), None)
        if nav_id:
            try:
                return self._toc_nav(self.manifest[nav_id][0])
            except Exception:
                pass
        ncx_id = next((i for i, (h, mt) in self.manifest.items() if mt == "application/x-dtbncx+xml"), None)
        if ncx_id:
            return self._toc_ncx(self.manifest[ncx_id][0])
        # last resort: one entry per spine document
        return [(posixpath.basename(p), p, []) for p in self.spine]

    def _toc_nav(self, nav_path: str) -> list:
        root = ET.fromstring(self.zf.read(nav_path))
        base = posixpath.dirname(nav_path)
        nav = None
        for n in root.iter(f"{{{NS['xhtml']}}}nav"):
            if n.get(f"{{{NS['epub']}}}type") == "toc":
                nav = n
                break
        if nav is None:
            raise ValueError("no toc nav")

        def walk(ol):
            out = []
            for li in ol.findall("xhtml:li", NS):
                a = li.find("xhtml:a", NS)
                if a is None:
                    a = li.find("xhtml:span", NS)
                title = " ".join("".join(a.itertext()).split()) if a is not None else ""
                href = a.get("href") if a is not None else None
                target = self._join(base, href) if href else None
                sub = li.find("xhtml:ol", NS)
                out.append((title, target, walk(sub) if sub is not None else []))
            return out

        return walk(nav.find("xhtml:ol", NS))

    def _toc_ncx(self, ncx_path: str) -> list:
        root = ET.fromstring(self.zf.read(ncx_path))
        base = posixpath.dirname(ncx_path)

        def walk(parent):
            out = []
            for np in parent.findall("ncx:navPoint", NS):
                title = " ".join("".join(np.find("ncx:navLabel", NS).itertext()).split())
                src = np.find("ncx:content", NS).get("src")
                out.append((title, self._join(base, src), walk(np)))
            return out

        return walk(root.find("ncx:navMap", NS))

    def chapters(self) -> list[Chapter]:
        toc = self._normalise_toc(self.toc())
        chs = []
        for i, (title, target, kids) in enumerate(toc):
            nxt = toc[i + 1][1] if i + 1 < len(toc) else None
            ch = Chapter(i + 1, title, classify(title), target, nxt)

            def flat(items, level):
                for t, g, k in items:
                    ch.sections.append((level, t, g))
                    flat(k, level + 1)

            flat(kids, 2)
            chs.append(ch)
        return chs

    @staticmethod
    def _normalise_toc(toc: list) -> list:
        """Repair common TOC quirks.

        * A grouping entry ("Appendices", "Part II") whose children are the real
          units is replaced by those children.
        * A stray section ("8.5 IGMP") promoted to top level is folded back into
          the chapter it belongs to ("Chapter 8 ...").
        """
        out = []
        for title, target, kids in toc:
            if kids and re.match(r"^(appendices|appendixes|parts?\b|part\s+[ivx\d]+)", title, re.I):
                out.extend(kids)
                continue
            m = re.match(r"^(\d+)\.\d+\b", title)
            if m and out:
                prev = out[-1]
                if re.match(rf"^(chapter\s*)?{m.group(1)}\b", prev[0], re.I):
                    out[-1] = (prev[0], prev[1], prev[2] + [(title, target, kids)])
                    continue
            out.append((title, target, kids))
        return out


# --------------------------------------------------------------------------- PDF

def _fitz():
    try:
        import pymupdf as fitz  # type: ignore
        return fitz
    except ImportError:
        try:
            import fitz  # type: ignore
            return fitz
        except ImportError:
            return None


class Pdf:
    def __init__(self, path: str):
        self.path = path
        self.fitz = _fitz()
        self.doc = self.fitz.open(path) if self.fitz else None

    def metadata(self) -> dict:
        md = (self.doc.metadata or {}) if self.doc else {}
        if not md and shutil.which("pdfinfo"):
            out = subprocess.run(["pdfinfo", self.path], capture_output=True, text=True).stdout
            for line in out.splitlines():
                k, _, v = line.partition(":")
                md[k.strip().lower()] = v.strip()
        return {"title": md.get("title", "") or "", "creators": [md.get("author", "")] if md.get("author") else [],
                "publisher": "", "source": ""}

    @property
    def page_count(self) -> int:
        if self.doc:
            return self.doc.page_count
        out = subprocess.run(["pdfinfo", self.path], capture_output=True, text=True).stdout
        m = re.search(r"Pages:\s+(\d+)", out)
        return int(m.group(1)) if m else 0

    def toc(self) -> list:
        """[(level, title, page)] from PDF outline (bookmarks)."""
        if self.doc:
            return [(l, t.strip(), p) for l, t, p, *_ in self.doc.get_toc(simple=False)]
        return []

    def chapters(self, level: int = 1) -> list[Chapter]:
        toc = self.toc()
        if not toc:
            return []
        tops = [(i, t, p) for i, (l, t, p) in enumerate(toc) if l == level]
        n = self.page_count
        chs = []
        for k, (i, title, page) in enumerate(tops):
            j = tops[k + 1][0] if k + 1 < len(tops) else len(toc)
            end_page = (tops[k + 1][2] - 1) if k + 1 < len(tops) else n
            ch = Chapter(k + 1, title, classify(title), str(page), str(max(page, end_page)))
            for l, t, p in toc[i + 1:j]:
                ch.sections.append((l - level + 1, t, str(p)))
            chs.append(ch)
        return chs


def open_book(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".epub":
        return Epub(path)
    if ext == ".pdf":
        return Pdf(path)
    raise SystemExit(f"Unsupported format: {ext} (expected .epub or .pdf)")


def select_chapter(chs: list[Chapter], sel: str) -> Chapter:
    """Select by TOC index ("10"), by chapter number ("ch:3"), or by title substring."""
    if sel.isdigit():
        i = int(sel)
        for c in chs:
            if c.index == i:
                return c
        raise SystemExit(f"No TOC entry with index {i}")
    m = re.fullmatch(r"(?:ch|chapter)[:\s]*(\d+)", sel, re.I)
    if m:
        num = m.group(1)
        for c in chs:
            if re.match(rf"^(chapter\s*)?{num}\b", c.title, re.I):
                return c
        # titles without numbers ("Topic 2"): fall back to the Nth main-matter entry
        main = [c for c in chs if c.kind not in ("front", "back", "appendix")]
        if 1 <= int(num) <= len(main):
            return main[int(num) - 1]
        raise SystemExit(f"No chapter numbered {num}")
    hits = [c for c in chs if sel.lower() in c.title.lower()]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise SystemExit(f"No chapter title contains {sel!r}")
    raise SystemExit("Ambiguous selection: " + "; ".join(f"[{c.index}] {c.title}" for c in hits))


# --------------------------------------------------------------------------- tiny DOM

VOID = {"br", "img", "hr", "meta", "link", "input", "col", "area", "base", "source", "wbr"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.children = []
        self.parent = parent

    def cls(self) -> str:
        return self.attrs.get("class", "") or ""

    def text(self) -> str:
        parts = []
        for c in self.children:
            parts.append(c if isinstance(c, str) else c.text())
        return "".join(parts)


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        tag = tag.split(":")[-1].lower()
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        tag = tag.split(":")[-1].lower()
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        tag = tag.split(":")[-1].lower()
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse_html(s: str) -> Node:
    b = _Builder()
    b.feed(s)
    b.close()
    return b.root
