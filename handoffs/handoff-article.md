# Handoff: the ticfinder article

Written 2026-11-30, at the end of the TF-021 session. The next session
works on the white paper about ticfinder. This file says where things
stand and what to read first.

## Project state

- The roadmap is done except step 12 (`eval/TICFINDER_ROADMAP.md`,
  section 7). Step 12 waits on blog edits made with the current
  ticfinder report. Debt rows 5 and 9 wait on the same labels.
- Last commit: `da5f425 Mark the roadmap done except step 12`.
- ticfinder sha256 is 94304bee9367. The eval tables are pinned to
  d35bdf75e9fe (debt row 11, now under Future Work). The two versions
  differ only in confidence levels, so every count is the same.
- `planning/PROJECT_STATUS.md` lists open debt (rows 5, 6, 9) and a
  Future Work section (rows 8, 10, 11) that is not planned.

The roadmap does not mention the article. This file is the only link
between the two.

## Article files

- `notes/tf_article_outline.md`: the working plan. Thesis, a 10-section
  outline, claims C1 to C17 with evidence and status, gaps G1 to G7,
  data and quoting rules, planned figures, and open questions. It was
  written before TF-021 and covers TF-001 to TF-020.
- `notes/tf_article.md`: two candidate titles only. No text yet.
- `n.md` (repo root): notes from an earlier session on what is solid enough to write
  now, what a reviewer would push back on, and a suggested order.

## The author's notes in the outline

The author added `FIXME` notes and answers inside the outline. These
are decisions and questions to settle before drafting:

1. **Introduction:** many detectors score single sentences as well as
   whole documents. The contrast with detectors needs rewording.
2. **Design section:** keep it near the front only if the design is new
   or adds something to the field. The claims table may be where that
   case is made. This decides the audience.
3. **Author's specs:** the author says only one file in
   `$WRITING_SAMPLES` needs the private restriction, and most of the
   others are theirs to use. CLAUDE.md still says to treat every file
   there as private. Ask which file it is, and have CLAUDE.md updated,
   before quoting anything from `$WRITING_SAMPLES`.
4. **arXiv full texts:** the author asks whether counts-only is
   necessary. The texts carry mixed licenses. Quoting short passages
   with citation may be fine. Settle this per paper's license.
5. **Example sentences:** real and quotable sentences are preferred,
   synthetic ones only if needed.
6. **Venue:** set by how strong the contribution is. A real
   contribution means an arXiv-length paper, with blogs or white papers
   cut from it. An informal or anecdotal report means blogs or a
   workshop.
7. **Model and dates for the `pacino` corpus:** the blog generation
   session handoffs in the `$PACINO` directory hold this.
8. **Framing:** LLM prose is a new problem. Code generation got fast,
   and documentation did not speed up as much because LLM prose has
   these habits. Good open projects need good documentation, and
   ticfinder helps write it.
9. **Headline claims:** C6 for sure. The author is less sure of C10
   ("Let's talk").

## What TF-021 changed in the outline

These rows are out of date and need updating from roadmap section 28:

- **G3 and C14:** the outline calls TF-021 drafted. It is drafted and
  complete (all three phases committed). Three mined groups are now detectors
  (`SEMICOLON_JOIN`, `ABSOLUTE_QUANTIFIER`, `PRONOUN_REFERENCE`). Six
  patterns have held-out LRs of 6.42 to 11.31 (lower ends 4.28 to 8.15)
  and rose 1.31 to 3.05 times in arXiv. `closing_it` had too few
  findings to measure.
- **Blog precision:** the new constructions cannot be tested on the
  blogs yet (debt row 9), so C14 still has no editor labels.
- **Stacked clauses,** the fourth mined group, are Future Work (row 8).
- **Report dates:** the LR figures in C6 and C7 cite
  `eval/llm-lr-2026-11-29.md`. The 2026-11-30 report keeps the
  same rows. Only the shrunk LR column moved.

## Suggested first steps

1. Read CLAUDE.md, `notes/tf_article_outline.md`, `n.md` and roadmap
   sections 7 and 28.
2. Get clarity from the author on the private file (item 3 above)
   before anything else. Which file in `$WRITING_SAMPLES` must stay
   private, and may the rest be quoted? Then the author updates the
   Data handling section of CLAUDE.md to match. Until both are done,
   treat every file there as private.
3. Go through the author's notes above. Items 2, 3, 6 and 9 shape
   everything else.
4. Update the claims table and gaps for TF-021.
5. Draft the sections that do not wait on new data: introduction,
   background, design and method.
6. Decide whether the largest gap, G1 (a second LLM corpus from other
   models and writers), becomes a roadmap task.

## Rules that still apply

- No git commands that change repo state. The user commits.
- Run ticfinder on every draft (`make notes` covers `notes/*.md`) and fix or justify new findings. No
  waivers unless asked.
- Write plainly: no em dashes, no "not X but Y" framing, no
  throat-clearing.
- Explain internal labels (prec*, LR, set C, H1 and so on) in plain
  words. Never use them bare.
