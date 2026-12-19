# Evidence-based rules for lecture slides

Read this before planning a deck. Each rule names the research behind it, so you
can tell a hard rule from a default you may bend.

## 1. Start from outcomes (constructive alignment)

- Write **3–6 learning objectives** per lecture. Each one starts with a measurable
  verb from Bloom's revised taxonomy: Remember (*define, list*), Understand
  (*explain, compare*), Apply (*calculate, use*), Analyze (*differentiate,
  trace*), Evaluate (*justify, choose*), Create (*design*).
- Every content slide should serve at least one objective. Every objective is
  checked by at least one question in the deck.
- Aim above "Remember": at least half the objectives should be at Understand or
  higher, and technical chapters need some at Apply.

*Biggs & Tang, *Teaching for Quality Learning at University* (2011); Anderson & Krathwohl (eds.), *A Taxonomy for Learning, Teaching, and Assessing* (2001).*

## 2. Give an advance organiser

- Open with a **hook**: a question, scenario or problem that the chapter answers.
  Return to it in the summary.
- Show a **roadmap** slide, and use a section divider (`#` heading) for each
  major part. Students build a mental structure first and fill it in later.

*Ausubel, "The use of advance organizers…", J. Educ. Psychol. 51 (1960); Mayer's signaling principle.*

## 3. Manage cognitive load

Working memory is small, so remove anything that does not help learning.

| Principle (Mayer, *Multimedia Learning*, 3rd ed., 2020) | What it means on a slide |
|---|---|
| **Coherence**: leave out extraneous material | No decorative clip art, no "interesting but irrelevant" facts, no repeated logos |
| **Signaling**: highlight the essential | Assertion headline; **bold** only the key term; arrows or labels on figures |
| **Redundancy**: don't add on-screen text to narrated graphics | A figure plus a short caption, with the explanation in the **speaker notes**, not as paragraphs on the slide |
| **Spatial contiguity**: put words next to what they describe | Labels on or beside the figure, not in a separate bullet list |
| **Segmenting**: present complex material in learner-paced chunks | One idea per slide; split dense sections; use incremental reveal (`. . .`) for processes and derivations |
| **Pre-training**: teach names and characteristics first | A key-terms slide before the section that depends on them |
| **Personalization**: use a conversational style | "you", "we", and questions to the audience in titles and notes |

The textbook explains everything in prose. Your job is to **select, condense and
sequence**, not to transcribe. A slide holds at most about **6 bullets / 40
words**, and bullets nest at most 2 levels.

*Sweller, "Cognitive load during problem solving", Cognitive Science 12 (1988); Sweller, Ayres & Kalyuga, *Cognitive Load Theory* (2011).*

## 4. Assertion–evidence slide structure

- The **headline is a full-sentence claim** (≤ 2 lines). Write "A full mesh of *n*
  devices needs *n*(*n*–1)/2 links", not "Mesh topology".
- The **body is visual evidence** for the claim: a figure, diagram, table, graph or
  worked example. Use bullets only when the content really is a list.
- This design improves comprehension and recall compared with topic-and-bullets
  slides, especially for engineering content.

*Alley & Neeley, "Rethinking the design of presentation slides", Technical Communication 52 (2005); Garner & Alley, "How the design of presentation slides affects audience comprehension", Int. J. Eng. Educ. 29 (2013).*

Exceptions where a topic-style title is fine: the title slide, objectives,
roadmap, section dividers, check questions, summary, review and references.

## 5. Use worked examples, then fade them

- Turn the book's numerical or procedural examples into **worked-example slides**
  that reveal one step at a time (`. . .`).
- Change the numbers or context where you can. Then give a similar problem for
  students to try (a *faded* example) on the next check slide.
- When a chapter teaches a procedure (an algorithm, protocol exchange or
  calculation), use worked example → partially worked → independent problem.

*Sweller & Cooper (1985), Cognition and Instruction 2; Renkl & Atkinson, "Structuring the transition from example study to problem solving", Educ. Psychologist 38 (2003).*

## 6. Build in retrieval practice and active learning

- Add a **"Check your understanding"** slide about every 10–15 minutes (≈ 6
  content slides). Use one question that requires applying or explaining the
  idea. Multiple-choice questions should have plausible distractors based on
  common misconceptions. Put the answer and the reasoning in the notes.
- Vary the format: concept question, predict-the-output, think–pair–share,
  "spot the error", or a quick calculation.
- End with **review questions**: rephrase the textbook's end-of-chapter questions
  (do not copy them). Cover each objective, and go from lower to higher Bloom
  levels.

*Roediger & Karpicke, "Test-enhanced learning", Psych. Science 17 (2006); Freeman et al., "Active learning increases student performance in STEM", PNAS 111 (2014); Mazur, *Peer Instruction* (1997).*

## 7. Close the loop

- **Summary slide**: one takeaway per objective, and answer the opening hook.
- **Reading slide**: point to the textbook sections and the chapter's
  recommended reading, so students know where the full detail is.

## 8. Speaker notes carry the narration

The notes hold what the textbook explains in prose: definitions in full, the
reasoning, analogies, common misconceptions, timing cues ("~3 min"), and
answers to questions. Then the slides stay sparse without losing anything, and
the deck can be handed to another instructor.

## 9. Accessibility and legibility

- Body text should be about 24 pt or larger when projected. With the provided
  Beamer header and ≤ 40 words per slide this happens on its own, so don't shrink
  fonts to fit more.
- Every image needs meaningful alt text (`![what it shows](path)`).
- Never use colour as the only cue. The header uses an Okabe–Ito colour-blind-safe
  accent.
- Keep enough contrast. Don't put text over photos.

*W3C WCAG 2.2; Okabe & Ito, "Color Universal Design" (2008).*

## 10. Respect the source: paraphrase and attribute

- Slides and notes are **your own condensed wording**, not copies of the book.
  `lint_slides.py --source chapter.md` reports any run of 12+ words copied
  verbatim.
- A short definition may be quoted word for word when exact wording matters. Put
  it in quotation marks and add a page number.
- Every textbook figure or table you reuse gets a source line, e.g. `Source:
  Forouzan, *Data Communications and Networking*, 6e, Fig. 1.4`. Redraw a simple
  diagram (a table, a TikZ/Mermaid sketch) when that is clearer than the scan.
- Worked examples are "adapted from Example X.Y". Change the numbers when you can.
- Instructor slides that come with an adopted textbook are usually covered by
  the publisher's instructor-resource terms or by fair use or fair dealing for
  teaching. That is the instructor's decision, not the skill's. Remind the user
  if they mention posting the deck publicly.

## Slide budget heuristics

| Lecture length | Content slides (≈ 2 min each) | Check slides |
|---|---|---|
| 50 min | 20–25 | 3–4 |
| 75 min | 30–38 | 5–6 |
| 90 min | 36–45 | 6–7 |

**Figures and tables set a minimum.** Every chapter figure gets a slide, or
shares one with a closely related figure. Every labeled table is shown on a
slide too, excerpted if it is large. So a chapter needs at least as many content slides
as it has figures, plus the objectives, key-terms, check, summary and review slides.
A figure-heavy chapter (e.g. 60+ figures) therefore usually needs several lecture
decks.

For a whole chapter with no fixed lecture length, use **≈ 1 content slide per 1.5
textbook pages**. If that gives more than one lecture's worth, split the deck
into parts (`chNN-part1.md`, `chNN-part2.md`) at a major section boundary. Don't
cram it into one deck.
