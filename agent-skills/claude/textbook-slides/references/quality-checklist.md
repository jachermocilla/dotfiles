# Deck quality checklist

Work through this list after `lint_slides.py` passes, and fix anything that
fails. Report the results to the user.

## Alignment
- [ ] There are 3–6 objectives with measurable Bloom verbs, and at least half are at Understand or above.
- [ ] Every objective has at least one content slide **and** at least one check or review question.
- [ ] The summary has one takeaway per objective and answers the opening hook.

## Coverage and accuracy
- [ ] Every major (level-2) textbook section appears in the deck, or the notes say it was left out on purpose.
- [ ] **Every chapter figure is on a slide.** `check_coverage.py` reports N/N, with each figure number cited.
- [ ] **Every labeled table is on a slide**, cited by number and actually shown (in full, excerpted, split, or redrawn), and no slide table is larger than about 6 × 5.
- [ ] The key terms from the chapter's key-terms list that the objectives depend on are defined before they are used.
- [ ] Every technical claim, number and formula matches the chapter. Recompute any worked examples.
- [ ] Nothing important comes only from outside knowledge. If you add context beyond the book, say so in the notes.

## Slide design
- [ ] Content slides have assertion headlines: full-sentence claims of at most 2 lines.
- [ ] Each slide holds one idea, with at most about 6 bullets or 40 visible words and at most 2 bullet levels.
- [ ] Visual evidence (figure, table, diagram, example) is used wherever the book has it.
- [ ] Figures are large enough to read, have alt text, carry a caption saying what to notice, and cite their source.
- [ ] No decoration, no paragraphs on slides, and no text repeated between slide and figure.

## Active learning
- [ ] There is a check-your-understanding slide about every 6 content slides, with answers and distractor reasoning in the notes.
- [ ] At least one worked example (if the chapter has any) is revealed step by step, followed by a similar problem for students.
- [ ] The review questions are rephrased from the end-of-chapter material and go from lower to higher Bloom levels.

## Notes and source
- [ ] Every content slide has speaker notes: the narration, any misconception to address, and the answers.
- [ ] The wording is paraphrased: `lint_slides.py --source` reports no verbatim runs.
- [ ] The final slide points to textbook sections and recommended reading.

## Rendering (look at the PNGs)
- [ ] No text or figure overflows the frame, and nothing is clipped at the bottom.
- [ ] Figures are not stretched or blurry, and math renders correctly.
- [ ] The PPTX opens, and its notes appear in the presenter view.
