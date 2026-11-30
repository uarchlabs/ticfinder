<!-- SPDX-License-Identifier: Apache-2.0                        -->
<!-- Copyright (c) 2026 Jeff Nye, uarchlabs.com                 -->
<!-- SPDX-FileCopyrightText: 2026 Jeff Nye <jeff@uarchlabs.com> -->
# Project Status -- ticfinder
```
 FILE:    PROJECT_STATUS.md
 SOURCE:  various
 STATUS:  DRAFT
 UPDATED: 2026-11-30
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
moves there in the planning update that closes it.

| #   | Item                   | Comments                                              |
|-----|------------------------|-------------------------------------------------------|
| 5   | density H1 on a thin base | TF-019 H1 holds (prec* 1.00 dense, 0.61 not dense, difference 0.39, 0.25 to 0.53), but only 25 accepted findings could be measured in the draft: 107 of 132 changed sentence after it. The dense side has 0 accepted, and about 10 would remove the difference. Recheck with the cut unchanged on blog labels harvested after TF-019, with step 12's new labels. Evidence: roadmap s.26. |
| 6   | density rule kept in two places | The paragraph split, the Poisson tail and the dense rule are in `eval/density.py` (with its selftest) and again in `tools/ticfinder.py` for `--density`, to keep ticfinder one script. They agree on the 7 final blogs (TF-019 phase 3). A change to either needs the same change in the other and a rerun of that check. `density.py analyse` and `harvest` are pinned to 572d579f6330 and need `--any-version` at a later ticfinder. |
| 7   | mined candidates not yet constructions | TF-020 (roadmap s.27) mined four groups the user chose to take further: semicolon clause joins, `every` and `no` quantifiers, a closing `verb it.` with `its` on a subject, and stacked clauses. Each needs test rows written first, a construction id and patterns, and an LR against the pool by the step 8 method before any level. Every example sentence comes from one hardware project's LLM-written specs, so a candidate may be that project's habit: check each against the blogs and the arXiv post window as well. Mining cannot find a construction marked by a missing word (H1). `eval/mine.py count` is pinned to b52f0200c5c9 and needs `--any-version` at a later ticfinder. |

---

## Open Items

| Priority | Item                                    | Status              |
|----------|-----------------------------------------|---------------------|
| low | clause-list hypothesis (`TRICOLON`): rewritten findings are mostly lists of clauses, accepted ones mostly lists of noun phrases. Found post hoc in TF-003 phase 2. Clause series: 15 of 19 rewritten, 44 of 84 accepted (prec* 0.25). Noun-phrase series: 4 rewritten, 40 accepted (prec* 0.09; only 4 rewritten, so weak). Evidence: `notes/tricolon-referent-null-2026-11-18.md`, roadmap s.10. | Untested. Test on labels harvested after 2026-11-18, with the cut fixed before looking. If it holds: a `[clausal]` subtype (no waiver moves) or a `tricolon_clausal` pattern (mutable on its own, moved waivers go stale), as in TF-003 options (a)/(b). If not: record a null result and close. |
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

