<!-- SPDX-License-Identifier: Apache-2.0                        -->
<!-- Copyright (c) 2026 Jeff Nye, uarchlabs.com                 -->
<!-- SPDX-FileCopyrightText: 2026 Jeff Nye <jeff@uarchlabs.com> -->
# Project Status -- ticfinder
```
 FILE:    PROJECT_STATUS.md
 SOURCE:  various
 STATUS:  DRAFT
 UPDATED: 2026-12-04
 CONTACT: Jeff Nye
```

This contains status and technical debt for the ticfinder 
development. For the most part this is soley technical
debt.

So far there are no PA sessions associated w/ ticfinder, this is a Claude Code
only development.

---

## Module Status

This is a placeholder at present.

| Module  | Status      | Tests             | Notes                            |
|---------|-------------|-------------------|----------------------------------|
|         |             |                   |                                  |


---

## Technical Debt

Closed rows are in CLOSED_TECH_DEBT.md, with their numbers; a row
moves there in the planning update that closes it. Rows 5 and 9 wait
on step 12, which needs blog edits made with the current ticfinder.
Row 6 is a standing maintenance note. Row 16 records an article-only change to revisit. Row 15 is to be fixed before
the article is submitted. Rows 8, 10 and 11 moved to
Future Work on 2026-11-30, when the roadmap was marked done except
step 12.

| #   | Item                   | Comments                                              |
|-----|------------------------|-------------------------------------------------------|
| 5   | density H1 on a thin base | TF-019 H1 holds (prec* 1.00 dense, 0.61 not dense, difference 0.39, 0.25 to 0.53), but only 25 accepted findings could be measured in the draft: 107 of 132 changed sentence after it. The dense side has 0 accepted, and about 10 would remove the difference. Recheck with the cut unchanged on blog labels harvested after TF-019, with step 12's new labels. Evidence: roadmap s.26. |
| 6   | density rule kept in two places | The paragraph split, the Poisson tail and the dense rule are in `eval/density.py` (with its selftest) and again in `tools/ticfinder.py` for `--density`, to keep ticfinder one script. They agree on the 7 final blogs (TF-019 phase 3). A change to either needs the same change in the other and a rerun of that check. `density.py analyse` and `harvest` are pinned to 572d579f6330 and need `--any-version` at a later ticfinder. |
| 9   | new constructions untested on the blogs | TF-021 H4 could not be tested: every waiver predates `SEMICOLON_JOIN`, `ABSOLUTE_QUANTIFIER` and `PRONOUN_REFERENCE`, so none of their findings can be accepted, and the editor never saw them (13 rewritten, 0 accepted, 124 open). Retest prec* against existing constructions on blogs edited with these reported, with step 12's labels. Roadmap step 25 (TF-026) gave first editor-side numbers, as rewrite ratios against sentences with no finding: `ABSOLUTE_QUANTIFIER` 1.36 (1.13 to 1.57) in LAMP and 1.14 (0.99 to 1.29) in Beemo, `PRONOUN_REFERENCE` 1.05 and 1.15 with intervals reaching below 1, `SEMICOLON_JOIN` 0.91 (0.72 to 1.09) in LAMP and too few in Beemo. Read these ratios with care. In LAMP, 10 of 12 construction rows have a ratio between 1.03 and 1.17, whatever the construction. Sentences with a finding are longer than sentences with none: 11 of 12 LAMP construction rows have a median of 124 to 150 characters against a base of 108, and each Beemo row has 96 to 149 against 75. Editors may change long sentences more often, so a ratio near 1.1 may measure length. Cite them only after a rerun against a base rate matched for length. Those editors never saw a ticfinder report, so this does not replace step 12's labels. Evidence: roadmap s.28, s.33. |
| 12  | `zero_object_relative` misses | Missed: "the constructions this paper measures" (`md` tags `measures`, `counts` as nouns). Also missed on 2026-12-03, in article drafts: "the grammatical constructions a text contains", "several of the constructions ticfinder measures", "a register these studies do not cover". Also missed on 2026-12-03, in the Section 9 draft: "Every construction ticfinder reports" (only `ABSOLUTE_QUANTIFIER` fired, on `every`). As in "several of the constructions ticfinder measures", the clause subject is the proper noun `ticfinder`. Likely cause, from the code (2026-12-03): the pattern needs the clause subject to be a noun phrase opened by a determiner (`tools/ticfinder.py`, the subject walk before `subj_start`), so a bare proper-noun subject never matches. This is a limit of the pattern, not a parse error. A fix changes zero-form counts and the paper's LRs, so it waits until after the article's numbers are fixed. Not misses: "the constructions we measure" and "the LLM-drafted specifications we measured" have a pronoun subject, which `OBJECT_RELATIVE` skips by design (README). Related, not a construction yet: a delayed comparison noun, "apposition occurs 19.57 times and the zero object relative 14.32 times as often per word as in human specifications", rejected by the editor and written by Claude. Add test rows first. Found 2026-12-02. |
| 13  | `BORROWED_RIGOUR` spelling | The id uses the British spelling. The article prose ("borrowed rigor") and the deslop rule file (`BorrowedRigor.yml`) use American. Rename to `BORROWED_RIGOR`. The id is in `tools/ticfinder-phrases.json`, the README, the eval reports and two waiver files under `waivers/`; fingerprints hash the construction id, so the rename invalidates those waivers and needs a migration (CLAUDE.md, Conventions). `RENAMED_PATTERNS` (`tools/ticfinder.py`) maps pattern names only, as TF-010 used it for `cc_additive`. A construction rename needs the same kind of map so old reports and labels still read. Waits until after the article's numbers are fixed, since the reports and Table 1 name the id. Found 2026-12-03 in a Section 5 review. |
| 14  | `by construction` phrase false positives | The `BORROWED_RIGOUR` entry `by construction` (`tools/ticfinder-phrases.json`) matches the string anywhere. The borrowed sense is "true by construction", a claim that something holds because of how it was built. In the 2026-12-03 article draft, all five findings are a different sense: the distributive idiom "construction by construction" (lines 37, 91, 285) and "by construction" as "per construction" after a verb or noun ("counts by construction", "grouped by construction", lines 465 and 466). README line 164 has "grouped by construction" too. Possible fix: a guard that skips the phrase when `construction` comes right before it, or when a noun or a verb such as `grouped`, `sorted` or `counts` comes right before it. Add test rows first: yes for "the bound holds by construction", no for the idiom and the grouping sense. A guard changes `BORROWED_RIGOUR` counts and may change Table 1, so it waits until after the article's numbers are fixed, with row 13. Found 2026-12-03 in the article's ticfinder pass. |
| 15  | `harvest.py` `best_match` keeps a lower match | **Fix before submission.** `best_match` assigns the full difflib ratio whenever the quick ratio beats the running best, even when the full ratio is lower, so a later sentence overwrites a better earlier match. It only ever moves a finding from rewritten to deleted. It undercounts rewritten blog findings, so prec* and the article's blog label counts (Sections 4.5 and 8.1) are affected. On the TF-026 external sets a true maximum moved 807 of 2,157 deleted LAMP findings and 931 of 3,889 deleted Beemo findings to rewritten. `eval/external.py` has the fixed function; `harvest.py` was left as it is. Fix in a new task: correct the function, add a test row first, re-harvest the 7 blogs, report old and new prec* side by side, and decide there whether to turn off difflib's autojunk, which lowers the ratio for sentences of 200 or more characters. TF-026's H4 waits on it. Found 2026-12-04. Evidence: roadmap s.33. |
| 16  | `HOUSE_STYLE` left out of the article | `HOUSE_STYLE` is one of the six phrase-list groups in `tools/ticfinder-phrases.json`, present since the first commit. It holds two of the author's word preferences ("dedup", "dedupe") and shows how a user can add a group for a house style. It is not an LLM habit. On 2026-12-06 it was removed from the article (`copy_tf_article.md`), whose subject is LLM habits: the counts became 24 constructions (21 manually specified, 10 lexical) and 161 lexical patterns (134 phrase-list entries), and its Table 2 row was dropped. ticfinder, the README ("25", "six groups") and the reports still include it. It has no findings in the LLM corpus, the spec pool or the blog labels, and 14 in arXiv bodies (too few, never used), so no measured result changes. Revisit: decide whether the shipped phrase file should hold a personal group at all (ship it empty as an example, move it to a user file, or keep it), and make the README and the article agree on the count. Found 2026-12-06. |

---

## Future Work

Possible work, not planned. The roadmap is done except steps 12
and 24 (roadmap s.7). These rows keep their debt numbers.

| #   | Item                   | Comments                                              |
|-----|------------------------|-------------------------------------------------------|
| 8   | stacked clauses not yet a construction | The fourth TF-020 group (ranks 3, 32, 39, 41, 50): a clause the parser hangs as a complement of the next one with no linking word, and a colon in mid-sentence before the full stop. Held-out 4.02 to 6.15, arXiv 1.24 to 2.02 (roadmap s.27). Needs test rows first, a construction id and patterns, an H1 to H5 check as TF-021 did, and an LR against the pool before any level. |
| 10  | `semicolon_join` shape reading short | After its guards, about 13 of 16 LLM-corpus findings and 16 of 18 pool findings have the defined shape, under the 18 of 20 bar; the guard kept 13 of 15 real LLM findings (87%) and 29 of 31 overall. Left failures: `though` inside a clause, numbered series written as clauses, lists in brackets. Fix with test rows first and a fresh draw. The level is `high` from its held-out LR. Evidence: roadmap s.28. |
| 11  | eval pins behind ticfinder | `spec_baseline.py` and `llm_specs.py` pin the d35bdf75e9fe tables (TF-021 phase 2); setting levels moved ticfinder to 94304bee9367, so a report rebuild at the new sha256 needs the next rerun. Confidence does not change counts. `eval/mine.py count` stays pinned to b52f0200c5c9 (from row 7) and needs `--any-version` at a later ticfinder. TF-022 added `llm_specs.py analyse --report-only --table-sha SHA`, which reads every table at a pinned sha256; the 2026-12-03 LLM report was built with `--table-sha d35bdf75e9fe`, and its C6 whole-corpus rows equal the 2026-11-30 report. The row stays open until the next rerun. |

---

## Open Items

| Priority | Item                                    | Status              |
|----------|-----------------------------------------|---------------------|
| low | clause-list hypothesis (`TRICOLON`): rewritten findings are mostly lists of clauses, accepted ones mostly lists of noun phrases. Found post hoc in TF-003 phase 2. Clause series: 15 of 19 rewritten, 44 of 84 accepted (prec* 0.25). Noun-phrase series: 4 rewritten, 40 accepted (prec* 0.09; only 4 rewritten, so weak). Evidence: `notes/tricolon-referent-null-2026-11-18.md`, roadmap s.10. | Part of step 12, waiting on blog edits. Untested. Test on labels harvested after 2026-11-18, with the cut fixed before looking. If it holds: a `[clausal]` subtype (no waiver moves) or a `tricolon_clausal` pattern (mutable on its own, moved waivers go stale), as in TF-003 options (a)/(b). If not: record a null result and close. |
| -   | `harvest.py --by-subtype` | Closed: delivered in TF-004 with `--summary-only` (roadmap s.11). |

---

---

---

## Prompt Generation Guide

These do not exist yet for ticfinder, they will in the near future

See PROJECT_CORE.md, Prompt generation rules.
For known failure modes see ANTIPATTERNS.md.

---

### Shared planning documents

planning/PROJECT_STATUS.md    this file

