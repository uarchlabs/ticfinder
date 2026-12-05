<!-- SPDX-License-Identifier: Apache-2.0                       -->
<!-- Copyright (c) 2026 Jeff Nye, uarchlabs.com                -->
<!-- SPDX-FileCopyrightText: 2026 Jeff Nye <jeff@uarchlabs.com -->
# Session Handoff 001
Written by Claude Code during session 860bc742 (article editing).
Date: 2026-12-04 (session began 2026-12-03). Still open; add to this
file until the session ends.

This session edited the arXiv article draft: formal-tone review of
Sections 3 to 10, a consistency pass, figure placement, table and
reference numbering, and five new related-work citations. It also
wrote and reviewed three task files (TF-024, TF-025, TF-026) and added
two technical debt rows.

Read `planning/PROJECT_STATUS.md`, then this file, then `CLAUDE.md`,
then `eval/TICFINDER_ROADMAP.md` section 7 to restore context.

---

## What This Session Covered

**Working files.**
- The working draft is `copy_tf_article.md` at the repo root. It is
  not tracked by git. All article edits in this session went there.
- On 2026-12-04 the user copied it over `notes/tf_article.md`. Work
  continues in `copy_tf_article.md`; the user copies it to `notes/`
  from time to time.
- Backups of each editing step are in the session scratchpad
  (`/tmp/claude-1000/.../scratchpad/copy.before-*.md`). The scratchpad
  can be cleared by a reboot, so treat them as temporary.

**Way of working on the article.** The user rewrites a section toward
a formal tone and pastes reviewer comments. Claude checks each comment
against the reports and code, proposes edits in chat, and edits only
after an explicit "go" for that change. A draft passage is shown in
its context before insertion, and every reference back in it must
name its subject (the user rejected drafts where "here", "the
surveyed studies" or "the two results" pointed nowhere clear).

**Article changes, in order.**
1. Section 3.1: a 15-row construction table (plain name with the id
   under it), with a note pointing to the README's full list of 25.
2. Section 3.3: levels paragraph with the `PARTICIPIAL_TAIL` and
   `ABSTRACT_ADVERB` exceptions and the judged levels.
3. Formal-tone review of Sections 4, 5, 7, 8, 9 and 10, each checked
   against reviewer comments (LR definition in 4.3, "genuine" defined,
   held-out caveat in 5.1 and 10, zero-form counts 751 to 153, 299 of
   300 deleted findings in 8.1, and others).
4. A garden-path paragraph in 9.3 (`TRAILING_LIGHT_VERB`).
5. Consistency pass A to E and the ticfinder fixes F (semicolon joins,
   "its" subjects, participial tails). E21 and E22 were done later.
6. Figures 1 to 6 placed (5.1, 5.1, 5.2, 5.2, 8.1, 8.2), with captions
   from `images/paper/README.md` and a text reference to each. Image
   paths are `images/paper/Fn.png`, relative to the repo root.
7. E21: all 12 tables numbered in order of appearance, each with a
   caption above it. The old Table 1 is now Table 5, the old Table 2 is
   now Table 6. `images/paper/README.md` was updated to match.
8. E22: references renumbered in order of first citation.
9. New citations, each verified against the source text:
   - [28] Terčon and Dobrovoljc, survey (2.5 opening, 8.3 semicolons)
   - [34] Zamaraeva et al., "antithesis" (2.5, 5.2, 7.1, 9.1, 9.3)
   - [35] Boggia, "epanorthosis" (2.5, 7.1, 9.2)
   - [36] Shaib et al., syntactic templates (8.2, 9.1)
   The paper now has 38 references.
10. "figure" meaning a number was changed to "ratio" in three places.

**Figures.** TF-024 applied a labelling rule to the six figures.
TF-025 removed the flag coding from F1 and F4, dropped the duplicate
`tricolon` row from F3, labelled F6's stacked-clause rows by rank,
and re-placed F4's labels with leader lines. Both are committed.

**ticfinder on the article.** 122 findings at the last count
(12,587 words). The remaining findings are justified: quoted forms
("not X but Y", "rather than"), literal `TRICOLON` lists, factual
"every"/"no" claims, quoted or cited terms, and author lists and
titles in the reference list.

---

## Decisions Made This Session

### Standing rules from the user (also in memory files)
- No edit to the article or other drafts without an explicit go for
  that change. "Show me" means display only.
- No caveats or disclosures unless a specific claim needs one. The
  user calls general disclosures "self sabotage" (for example, that
  the editor is the tool's author).
- No model names for the paper's own LLM corpus. No commit SHAs in
  the paper; the release tag goes in the README.
- A task file that has run is never modified. Fixes go in a new task.
- Use "genuine" (not "real") and "parallel corrective contrast" (not
  "parallel sibling") in prose.
- Write plainly and run ticfinder on drafts. Avoid semicolon joins,
  corrective contrasts, every/no quantifiers, sentence-initial "its",
  em dashes, tricolons and zero relatives in our own prose.
- Explain internal labels in plain words.

### Terms
- "LR" is the likelihood ratio: findings per word in the LLM corpus
  over findings per word in the equal-weight spec pool.
- The corrective contrast (`CORRECTIVE_CONTRAST`) has five patterns:
  `cc_coordinated`, `cc_cleft`, `cc_parallel_sibling`,
  `cc_negated_apposition` and `cc_additive`. Zamaraeva et al.'s
  "antithesis" spans this construction and `af_rather_than`.

### Citations considered and not added
- Gonzales (2026), The Conversation: an opinion piece. Not cited;
  primary research on negation would be the right source if needed.

### Figures and format
- arXiv needs LaTeX (pandoc from markdown) with PDF, PNG or JPG
  figures. Switch `.png` to `.pdf` at conversion.
- Two-column layout is not required for arXiv. If chosen, pandoc's
  `longtable` breaks in two-column mode and tables need a filter.

### TF-026 phase 1: H1 failed, option (a) taken
TF-026 stopped after phase 1. H1 failed: the hand reading agreed with
the adapter on 12 of 20 LAMP findings and 13 of 20 Beemo findings,
against a bar of 18. All 15 disagreements were labelled deleted by
the adapter and read as rewritten.

The main cause is a bug in `best_match` in `eval/harvest.py`. The
loop sets `best = ratio(...)` whenever the quick ratio beats the
current best, so a later sentence with a high quick ratio and a low
true ratio replaces a better earlier score. The fix is
`best = max(best, ratio(...))`. The bug only moves labels from
rewritten to deleted. With it fixed, agreement would be 16 of 20 and
14 of 20. The rest are heavy rewrites below the 0.6 cut, plus a
smaller effect of difflib's autojunk on edited sentences of 200
characters or more.

The user chose option (a) and pasted these instructions into the
TF-026 session:
- Fix the match only inside `eval/external.py`, with a selftest case
  for the bug. Leave `harvest.py` unchanged. Keep the 0.6 cut and the
  autojunk default.
- Record H1 as failed, with both the unfixed (12, 13) and fixed (16,
  14) agreement counts. No redraw and no retuning.
- In phase 2, show the secondary ratio (deleted counted with
  rewritten) beside the primary one in each row. Add the median draft
  sentence length per row as a descriptive column. State the 0.6 and
  autojunk limits, and that the ratio cancels them only if they hit
  every row equally.
- H4 compares with the committed prec*, which came from the unfixed
  function, so H4 is provisional until the blogs are re-harvested.
- In phase 3, correct roadmap step 25: LAMP has writer ids (W1 to
  W18) and 11 edit categories, and Beemo's median draft-to-edit
  similarity is about 0.40. A bootstrap over LAMP writers is a later
  check.
- Add a new debt row for the `harvest.py` bug (permission given in
  the pasted instructions, beyond the task's deliverables).

Option (b), reusing `best_match` unchanged for consistency with the
blog labels, was rejected: it would keep a known error in both label
sets.

### TF-026 outcome and how to read it
TF-026 completed all three phases. Report:
`eval/external-2026-12-04.md` and `.json`, roadmap section 33.
- H1 failed (above).
- H2 failed. Only `CORRECTIVE_CONTRAST` had enough findings: 1.08
  (0.95 to 1.22) in LAMP and 1.12 (0.99 to 1.24) in Beemo. The other
  three rows were too few in both datasets.
- H3: `ABSOLUTE_QUANTIFIER` 1.36 (1.13 to 1.57) in LAMP and 1.14
  (0.99 to 1.29) in Beemo. `PRONOUN_REFERENCE` and `SEMICOLON_JOIN`
  intervals include 1, and `SEMICOLON_JOIN` is too few in Beemo.
- H4 is provisional: Spearman 0.80 on 4 constructions in LAMP, and
  too few constructions in Beemo.

Claude's review checked the fixed match in `external.py`, the
regress line, and the report for dataset text (none found). Your
pasted instructions were all carried out.

Length confound. In LAMP nearly every construction row has a ratio
between 1.03 and 1.17, whatever the construction. Sentences with a
finding are also longer: median 124 to 150 characters against 108 for
the base sentences. Long sentences are more likely both to carry a
finding and to be edited, so a ratio near 1.1 may show that editors
change long sentences, and says little about the constructions.
- For Section 6: report these datasets as unable to test the paper's
  main constructions (too few findings in fiction and short answers),
  and do not cite the ratios as weak support.
- If any number from them is wanted in the article, first run a small
  follow-on task with a length-matched base rate.

---

## Technical Debt Status After This Session

Added:
  #13 -- `BORROWED_RIGOUR` spelling: rename to `BORROWED_RIGOR`, with
         a construction-rename map and a waiver migration.
  #14 -- `by construction` phrase false positives ("construction by
         construction", "grouped by construction").

Still open, all waiting until the article's numbers are fixed:
  #12 -- `zero_object_relative` misses with a bare proper-noun subject
  #13, #14 -- as above
  #5, #9 -- wait on blog labels (step 12); TF-026 added its numbers
         for the mined constructions to #9

Added by TF-026, to fix before submission:
  #15 -- `harvest.py` `best_match` bug (see the TF-026 decisions
         above). It undercounts rewritten blog findings, so prec* and
         the article's blog label counts are low.

New minor items (no debt numbers):
  - `eval/figures.py` comments still say "Table 1 of the draft"
    (now Table 5).
  - Image paths in `notes/tf_article.md` need `../images/paper/`.

---

## Files Modified This Session

  copy_tf_article.md (untracked)
    -- all article edits above
  notes/tf_article.md
    -- user copied the working draft over it (2026-12-04)
  images/paper/README.md
    -- Table 5/6 renumbering, F6 caption wording
  planning/PROJECT_STATUS.md
    -- debt rows 13 and 14
  README.md
    -- six phrase groups incl. `HOUSE_STYLE`; CORRECTIVE_CONTRAST row
  notes/tf_article_outline.md
    -- Section 6 entry: deleted column, deletion shares
  prompts/TF-024.md, prompts/TF-025.md, prompts/TF-026.md
    -- task files (see below)
  notes/editing_flow.md (new; the user moved it from the repo root)
    -- blog editing process for clean harvest labels, with a
       provenance log
  handoffs/handoff-001.md
    -- this file

---

## Next Session

1. **Blog edits (roadmap step 12), by the user.** The full process,
   including how to treat blogs of uncertain provenance, is in
   `notes/editing_flow.md`. Edit the blog in `../pacino/blogs/`:
   harvest does not read a copy in the ticfinder repo. This feeds Section 6, debt rows
   5 and 9, and the `TRICOLON` clause-list question.
2. **TF-026** (external editor labels, LAMP and Beemo) in its own
   session. It does not depend on the blog edits or on any other open
   item. Roadmap step 25 already says where the two datasets are and
   how they are licensed. `private/` is already in `.gitignore`. Before the
   run, the user:
   - sets up the environment: spaCy with `en_core_web_md`, and
     `. tools/setup.sh` sourced (requirement 1 checks `make regress`);
   - commits `prompts/TF-026.md` so the header can record a resume
     sha, leaving out the vim swap file `prompts/.TF-026.md.swp`;
   - allows network access: LAMP comes from GitHub and Beemo from
     Hugging Face. If Hugging Face needs a login or terms acceptance,
     the task documents a manual fetch and the user runs that step.
   The task stops for the user twice: after the label check (H1) and
   after the measurements (H2 to H4). Phase 3 updates the records only
   after the user has seen the results.
   Done: TF-026 completed all three phases (see Decisions for the
   outcome and the length confound).
3. **Harvest fix task (new task file, before submission).** Fix
   `best_match` in `eval/harvest.py` with a test row first, re-harvest
   the 7 blogs, and report old and new prec* side by side. Regenerate
   `eval/labels.jsonl`. Decide there whether to turn difflib's autojunk
   off, so `harvest.py` and `external.py` change together. Then update
   the article's blog numbers in Sections 4.5 (132 accepted, 54
   rewritten, 300 deleted) and 8.1, and any text that cites prec*.
   Run it before or alongside the blog edits, so the new blogs are
   labelled with the fixed function. TF-026's H4 becomes final only
   after this. This is debt row 15.
4. **Section 6** of the article stays a placeholder until the blog
   labels (1) are in. TF-026 supplies the external-editor part, read
   as described under the length confound.
5. **Reference [3]** is still "Pacino placeholder reference". The user
   supplies the citation.
6. **Trim older references** to save space, with the user.
7. **Decide on step 24** (more LLM corpora). That decides whether debt
   rows 12 to 14 are fixed before or after submission.
8. **Fix image paths** in `notes/tf_article.md` when convenient.
9. **Submission:** pandoc to LaTeX with PDF figures; the user sets the
   README release tag and deletes `readme_v1.md`.

When renumbering references after a new citation, number them by
first citation in the body. Insert the new entry with a temporary
number, renumber the body and the list together, and then list every
citation next to its entry to check the names match.

---

## Prompt Files Created This Session

  prompts/TF-024.md  -- complete, committed (4c72f38). Figure labelling
                        rule; F6 cut to the four mined groups.
  prompts/TF-025.md  -- complete, committed (014c876). No flag coding,
                        F3 duplicate row removed, F4 labels placed.
  prompts/TF-026.md  -- complete 2026-12-04, not yet committed.
                        Roadmap step 25: external editor labels from
                        LAMP and Beemo. H1 and H2 failed, H3
                        reported, H4 provisional.
