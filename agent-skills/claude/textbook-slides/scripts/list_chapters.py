#!/usr/bin/env python3
"""List the chapters of an EPUB or PDF textbook.

Usage:
  list_chapters.py BOOK [--json] [--sections] [--level N]

Prints one line per top-level TOC entry: [index] kind  title.
Use the index (or "ch:N", or a title substring) as the chapter selector for
extract_chapter.py. --level selects which PDF outline level counts as a chapter.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bookio import Epub, Pdf, open_book  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("book")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--sections", action="store_true", help="also show section headings")
    ap.add_argument("--level", type=int, default=1, help="PDF outline level treated as chapters (default 1)")
    a = ap.parse_args()

    book = open_book(a.book)
    chs = book.chapters(a.level) if isinstance(book, Pdf) else book.chapters()
    meta = book.metadata()
    if not chs:
        msg = ("No outline/bookmarks found in this PDF. Inspect it with `pdftotext -layout` and pass an "
               "explicit page range to extract_chapter.py with --pages START-END.")
        if a.json:
            print(json.dumps({"book": meta, "chapters": [], "warning": msg}, indent=2))
        else:
            print(msg)
        return

    if a.json:
        print(json.dumps({"book": meta, "chapters": [c.as_dict() for c in chs]}, indent=2, ensure_ascii=False))
        return

    print(f"# {meta['title']}  —  {', '.join(meta['creators'])}")
    for c in chs:
        loc = f"pp. {c.start}-{c.end}" if isinstance(book, Pdf) else c.start
        print(f"[{c.index:>3}] {c.kind:<8} {c.title}   ({loc})")
        if a.sections:
            for lvl, t, _ in c.sections:
                print(" " * (8 + 2 * lvl) + t)


if __name__ == "__main__":
    main()
