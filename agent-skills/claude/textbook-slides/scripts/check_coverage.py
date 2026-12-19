#!/usr/bin/env python3
"""Check that every figure and every labeled table in the chapter has a slide.

Usage:
  check_coverage.py MANIFEST.json --checklist              # Markdown tables for plan.md
  check_coverage.py MANIFEST.json DECK.md [DECK2.md ...]   # verify coverage

Rules checked against the deck(s):
  figure  covered when its image appears on a slide AND its number ("Fig. 3.7")
          is cited somewhere in the deck.
  table   ("Table X.Y" in the book) covered when a slide cites "Table X.Y" AND
          that slide shows a table (pipe table) or an image. A table typeset
          as an image in the book is also covered if that image is on a slide.
Unlabeled tables (page-layout tables, practice-problem grids) are listed for
information only and are not required.

Pass all parts of a split chapter together; coverage counts across every deck.
Exit status 1 if anything required is missing.

Options: --figures-only / --tables-only limit the check.
"""
import argparse
import json
import re
import sys

NUM = r"(\d+(?:[.\-–]\d+)?[a-z]?)"


def read_slides(deck_paths):
    """Return list of slides: {deck, title, text} (text includes notes)."""
    slides = []
    for d in deck_paths:
        name = d.rsplit("/", 1)[-1]
        cur = {"deck": name, "title": "(before first slide)", "text": ""}
        for line in open(d, encoding="utf-8").read().splitlines():
            m = re.match(r"^#{1,2} (.+)$", line)
            if m:
                slides.append(cur)
                cur = {"deck": name, "title": re.sub(r"\s*\{[^}]*\}\s*$", "", m.group(1)).strip(), "text": ""}
            else:
                cur["text"] += line + "\n"
        slides.append(cur)
    return slides


def visible(text):
    return re.sub(r"^:::+\s*\{?\.?notes\}?\s*$.*?^:::+\s*$", "", text, flags=re.M | re.S)


def label_num(label):
    m = re.search(NUM + r"\s*$", label or "")
    return m.group(1) if m else None


def has_table_or_image(text):
    v = visible(text)
    return bool(re.search(r"^\s*\|.*\|\s*$", v, re.M) or re.search(r"!\[[^\]]*\]\([^)]+\)", v))


def checklist(man, figs, tables, do_f, do_t):
    if do_f:
        print(f"## Figure coverage ({len(figs)} figures; every one needs a slide)\n")
        print("| Figure | Page | Caption | Slide (assertion headline) |")
        print("|---|---|---|---|")
        for f in figs:
            cap = re.sub(r"^\s*fig(?:ure)?\.?\s*[\d.\-–]+[a-z]?\s*", "", f.get("caption") or "", flags=re.I)
            print(f"| {f.get('label') or f['path']} | {f.get('page') or ''} | {cap[:70]} | |")
        print()
    if do_t:
        print(f"## Table coverage ({len(tables)} labeled tables; every one needs a slide)\n")
        print("| Table | Page | Caption | Size | Slide (assertion headline) / plan (excerpt, split, redraw) |")
        print("|---|---|---|---|---|")
        for t in tables:
            cap = re.sub(r"^\s*table\s*[\d.\-–]+\s*", "", t.get("caption") or "", flags=re.I)
            size = "image" if t.get("path") else f"{t.get('rows')}×{t.get('cols')}"
            print(f"| {t['label']} | {t.get('page') or ''} | {cap[:60]} | {size} | |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest")
    ap.add_argument("decks", nargs="*")
    ap.add_argument("--checklist", action="store_true", help="print coverage tables for plan.md")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--figures-only", action="store_true")
    g.add_argument("--tables-only", action="store_true")
    a = ap.parse_args()
    do_f, do_t = not a.tables_only, not a.figures_only

    man = json.load(open(a.manifest, encoding="utf-8"))
    figs = [f for f in man.get("figures", []) if f.get("path")]
    # one entry per labeled table (a table image may span several image files)
    tables, seen = [], {}
    for t in man.get("tables", []):
        if not t.get("label"):
            continue
        if t["label"] in seen:
            if t.get("path"):
                seen[t["label"]].setdefault("paths", []).append(t["path"])
            continue
        t = dict(t)
        t["paths"] = [t["path"]] if t.get("path") else []
        seen[t["label"]] = t
        tables.append(t)
    unlabeled = [t for t in man.get("tables", []) if not t.get("label")]

    if a.checklist or not a.decks:
        checklist(man, figs, tables, do_f, do_t)
        return

    slides = read_slides(a.decks)
    alltext = "\n".join(s["text"] + s["title"] for s in slides)
    problems = 0

    if do_f:
        print(f"FIGURES ({len(figs)})")
        missing = uncited = 0
        for f in figs:
            label = f.get("label") or f["path"]
            where = [s for s in slides if f"]({f['path']}" in visible(s["text"])]
            if not where:
                missing += 1
                print(f"  MISSING  {label:<12} {(f.get('caption') or '')[:60]}")
                continue
            num = label_num(f.get("label"))
            ok = not num or re.search(rf"fig(?:ure|s?\.)?\s*{re.escape(num)}\b", alltext, re.I)
            uncited += not ok
            print(f"  {'ok' if ok else 'UNCITED':<8} {label:<12} -> {where[0]['deck']}: {where[0]['title'][:55]}")
        print(f"  {len(figs) - missing}/{len(figs)} figures on slides; {missing} missing; "
              f"{uncited} without their figure number cited\n")
        problems += missing + uncited

    if do_t:
        print(f"TABLES ({len(tables)} labeled)")
        missing = cited_only = 0
        for t in tables:
            num = label_num(t["label"])
            cite = re.compile(rf"tables?\s*{re.escape(num)}\b", re.I) if num else None
            citing = [s for s in slides if cite and cite.search(s["title"] + "\n" + s["text"])]
            shown = [s for s in citing if has_table_or_image(s["text"])]
            img_shown = [s for s in slides if any(f"]({p}" in visible(s["text"]) for p in t["paths"])]
            where = shown or img_shown
            if where:
                print(f"  ok       {t['label']:<12} -> {where[0]['deck']}: {where[0]['title'][:55]}")
            elif citing:
                cited_only += 1
                print(f"  NO TABLE {t['label']:<12} cited on “{citing[0]['title'][:45]}” but no table/image there")
            else:
                missing += 1
                print(f"  MISSING  {t['label']:<12} {(t.get('caption') or '')[:60]}")
        print(f"  {len(tables) - missing - cited_only}/{len(tables)} tables on slides; {missing} missing; "
              f"{cited_only} cited without being shown")
        if unlabeled:
            print(f"  (info) {len(unlabeled)} unlabeled layout/practice tables not required")
        print()
        problems += missing + cited_only

    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
