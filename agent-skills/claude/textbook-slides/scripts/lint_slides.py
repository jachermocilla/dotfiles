#!/usr/bin/env python3
"""Lint a pandoc Markdown slide deck against the skill's design rules.

Usage:
  lint_slides.py DECK.md [--source chapter.md] [--manifest manifest.json]
                 [--minutes 75] [--max-words 40] [--max-bullets 6] [--strict]

Checks (W = warning, E = error):
  E  slide has more visible words than --max-words (notes excluded)
  E  slide has more than --max-bullets bullets
  E  image without alt text / caption
  E  12+ consecutive words copied verbatim from the source chapter
     (slides AND notes; rephrase, or quote a short definition and cite it)
  W  no speaker notes on a content slide
  W  title is a bare topic (<= 3 words) instead of an assertion
  W  more than 2 levels of bullet nesting
  W  no check-your-understanding slide in a 12-minute stretch
  W  deck lacks objectives / summary / review slides
  W  slide count far from the budget (~2 min per slide)
  W  figure from the book without a source citation
  E  (with --manifest) a chapter figure, or a labeled table ("Table X.Y"),
     that no slide shows; use --partial for one part of a split chapter and
     run check_coverage.py on all parts
  W  table larger than ~6 rows x 5 columns on one slide
Exit status is 1 if any errors (or any warnings with --strict).
"""
import argparse
import json
import re
import sys

NOTES_RE = re.compile(r"^:::+\s*\{?\.?notes\}?\s*$(.*?)^:::+\s*$", re.M | re.S)
CHECK_RE = re.compile(r"check (your )?understanding|quick check|think[- ]pair|poll|question|quiz|try it|your turn",
                      re.I)
SPECIAL_RE = re.compile(r"objective|outline|agenda|roadmap|summary|takeaway|review|reference|question|"
                        r"check|quiz|exercise|poll|recap|part \d|section", re.I)


def split_slides(md: str):
    md = re.sub(r"\A---\n.*?\n(---|\.\.\.)\n", "", md, flags=re.S)  # YAML metadata
    slides, cur = [], None
    in_code = False
    for line in md.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,2} ", line):
            if cur:
                slides.append(cur)
            cur = {"level": len(line.split(" ")[0]), "title": line.split(" ", 1)[1].strip(), "body": []}
        elif cur is not None:
            cur["body"].append(line)
    if cur:
        slides.append(cur)
    for s in slides:
        body = "\n".join(s["body"])
        notes = "\n".join(m.group(1) for m in NOTES_RE.finditer(body))
        visible = NOTES_RE.sub("", body)
        s.update(body=body, notes=notes.strip(), visible=visible)
        s["title"] = re.sub(r"\s*\{[^}]*\}\s*$", "", s["title"])  # drop {.attrs}
    return slides


def words(text: str):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?", " ", text)   # images
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)          # links
    text = re.sub(r"^:::.*$|^\s*\.\s\.\s\.\s*$|<!--.*?-->", " ", text, flags=re.M | re.S)
    text = re.sub(r"\$[^$]*\$", " x ", text)                      # math counts as one token
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", text)


def norm_tokens(text: str):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<!--.*?-->|[*_`~^#>|]", " ", text, flags=re.S)
    return [w.lower() for w in re.findall(r"[A-Za-z0-9]+", text)]


def ngram_set(tokens, n):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--source", help="chapter.md from extract_chapter.py (verbatim-copy check)")
    ap.add_argument("--manifest", help="manifest.json (figure citation check)")
    ap.add_argument("--minutes", type=int, default=0, help="lecture length, for the slide budget")
    ap.add_argument("--max-words", type=int, default=40)
    ap.add_argument("--max-bullets", type=int, default=6)
    ap.add_argument("--ngram", type=int, default=12)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--partial", action="store_true",
                    help="deck is one part of a split chapter: skip the all-figures check "
                         "(run check_coverage.py on all parts instead)")
    a = ap.parse_args()

    md = open(a.deck, encoding="utf-8").read()
    slides = split_slides(md)
    content = [s for s in slides if s["level"] == 2]
    errors, warns = [], []

    src_grams = set()
    if a.source:
        src_grams = ngram_set(norm_tokens(open(a.source, encoding="utf-8").read()), a.ngram)

    cites_book = bool(re.search(r"source:|adapted from|fig\.|figure \d", md, re.I))

    for i, s in enumerate(slides, 1):
        tag = f"slide {i} “{s['title'][:50]}”"
        if s["level"] == 1:
            continue
        vis = s["visible"]
        table_rows = re.findall(r"^\s*\|.*\|\s*$", vis, re.M)
        n_words = len(words(re.sub(r"^\s*\|.*\|\s*$", "", vis, flags=re.M)))
        body_rows = [r for r in table_rows if not re.match(r"^\s*\|[\s:|-]+\|\s*$", r)]
        if len(body_rows) > 7 or any(r.count("|") - 1 > 5 for r in body_rows):
            warns.append(f"{tag}: table larger than ~6 rows × 5 columns — excerpt the rows that matter or split it")
        bullets = re.findall(r"^\s*(?:[-*+]|\d+[.)])\s+", vis, re.M)
        deep = re.findall(r"^(?: {4,}|\t{2,})\s*(?:[-*+]|\d+[.)])\s+", vis, re.M)
        imgs = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", vis)
        special = bool(SPECIAL_RE.search(s["title"]))

        if n_words > a.max_words and not special:
            errors.append(f"{tag}: {n_words} visible words (max {a.max_words}) — move detail to notes or split")
        if len(bullets) > a.max_bullets:
            errors.append(f"{tag}: {len(bullets)} bullets (max {a.max_bullets})")
        for alt, path in imgs:
            if not alt.strip():
                errors.append(f"{tag}: image {path} has no alt text/caption")
        if deep:
            warns.append(f"{tag}: bullets nested more than 2 levels")
        if not s["notes"] and not special and (n_words > 8 or imgs):
            warns.append(f"{tag}: no speaker notes")
        if len(s["title"].split()) <= 3 and not special and not CHECK_RE.search(s["title"]):
            warns.append(f"{tag}: topic-style title — state the slide's main claim as a sentence")
        if imgs and a.manifest is None and not re.search(r"source|adapted|fig", vis, re.I):
            warns.append(f"{tag}: image without a source line")

        if src_grams:
            for part, label in ((vis, "slide"), (s["notes"], "notes")):
                toks = norm_tokens(part)
                hit = next((g for g in (tuple(toks[k:k + a.ngram]) for k in range(len(toks) - a.ngram + 1))
                            if g in src_grams), None)
                if hit:
                    errors.append(f"{tag}: {label} copies the textbook verbatim (“{' '.join(hit)} …”) — paraphrase")

    # deck-level structure
    titles = " | ".join(s["title"] for s in slides)
    for need, rx in (("learning objectives", r"objective|you will be able|by the end"),
                     ("summary / key takeaways", r"summary|takeaway|recap|key ideas"),
                     ("review / practice questions", r"review|practice|exercise|quiz|check")):
        if not re.search(rx, titles, re.I):
            warns.append(f"deck: no {need} slide")

    # retrieval practice spacing: ~2 min per content slide -> a check every ~6 slides
    gap, since = 6, 0
    for s in content:
        if CHECK_RE.search(s["title"]):
            since = 0
        else:
            since += 1
            if since == gap + 1:
                warns.append(f"deck: {gap}+ consecutive slides before “{s['title'][:40]}” without a check-your-"
                             f"understanding slide")

    if a.minutes:
        budget = round(a.minutes / 2)
        if not (0.7 * budget <= len(content) <= 1.3 * budget):
            warns.append(f"deck: {len(content)} slides for {a.minutes} min (budget ≈ {budget}, ±30%)")

    if a.manifest:
        man = json.load(open(a.manifest, encoding="utf-8"))
        used = set(re.findall(r"\]\((images/[^)\s]+)", md))
        figs = {f["path"]: f for f in man.get("figures", []) if f.get("path")}
        for p in used & set(figs):
            label = figs[p].get("label")
            num = re.search(r"\d+[\.\-–]?\d*[a-z]?$", label or "")
            if label and num and not re.search(rf"fig(?:ure|\.)?\s*{re.escape(num.group(0))}\b", md, re.I):
                warns.append(f"deck: {p} is {label} but the deck never cites “{label}”")
        missing = [f for p, f in figs.items() if p not in used]
        tab_cite = re.compile(r"tables?\s*(\d+(?:[.\-–]\d+)?)\b", re.I)
        shown_tables = set()
        for sl in slides:
            if re.search(r"^\s*\|.*\|\s*$|!\[[^\]]*\]\([^)]+\)", sl["visible"], re.M):
                shown_tables.update(tab_cite.findall(sl["title"] + "\n" + sl["body"]))
        tab_paths = {t.get("path") for t in man.get("tables", []) if t.get("path")}
        labeled = {}
        for t in man.get("tables", []):
            if t.get("label"):
                labeled.setdefault(t["label"], []).append(t.get("path"))
        missing_t = [lab for lab, paths in labeled.items()
                     if lab.split()[-1] not in shown_tables and not (set(paths) & used & tab_paths)]
        if missing_t and not a.partial:
            errors.append(f"deck: {len(missing_t)}/{len(labeled)} labeled tables have no slide showing them: "
                          f"{', '.join(missing_t[:12])}{' …' if len(missing_t) > 12 else ''} "
                          f"(every table needs a slide; see check_coverage.py)")
        if missing and not a.partial:
            labels = ", ".join(f.get("label") or p for f in missing[:12] for p in [f["path"]])
            errors.append(f"deck: {len(missing)}/{len(figs)} chapter figures have no slide: {labels}"
                          f"{' …' if len(missing) > 12 else ''} (every figure needs a slide; "
                          f"see check_coverage.py)")
        if used and not cites_book:
            warns.append("deck: uses textbook figures but has no source citation")

    print(f"{len(slides)} slides ({len(content)} content slides)")
    for e in errors:
        print("E", e)
    for w in warns:
        print("W", w)
    print(f"{len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors or (a.strict and warns) else 0)


if __name__ == "__main__":
    main()
