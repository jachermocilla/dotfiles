---
name: textbook-slides
description: Turn one chapter of a textbook (EPUB or PDF) into evidence-based lecture slides, written as a single pandoc Markdown source and built into Beamer PDF, PowerPoint (.pptx) and reveal.js HTML. Use when the user wants lecture slides, a slide deck, or a presentation made from a textbook chapter, a book section, or course reading ("make slides for chapter 3", "turn this chapter into a lecture", "per-chapter slides from this EPUB/PDF"). Applies multimedia-learning, cognitive-load, assertion–evidence and retrieval-practice principles, with learning objectives, check questions and speaker notes.
---

# Textbook chapter → lecture slides

You produce **one deck per chapter**: `deck.md` (pandoc Markdown) → `deck.pdf`
(Beamer), `deck.pptx` and `deck.html` (reveal.js). The default audience is an
**undergraduate lecture**, unless the user says otherwise.

Scripts live in `scripts/` next to this file, and `$SKILL` below means this
skill's directory. Requirements: Python 3, pandoc, and xelatex for Beamer. For
PDF input you also need PyMuPDF or `pdftotext`.

## Workflow

Follow these steps in order. Do the planning step before you write any slide.

### 1. Locate the chapter

```bash
python3 $SKILL/scripts/list_chapters.py BOOK.epub            # or BOOK.pdf
python3 $SKILL/scripts/list_chapters.py BOOK.pdf --sections  # show the outline
```
Pick the entry the user means. A selector can be a TOC index (`10`), a chapter
number (`ch:3`) or a unique title substring. If the PDF has no bookmarks, find
the page range with `pdftotext -f A -l B` and use `--pages`. Confirm with the
user only if the choice is ambiguous.

### 2. Extract it

```bash
python3 $SKILL/scripts/extract_chapter.py BOOK ch:3 -o slides/ch03/
```
This writes:
- `chapter.md`: headings, text, lists, tables, `![caption](images/…)` figure links, `<!-- page N -->` markers, and `[EXAMPLE]` / `[TABLE]` tags.
- `manifest.json`: page and word counts, outline, figures (label, caption, path, page), tables, examples, key terms.
- `images/`: the chapter's figures.

Read `manifest.json` first, then read `chapter.md` all the way through. Use offsets
for long chapters, but do not skip parts. **Every figure in the chapter will get a
slide** (see step 3), so view each figure image with the Read tool. You can't
write a true assertion headline for a figure you haven't seen.

### 3. Plan the deck (write `slides/ch03/plan.md`)

Read [references/pedagogy.md](references/pedagogy.md), then write a short plan
with:

1. **Audience and length.** The default is a 75-min undergraduate lecture. Set
   the slide budget from the table in pedagogy.md, or ≈ 1 content slide per 1.5
   pages. **The number of figures and tables is a floor:** budget ≥ figures + labeled tables + objectives,
   key-terms, check, summary and review slides. If the chapter needs more than
   one lecture, plan `part1`, `part2`, … split at section boundaries, and tell
   the user.
2. **3–6 learning objectives** using Bloom verbs.
3. **Hook**: the opening question or scenario.
4. **Section-by-section outline.** For each textbook section, list the
   *assertion* headlines for its slides, the evidence for each (figure no.,
   table, example or diagram), and the key terms that need pre-training.
5. **Active-learning plan**: where each check-your-understanding slide goes
   (about every 6 content slides), which examples become worked examples, and
   the review questions taken from the end-of-chapter material.
6. **Figure and table coverage tables.** Generate them with
   `python3 $SKILL/scripts/check_coverage.py slides/ch03/manifest.json --checklist`
   and fill in the slide headline for **every** figure and **every** labeled
   table ("Table X.Y"). Nothing may be left out.
   - Two closely related figures (for example "before / after", or two variants
     of one mechanism) may share one slide in columns. Every other figure gets
     its own slide.
   - For each table, note how it will be shown: in full if it is small (≤ 6 rows
     × 5 columns), as an excerpt of the rows that support the headline, split
     across slides, or redrawn as a diagram. A table may share a slide with the
     figure or example it explains.
   - Unlabeled tables in the manifest are page-layout or practice-problem grids
     and aren't required.
7. **Omissions**: text you leave out and why (for example "historical aside in
   1.6 is not tied to an objective"). Figures and labeled tables are never omitted.

When the user wants to review before you go further, or the chapter is long,
show them the plan and wait. Otherwise continue.

### 4. Write the slides (`slides/ch03/deck.md`)

Start from [assets/template.md](assets/template.md). Use the syntax in
[references/slide-patterns.md](references/slide-patterns.md). These rules are
not optional:

- `#` = section divider, `##` = one slide. **Content-slide titles are full-sentence assertions.**
- **One idea per slide.** At most 6 bullets or 40 visible words, and at most 2 bullet levels. The explanation goes in `::: notes`.
- **Every chapter figure appears on a slide**, as planned in the coverage table. The figure is the evidence and the headline states what it shows. Give it alt text, a "what to notice" caption and a source line with its number (`Source: Author, *Title*, ed., Fig. X.Y`). Use one figure per slide, except for related pairs shown in columns. If a figure is too detailed to read, give it its own slide at full height, and walk through it with `. . .` builds or in the notes. Don't drop it.
- **Every labeled table appears on a slide**, as planned in the coverage table. The slide cites it ("Table X.Y") and actually shows it, as a pipe table or as the table image the extractor produced. Keep to about 6 rows × 5 columns. For a bigger table, show the rows that support the headline in your own condensed layout, say in the notes that the full table is in the book, and label it "Adapted from …, Table X.Y". You can also split it over several slides. Don't just cite a table without showing it.
- **Show evidence** for every other slide too: a table, example or diagram that proves the headline.
- **Pre-train vocabulary.** Put a key-terms slide before a section that needs new terms.
- **Worked examples** reveal one step at a time with `. . .`. Change the numbers where you can, cite "adapted from Example X.Y", and follow up with a similar problem.
- **Check-your-understanding** slides come about every 6 content slides. Use one applied question with misconception-based distractors, and put the answer and reasoning in the notes.
- **Close** with a summary (one takeaway per objective, plus the answer to the hook), review questions (rephrased end-of-chapter items, going from lower to higher Bloom levels), and a reading slide (sections plus the chapter's recommended reading).
- **Speaker notes on every content slide**: the narration, analogies, misconceptions, timing.
- **Paraphrase.** Do not paste textbook sentences into slides or notes. A short definition may be quoted in quotation marks with a page number.
- Stay faithful to the chapter. If you add context from outside the book, flag it in the notes.

Copy nothing into `images/` by hand. Refer to the extracted files by their
relative paths.

### 5. Build

```bash
bash $SKILL/scripts/build.sh slides/ch03/deck.md all        # or beamer | pptx | revealjs
```

### 6. Review and fix (loop until clean)

```bash
python3 $SKILL/scripts/lint_slides.py slides/ch03/deck.md \
    --source slides/ch03/chapter.md --manifest slides/ch03/manifest.json --minutes 75
python3 $SKILL/scripts/check_coverage.py slides/ch03/manifest.json slides/ch03/deck*.md  # figures + tables, all parts together
pdftoppm -r 50 -png slides/ch03/deck.pdf slides/ch03/render/p   # then view the PNGs
```
- For a chapter split into parts, run lint on each part with `--partial`. `check_coverage.py` must pass on all the parts together.
- Fix every `E` error. A missing figure or table is an error: add a slide for it. Fix `W` warnings unless there is a reason not to (for example, a topic title on a deliberate definition slide).
- Look at the rendered pages. Fix overflow by splitting the slide or shrinking the figure (`{height=55%}`), never by making the font smaller.
- Go through [references/quality-checklist.md](references/quality-checklist.md).
- Rebuild after the fixes.

### 7. Report

Tell the user: where the files are, the slide count and estimated time, the
figure and table coverage (`N/N figures`, `N/N tables on slides`), the objectives, what was left out, any lint warnings you kept, and anything they
should check, such as figures that came out low-resolution or content you
flagged as going beyond the book.

## Options the user may set

| Ask | Effect |
|---|---|
| audience (intro / advanced / graduate) | Changes objective levels, pace and the slide budget. Graduate decks drop pre-training slides and add more Analyze/Evaluate questions |
| lecture length | Slide budget, and whether to split into parts |
| format | `build.sh … beamer|pptx|revealjs` |
| house style / font | Default font is Liberation Sans in all formats (`assets/beamer-header.tex`, `assets/reference.pptx` theme, `assets/reveal-fonts.html`). For a different style, edit those three files (see README.md) |
| all chapters | Repeat steps 1–7 for each chapter, one directory each (`slides/chNN/`). Plan all of them first so the objectives build on each other across chapters |

## Troubleshooting

- **The extraction misses headings or captions**: publishers use their own CSS classes. Look at a few lines of the raw XHTML (`unzip -p BOOK.epub path/chNN.xhtml | head -80`) and adjust `heading_level()` or the class regexes in `extract_chapter.py`.
- **A PDF's headings come out wrong**: the outline in `manifest.json` is the reliable source, so trust it over font-size guesses.
- **Beamer fails on a Unicode character**: build.sh uses xelatex. Otherwise replace the character with LaTeX math.
- **A figure is too small to read**: give it its own slide, crop it to the part that matters, or redraw it as a table or diagram.
