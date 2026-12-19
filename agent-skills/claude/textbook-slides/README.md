# textbook-slides: editing your slides by hand

This skill turns a textbook chapter into lecture slides. This guide shows how to
change those slides yourself, without Claude.

## The one rule: edit `deck.md`, then rebuild

Each chapter folder looks like this:

```
slides/ch03/
  deck.md          <- THE SOURCE. Edit this file.
  deck.pdf         <- built from deck.md (Beamer)
  deck.pptx        <- built from deck.md (PowerPoint)
  deck.html        <- built from deck.md (reveal.js, open in a browser)
  plan.md          <- the plan Claude wrote (objectives, figure table)
  chapter.md       <- text extracted from the book (reference only)
  manifest.json    <- list of figures, tables, examples, key terms
  images/          <- the chapter's figures
```

The PDF, PPTX and HTML files are **outputs**. Rebuilding overwrites them, so any
change you make directly in PowerPoint or the PDF is lost. Make every content
change in `deck.md`.

## Quick start

1. Open `slides/ch03/deck.md` in any text editor (VS Code works well).
2. Make your change and save the file.
3. Rebuild from the project folder:

   ```bash
   bash .claude/skills/textbook-slides/scripts/build.sh slides/ch03/deck.md all
   ```

   To build just one format (faster), replace `all` with `beamer`, `pptx` or `revealjs`.
4. Open the PDF, PPTX or HTML and check the result.

## How `deck.md` is laid out

```markdown
---
title: "Chapter 3: Data-Link Layer"     <- title slide settings
author: "Your Name"
date: "1st Semester 2026–27"
aspectratio: 169                         <- 16:9 slides (use 43 for 4:3)
---

# Error Detection                        <- one #  = section divider slide

## Parity bits catch any single-bit error   <- one ## = a new slide (its title)

- Bullet point
- Another bullet
    - Indented sub-bullet (4 spaces)

::: notes
Speaker notes: what you will say. These do not appear on the slide.
:::
```

- Every `## ` line starts a new slide, and the text after it is the slide title.
- Every `# ` line makes a section divider slide.
- Leave a blank line between blocks (headings, paragraphs, lists, images).

## Common edits

### Change text

Edit the words directly. Keep slides short (about 6 bullets or 40 words at most).
If you have more to say, put it in the notes.

### Add a slide

Add a new `## Title` block where you want it:

```markdown
## Stop-and-wait wastes the link when the delay is long

- The sender idles while it waits for each acknowledgment
- Pipelining keeps several frames in flight

::: notes
Ask: what happens on a satellite link?
:::
```

### Delete a slide

Delete everything from its `## ` line up to, but not including, the next `## ` or `# ` line.

### Reorder slides

Cut a whole slide block (from its `## ` line to just before the next heading) and paste it somewhere else.

### Split a crowded slide

Add a second `## ` heading partway through the content, and give each half its own title.

### Edit speaker notes

Change the text between `::: notes` and `:::`. Notes appear:
- in **PowerPoint** in the presenter view / notes pane,
- in **reveal.js** when you press `S`,
- in the **PDF**, nowhere by default.

### Bold and italic

`**bold**` and `*italic*`. Use bold for the key term on a slide.

### Show items one at a time

Put a line containing only `. . .` (dots separated by spaces) between the parts:

```markdown
**Step 1.** Divide the data by the generator

. . .

**Step 2.** Append the remainder
```

### Math

Inline: `$d_{min} = s + 1$`. On its own line: `$$ T = \frac{L}{R} $$`

### Tables

```markdown
| Method | Detects | Corrects |
|---|---|---|
| Parity | single-bit errors | no |
| Hamming | 2-bit errors | single-bit errors |
```

### Two columns

```markdown
:::: columns
::: column
Left side text or image
:::
::: column
Right side text or image
:::
::::
```

## Working with figures

A figure line looks like this:

```markdown
![Short description of what the figure shows](images/img3-7.jpg){height=60%}

Source: Author, *Book Title*, 6th ed., Fig. 3.7
```

- **Text in the square brackets** is the caption and the alt text for screen readers. Describe what to notice.
- **Make it bigger or smaller** by changing `{height=60%}`, e.g. to `{height=75%}`. You can also use `{width=80%}`. If the figure runs off the bottom of the slide, make it smaller or move the text to the notes.
- **Swap in a different figure:** change the file name. The `images/` folder holds every figure in the chapter, and `manifest.json` lists each file with its figure number.
- **Use your own image:** copy it into `images/` and refer to it the same way.
- **Keep the source line** whenever you use a figure from the book. Any line
  starting with `Source:`, `Adapted from` or `Credit:` is printed small and
  grey automatically.
- **Change the source-line size:**
  - PDF: edit `\scriptsize` in `assets/source-line.lua` (`\tiny` is smaller, `\footnotesize` larger).
  - HTML: edit `font-size: 0.45em` in `assets/reveal-fonts.html`.
  - PowerPoint: edit `--size` in `scripts/build.sh`, where it calls `postprocess_pptx.py` (the default is 10 pt).

> **All figures and tables must stay in the deck.** The skill requires every
> chapter figure, and every labeled table ("Table X.Y"), to appear on some
> slide. If you delete or move one of those slides, run the coverage check below
> to make sure nothing went missing.

## Working with tables

Each labeled table from the book needs a slide that **cites its number** and
**shows** it, either as a Markdown table or as the table image in `images/`:

```markdown
## Longer generators catch more burst errors

| Generator | Bits | Typical use |
|---|---|---|
| … | … | … |

Adapted from: Author, *Book Title*, 6th ed., Table 3.4
```

- Keep slide tables to about **6 rows × 5 columns**. For a bigger table, show
  only the rows that support the slide's point, mention in the notes that the
  full table is in the book, and label it "Adapted from …". You can also split
  it across two slides.
- Mentioning "Table 3.4" in a sentence without showing a table doesn't count.
  The coverage check reports it as `NO TABLE`.
- Some book tables were typeset as pictures. Those appear in `images/` and are
  listed in `manifest.json` with a `path`. Put the image on the slide like a
  figure, with its table number in the source line.

## Check your edits (optional but recommended)

From the project folder:

```bash
S=.claude/skills/textbook-slides/scripts

# design rules: words per slide, notes, alt text, check questions, figures
python3 $S/lint_slides.py slides/ch03/deck.md \
    --source slides/ch03/chapter.md --manifest slides/ch03/manifest.json

# every chapter figure and labeled table is on a slide (list every part if split)
python3 $S/check_coverage.py slides/ch03/manifest.json slides/ch03/deck*.md

# preview the PDF as images to spot overflow
pdftoppm -r 50 -png slides/ch03/deck.pdf slides/ch03/render/p
```

- `E` lines are problems to fix.
- `W` lines are suggestions you can ignore if you have a reason.
- If a chapter is split into several decks, add `--partial` to each `lint_slides.py` run. The coverage check across all parts takes care of figures.

## Changing the look of every deck

| To change | Edit |
|---|---|
| PDF colours, fonts, footer | `.claude/skills/textbook-slides/assets/beamer-header.tex` |
| PowerPoint theme | `assets/reference.pptx`: open it in PowerPoint, restyle the Slide Master, save it |
| HTML theme | In `scripts/build.sh`, change `-V theme=white` (other options: `black`, `simple`, `serif`, `solarized`) |
| HTML font | `.claude/skills/textbook-slides/assets/reveal-fonts.html` |
| The starting structure of new decks | `.claude/skills/textbook-slides/assets/template.md` |

### Font

All three formats use **Liberation Sans** by default:

- **PDF:** set in `beamer-header.tex`. If Liberation Sans isn't installed, it falls
  back to Arial or Arimo, which have the same letter widths. With pdflatex
  it uses Helvetica.
- **PowerPoint:** set in the theme of `assets/reference.pptx`.
- **HTML:** set in `assets/reveal-fonts.html`.

To use a different font, change `Liberation Sans` in those three places. In
`beamer-header.tex`, edit the `\IfFontExistsTF{Liberation Sans}` line. Then rebuild.
Liberation Sans is free (SIL Open Font License). On Linux it comes with the
`fonts-liberation` package. On Windows and macOS, download it from
https://github.com/liberationfonts/liberation-fonts/releases. PowerPoint on a
machine without it substitutes a similar font, usually Arial.

### PowerPoint reference file

`assets/reference.pptx` controls the PowerPoint look. Open it in PowerPoint,
edit the **Slide Master** (fonts, colours, background), and save it. Every later
`pptx` build uses it. To start over from pandoc's default (Calibri):

```bash
pandoc -o .claude/skills/textbook-slides/assets/reference.pptx --print-default-data-file reference.pptx
```

## Final touches in PowerPoint

You can polish the generated `deck.pptx` in PowerPoint (animations, slight
repositioning). Do this **last**, after all content edits are done in
`deck.md`, and save it under a different name (e.g. `deck-final.pptx`) so a
rebuild doesn't overwrite it.

## Troubleshooting

| Problem | Fix |
|---|---|
| A slide's content runs off the bottom | Split the slide, shorten the bullets, or shrink the figure (`{height=50%}`) |
| Two slides merged into one | Check that the second slide starts with `## ` (two #, then a space) on its own line |
| A list shows up as one paragraph | Put a blank line before the list |
| Notes appear on the slide | Check the opening `::: notes` and closing `:::` lines are both present |
| PDF build fails with a LaTeX error | Usually an unmatched `$` or a special character such as `%`, `&` or `#` in text. Escape it with `\` (e.g. `\%`) |
| Image not found | The path is relative to `deck.md`, e.g. `images/img3-7.jpg`. Check the file name in `images/` |
| `pandoc: command not found` | Install pandoc. You also need a LaTeX install (xelatex) for the PDF |

## Prefer to ask Claude?

You can also describe the edit in plain words, for example "in the chapter 3
deck, split the CRC slide into two and add a check question after it". Claude
edits `deck.md`, rebuilds and re-runs the checks.
