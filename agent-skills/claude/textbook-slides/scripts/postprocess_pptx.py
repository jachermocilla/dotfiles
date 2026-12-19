#!/usr/bin/env python3
"""Shrink figure source lines in a pandoc-built .pptx.

Usage: postprocess_pptx.py DECK.pptx [--size 10]

Any paragraph whose text starts with "Source:", "Adapted from" or "Credit:"
gets every run set to --size points (default 10), in grey. The file is
rewritten in place. Standard library only.
"""
import argparse
import os
import re
import tempfile
import zipfile

PARA = re.compile(r"<a:p>.*?</a:p>|<a:p .*?</a:p>", re.S)
START = re.compile(r"^\s*(Source:|Adapted from|Credit:)")


def para_text(p):
    return "".join(re.findall(r"<a:t>([^<]*)</a:t>", p))


def shrink(p, size):
    sz = str(int(size * 100))
    grey = '<a:solidFill><a:srgbClr val="555555"/></a:solidFill>'

    def fix_rpr(m):
        tag = m.group(0)
        if tag.endswith("/>"):  # <a:rPr .../>
            tag = re.sub(r'\ssz="\d+"', "", tag[:-2])
            return f'{tag} sz="{sz}">{grey}</a:rPr>'
        tag = re.sub(r'\ssz="\d+"', "", tag[:-1])
        return f'{tag} sz="{sz}">{grey}'

    # existing run properties
    p = re.sub(r"<a:rPr\b[^>]*?/?>", fix_rpr, p)
    # runs without properties
    p = re.sub(r"<a:r>(?!<a:rPr)", f'<a:r><a:rPr lang="en-US" sz="{sz}" dirty="0">{grey}</a:rPr>', p)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx")
    ap.add_argument("--size", type=float, default=10)
    a = ap.parse_args()

    zin = zipfile.ZipFile(a.pptx)
    fd, tmp = tempfile.mkstemp(suffix=".pptx", dir=os.path.dirname(os.path.abspath(a.pptx)))
    os.close(fd)
    changed = 0
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if re.match(r"ppt/slides/slide\d+\.xml$", it.filename):
                xml = data.decode("utf-8")

                def repl(m):
                    nonlocal changed
                    if START.match(para_text(m.group(0))):
                        changed += 1
                        return shrink(m.group(0), a.size)
                    return m.group(0)

                data = PARA.sub(repl, xml).encode("utf-8")
            zout.writestr(it, data)
    zin.close()
    os.replace(tmp, a.pptx)
    print(f"pptx: {changed} source line(s) set to {a.size:g} pt")


if __name__ == "__main__":
    main()
