# Figures for the article

`eval/figures.py` (TF-023, labels TF-024) draws these figures. Each figure has an `.svg`, a
`.png` at 300 dpi, a `.pdf`, and a `.json` that holds every plotted value
with the source row of each value in its report. The PDFs embed their fonts as
TrueType (`pdf.fonttype` 42) and carry no creation date, so drawing again
from the same reports gives byte-identical files. All figures are 3.5
inches wide, with no text under 7 pt, and none has a title: the caption
goes in the paper.

```
python3 eval/figures.py draw           # all figures; or name some: draw F1 F4
python3 eval/figures.py check          # plotted values against their report rows, labels against the rule
python3 eval/figures.py selftest       # part of make regress
```

## Labelling rule

All six figures follow these rules (TF-024). `check` tests each one.

- Construction ids are upper case and pattern names lower case. Both are
  set in monospace and spelled as the report key, as in the article's
  tables.
- In a figure that holds both constructions and patterns, a construction
  has a filled marker and a pattern an open one, and the legend has an
  entry for each. A pattern's label has a second line naming its parent
  construction by id: `in CORRECTIVE_CONTRAST`. The id fits 7 pt at 3.5
  inches on its own line, and it tells `TRICOLON` from `tricolon`.
- Axis titles use the article's table headers for the same quantity:
  "LR (95% CI)", "Held-out LR (95% CI)" and "arXiv change (95% CI)". A
  longer title starts with the same words.
- Legend entries use the article's words: "whole corpus", "held-out
  half", "abstracts", "bodies", "construction", "pattern", and the flag
  names "no flag", "precision flag" and "vocabulary flag".
- The four mined groups have these plain names: "semicolon clause join",
  "\"every\" and \"no\" quantifiers", "pronoun at a clause edge" and
  "stacked clauses".

`check` prints MATCH for a figure when every plotted point, interval end,
count and flag prints the same as its source row, and that row is a row of
the markdown report (H1). It then prints MATCH for the figure's labels when
they follow the rule above, or the labels that differ (H3).

Each figure shows aggregates only. No figure holds a sentence from any
corpus.

## F1. Likelihood ratios

- Files: `F1.svg`, `F1.png`, `F1.pdf`, `F1.json`
- Supports: Section 5.1, Table 1.
- Source: `eval/llm-lr-2026-12-03.json`, tables "LRs: construction" and
  "LRs: pattern": the 13 rows of Table 1 of the draft, fields `lr`,
  `lr_lo`, `lr_hi` and `flag`.
- Proposed caption: The LR of each construction and pattern in Table 1,
  with its 95% interval, on a log scale. Filled markers are constructions
  and open markers are patterns; a pattern's label names its construction
  on a second line. The marker shape gives the flag: circles have none,
  squares the precision flag and triangles the vocabulary flag. The solid
  line at 1 and the dashed line at 3 are the cuts for `med` and `high`,
  applied to the lower end of the interval.

## F2. Whole corpus and held-out halves

- Files: `F2.svg`, `F2.png`, `F2.pdf`, `F2.json`
- Supports: Section 5.1, Table 2, and Section 8.3.
- Source: `eval/llm-lr-2026-12-03.json`. Whole-corpus LRs from "LRs:
  pattern". `SEMICOLON_JOIN` has one pattern, so the report leaves
  `semicolon_join` out of that table, and its whole-corpus LR is the
  construction row in "LRs: construction". Held-out LRs from "Held-out
  LRs" (key `SEMICOLON_JOIN|semicolon_join` for that pattern).
- Proposed caption: The LR of each pattern on the whole corpora (filled
  circles) and on the held-out halves (open squares), with 95% intervals.
  Each label names the pattern's construction on a second line. The top
  three are hand-written patterns. The other six come from the mined
  shapes of Section 8.2. Every held-out interval lies above 3.

## F3. arXiv change in abstracts and bodies

- Files: `F3.svg`, `F3.png`, `F3.pdf`, `F3.json`
- Supports: Section 5.2.
- Source: `eval/arxiv-bodies-full-2026-11-30.json`, table "Abstract
  against body", all 10 rows: `ratio_a` (abstracts), `ratio_b` (bodies)
  and `inside`.
- Proposed caption: The change from earlier to later arXiv papers, as a
  ratio of rates, in abstracts (squares) and in bodies (circles), with 95%
  intervals. Filled markers are constructions. The one open pair is the
  pattern `tricolon`, one of the forms of `TRICOLON`. Starred rows have a
  body ratio outside the abstract interval. Both rose more in bodies than
  in abstracts.

## F4. LR against arXiv change

- Files: `F4.svg`, `F4.png`, `F4.pdf`, `F4.json`
- Supports: Section 5.2.
- Source: `eval/llm-lr-2026-12-03.json`, the Table 1 rows of "LRs:
  construction" and "LRs: pattern": `lr`, `lr_lo`, `lr_hi`, `flag`, and
  the `arxiv` ratio with its interval. `check` also compares the arXiv
  values with "Rates per text type: all, construction" and "Rates per
  text type: all, pattern" in `eval/arxiv-bodies-full-2026-11-30.json`.
- Proposed caption: Each row of Table 1 placed by its arXiv change (x) and
  its LR in the specifications (y), both on log scales, with 95% intervals.
  Filled markers are constructions and open markers are patterns, labelled
  with their construction. Marker shape gives the flag, as in F1. Rows in
  the upper right rose in published papers and are overused in the LLM
  corpus. The vocabulary rows and `PARTICIPIAL_TAIL` rose in papers and
  have LRs below 1 in the specifications.

## F5. Density heat strip

- Files: `F5.svg`, `F5.png`, `F5.pdf`, `F5.json`
- Supports: Section 8.1.
- Source: two ticfinder runs (`tools/ticfinder.py` sha256 94304bee9367,
  `en_core_web_md`, `--density --json --no-waivers`) on
  `blogs/BLOG_bpu_14_directed_validation.md` from `$PACINO`, read with
  `git show`: the first commit (07b7d13) and the published version
  (HEAD, 1c9f772, last changed in 3eff869). The outputs are
  `private/tf023/draft.json` and `private/tf023/final.json`, fields
  `load` and `dense` of each paragraph. `check` also compares the
  paragraph and dense counts with "H3: dense paragraphs, draft and final"
  in `eval/density-2026-11-29.json` (primary reading).
- Why this blog: of the seven harvested blogs, this one lost the most
  dense paragraphs, from 10 of 83 paragraphs to 1 of 95. The new runs give the
  same counts as the report.
- To redraw, run ticfinder on each version and write its JSON to the
  paths above, then `python3 eval/figures.py draw F5`.
- Colour bar label: "findings over expected" is kept. Section 8.1 does
  not name this ratio. The closest phrase there is findings "in excess
  of their expected count", which names a difference. The shade is a
  ratio.
- Proposed caption: One blog as first committed and as published, one cell
  per paragraph in document order. A cell's shade is the paragraph's
  findings over the count expected at the spec pool rate for its length,
  capped at 6. A white cell is a paragraph without findings. An outlined cell is a dense
  paragraph under the Poisson test of Section 8.1, which asks whether one
  construction occurs more often than chance would explain. The shade
  sums all constructions, so a short paragraph with a few findings can be
  dark and not dense. The draft has 83 paragraphs and the published
  version 95, so cells at the same position are different paragraphs. The
  draft has 10 dense paragraphs and the published version has 1.

## F6. Mined subtrees of the four chosen groups

- Files: `F6.svg`, `F6.png`, `F6.pdf`, `F6.json`
- Supports: Section 8.2 and Section 8.3.
- Source: `eval/mine-2026-11-30.json`. The 13 rows of "Candidates:
  primary" in the four groups the user chose (roadmap section 27, "Review
  and the user's choice"): `subtree`, `heldout` and `replicates`. The
  arXiv change comes from "H3: arXiv, primary". All 13 replicate, so each
  has an arXiv point.
- Order: by group, in the order of Section 8.2, then by rank within a
  group. Each group has a header row with its plain name.
- Row labels: the rank and the ticfinder pattern built from the subtree,
  where there is one. The mapping comes from the docstrings of the
  detectors in `tools/ticfinder.py`, which cite each TF-020 rank and
  subtree, and agrees with the article's Section 8.3 table:

  | Rank | Subtree | Pattern | Construction |
  |---|---|---|---|
  | 2 | `ROOT:VERB(<punct:PUNCT:;)` | `semicolon_join` | `SEMICOLON_JOIN` |
  | 23 | `ROOT:AUX:be(<punct:PUNCT:;)` | `semicolon_join` | `SEMICOLON_JOIN` |
  | 11 | `pobj:NOUN(<det:DET:every)` | `every_object` | `ABSOLUTE_QUANTIFIER` |
  | 26 | `dobj:NOUN(<det:DET:no)` | `no_object` | `ABSOLUTE_QUANTIFIER` |
  | 27 | `nsubj:NOUN(<det:DET:every)` | `every_subject` | `ABSOLUTE_QUANTIFIER` |
  | 28 | `nsubj:NOUN(<det:DET:no)` | `no_subject` | `ABSOLUTE_QUANTIFIER` |
  | 25 | `ROOT:VERB(>dobj:PRON:it, >punct:PUNCT:.)` | `closing_it` | `PRONOUN_REFERENCE` |
  | 42 | `nsubj:NOUN(<poss:PRON:its)` | `its_subject` | `PRONOUN_REFERENCE` |

  The five stacked-clause rows (ranks 3, 32, 39, 41 and 50) were left
  for later work (Section 8.3), so they are labelled by rank and a short form of the subtree:
  `ROOT:` is dropped, since every one of them is rooted at the main verb,
  `AUX:be` is written `be`, and `PUNCT:` is dropped before a punctuation
  mark. Rank 39, `ROOT:VERB(>punct:PUNCT:., >punct:PUNCT::)`, becomes
  `VERB(>punct:., >punct::)`.
- Labels are set in DejaVu Sans Mono at 7 pt. The longest, rank 39, fits
  beside both panels at 3.5 inches.
- Proposed caption: The 13 mined subtrees of the four groups chosen for
  detectors, by group and rank, with the held-out LR (left) and the
  change in arXiv papers (right), each with its 95% interval. Each row
  gives the subtree's rank and the ticfinder pattern built from it. The
  stacked-clause rows were left for later work and show a short form of
  the subtree. All 13 held-out intervals lie above 1, and all 13 arXiv
  ratios are above 1.
