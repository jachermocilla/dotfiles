#!/usr/bin/env bash
# Build a pandoc Markdown slide deck into Beamer PDF, PowerPoint, and/or reveal.js.
#
# Usage: build.sh DECK.md [beamer|pptx|revealjs|all] [OUTDIR]
#
#   beamer    -> DECK.pdf  (xelatex; falls back to pdflatex)
#   pptx      -> DECK.pptx (uses assets/reference.pptx if present)
#   revealjs  -> DECK.html (reveal.js loaded from a CDN)
#
# Images are resolved relative to the deck's directory.
set -euo pipefail

deck="${1:?usage: build.sh DECK.md [beamer|pptx|revealjs|all] [OUTDIR]}"
fmt="${2:-all}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
assets="$here/../assets"
deckdir="$(cd "$(dirname "$deck")" && pwd)"
base="$(basename "${deck%.*}")"
deck="$deckdir/$(basename "$deck")"   # absolute: the builds run from inside deckdir
outdir="${3:-$deckdir}"
mkdir -p "$outdir"
outdir="$(cd "$outdir" && pwd)"

command -v pandoc >/dev/null || { echo "pandoc not found" >&2; exit 1; }
pv="$(pandoc --version | head -1 | awk '{print $2}')"
pmaj="${pv%%.*}"; rest="${pv#*.}"; pmin="${rest%%.*}"

common=(--slide-level=2 --resource-path="$deckdir" -f markdown+fenced_divs+bracketed_spans+implicit_figures
        --lua-filter="$assets/source-line.lua")   # small figure source lines

build_beamer() {
  local engine=xelatex
  command -v xelatex >/dev/null || engine=pdflatex
  (cd "$deckdir" && pandoc "${common[@]}" -t beamer --pdf-engine="$engine" \
      -H "$assets/beamer-header.tex" -o "$outdir/$base.pdf" "$deck")
  echo "beamer   -> $outdir/$base.pdf"
}

build_pptx() {
  local ref=()
  [[ -f "$assets/reference.pptx" ]] && ref=(--reference-doc="$assets/reference.pptx")
  (cd "$deckdir" && pandoc "${common[@]}" -t pptx "${ref[@]}" -o "$outdir/$base.pptx" "$deck")
  python3 "$here/postprocess_pptx.py" "$outdir/$base.pptx" --size 10 >/dev/null   # small source lines
  echo "pptx     -> $outdir/$base.pptx"
}

build_reveal() {
  local url="https://unpkg.com/reveal.js@4.5.0"
  if (( pmaj < 2 || (pmaj == 2 && pmin < 10) )); then url="https://unpkg.com/reveal.js@3.9.2"; fi
  (cd "$deckdir" && pandoc "${common[@]}" -t revealjs -s -V revealjs-url="$url" -V theme=white \
      -V transition=none -V slideNumber=true --mathjax \
      -H "$assets/reveal-fonts.html" -o "$outdir/$base.html" "$deck")
  # images are referenced relatively; copy them next to the HTML if building elsewhere
  if [[ "$outdir" != "$deckdir" && -d "$deckdir/images" ]]; then cp -r "$deckdir/images" "$outdir/"; fi
  echo "revealjs -> $outdir/$base.html"
}

case "$fmt" in
  beamer) build_beamer ;;
  pptx) build_pptx ;;
  revealjs|reveal|html) build_reveal ;;
  all) build_beamer; build_pptx; build_reveal ;;
  *) echo "unknown format: $fmt" >&2; exit 2 ;;
esac
