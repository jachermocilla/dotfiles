# Pandoc slide patterns (portable across Beamer, PPTX and reveal.js)

These patterns work with pandoc ≥ 2.9 in all three outputs, unless marked otherwise.

## Structure

```markdown
---
title: "Chapter 1: Introduction"
author: "Instructor"
aspectratio: 169        # Beamer 16:9
---

# Section divider          <- level 1 = section (Beamer section page, PPTX section-header slide)

## Slide title as an assertion   <- level 2 = one slide (build.sh uses --slide-level=2)
```

Do **not** use `---` horizontal rules to split slides. Use a level-2 heading for every slide.

## Speaker notes

```markdown
::: notes
Narration, answers, timing cues. Rendered as PPTX speaker notes, reveal.js
speaker view (press S), and Beamer \note{} (hidden unless notes are enabled).
:::
```

## Figure with caption, size and source

```markdown
![Star topology: every device links to a central hub](images/img1-5.jpg){height=62%}

[Source: Forouzan, *DCN* 6e, Fig. 1.5]{.smaller}
```
- The source line is shrunk automatically in all formats (Beamer `\scriptsize`, reveal.js 0.45em, PPTX 10 pt grey). That applies to any `[…]{.smaller}` / `[…]{.source}` span and to any paragraph starting with `Source:`, `Adapted from` or `Credit:`.
- `{height=..%}` or `{width=..%}` works in Beamer and reveal.js. PPTX scales images to the placeholder automatically.
- One figure per slide is the default. Two small figures go side by side in columns.
- Captions must describe what to notice, not just repeat the figure number.

## Two columns (figure + key points)

```markdown
:::: columns
::: {.column width="55%"}
![Alt text](images/fig.jpg)
:::
::: {.column width="45%"}
- Point that refers to the figure
- Second point
:::
::::
```
PPTX turns this into a "Two Content" slide. Keep each column short.

## Incremental reveal (worked examples, processes)

```markdown
**Step 1.** Count devices: *n* = 5

. . .

**Step 2.** Each pair needs one link: *n*(*n*−1)/2

. . .

**Answer.** 10 links
```
For a list that appears one bullet at a time, wrap it in `::: incremental` … `:::`. Use this sparingly.

## Math

Inline `$n(n-1)/2$` and display `$$ T = \frac{L}{R} $$`. Beamer renders it with LaTeX, reveal.js with MathJax, and PPTX with native equations.

## Tables

Pipe tables, at most about 5 rows × 4 columns per slide:

```markdown
| Layer | Unit of data | Address |
|---|---|---|
| Application | Message | — |
| Transport | Segment / datagram | Port |
```

## Check-your-understanding slide

```markdown
## Check your understanding

A building has 6 rooms that must all talk directly to each other. How many cables does a full mesh need?

a. 6   b. 12   c. 15   d. 30

::: notes
Answer: c (6·5/2). (d) forgets that each link is shared by two devices; (a) confuses mesh with ring.
:::
```

## Callouts and emphasis

- Use `**bold**` only for the one key term on a slide.
- Beamer and reveal.js: `::: {.block title="Definition"}` is ignored by PPTX, so prefer bold text and a plain line.
- Avoid `<span style>` and raw LaTeX. They break portability. If you must use them, use raw blocks for one format only:
  ```markdown
  ```{=latex}
  \vspace{1em}
  ```
  ```

## Things that break one or more formats

| Avoid | Why |
|---|---|
| More than one image in a slide without columns | PPTX stacks them off-slide |
| Headings deeper than `##` inside a slide | They become extra slides or bold text, inconsistently |
| Very long tables or code blocks | Beamer overflows silently (check the PNG render) |
| Raw HTML | Dropped by Beamer and PPTX |
| Unicode symbols missing from the font | Use xelatex (default in build.sh) or LaTeX math |
