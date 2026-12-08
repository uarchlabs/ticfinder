# Figures for the article

`eval/figures.py` (TF-023, labels TF-024 and TF-025) draws these figures. Each figure has an `.svg`, a
`.png` at 300 dpi, a `.pdf`, and a `.json` that holds every plotted value
with the source row of each value in its report. The PDFs embed their fonts as
TrueType (`pdf.fonttype` 42) and carry no creation date, so drawing again
from the same reports gives byte-identical files. All figures are 3.5
inches wide, with no text under 7 pt, and none has a title: the caption
goes in the paper.

Since 2026-12-07 the file names match the article figure numbers: F1 to F5
are Figures 1 to 5. F6 was dropped from the article on 2026-12-07, because
Table 8 reports the detectors built from its subtrees. The captions in the
article are current; the "Proposed caption" lines below are the first drafts.


```
python3 eval/figures.py draw           # all figures; or name some: draw F1 F4
python3 eval/figures.py check          # plotted values against their report rows, labels against the rule
python3 eval/figures.py selftest       # part of make regress
```

## Labelling rule

All six figures follow these rules (TF-024, revised in TF-025). `check`
tests each one.

- Construction ids are upper case and pattern names lower case. Both are
  set in monospace and spelled as the report key, as in the article's
  tables.
- In a figure that holds both constructions and patterns, a construction
  has a filled circle and a pattern an open circle, and the legend has an
  entry for each. A pattern's label has a second line naming its parent
  construction by id: `in CORRECTIVE_CONTRAST`. The id fits 7 pt at 3.5
  inches on its own line.
- The figures do not code the report's `flag` field. Table 9 of the
  article has no flag column, and the text after it says which rows read
  low and which measure vocabulary.
- A figure that plots a construction leaves out a pattern that is the
  construction's only pattern or holds all but a handful of its
  findings, as Table 9 does. The test: the pattern's LLM count and its
  pool count in "LRs: construction" and "LRs: pattern" of
  `eval/llm-lr-2026-12-03.json` are each within 1 percent of the
  construction's. A pattern with no row in "LRs: pattern" is its
  construction's only pattern. Of the 11 pattern rows, only `tricolon`
  passes the test (805 of 806 LLM findings, 4,563 of 4,569 pool
  findings). The next closest, `af_rather_than`, holds 94.5 percent of
  its construction's LLM findings and 51 percent of its pool findings.
  A pattern plotted without its construction stays, as
  `semicolon_join` does in F2 and F6.
- A mined subtree with no ticfinder pattern is labelled by its rank
  alone, under its group's header, as the stacked-clause rows of F6 are.
  The rank sits in the same column as the other rows' ranks.
- Axis titles use the article's table headers for the same quantity:
  "LR (95% CI)", "Held-out LR (95% CI)" and "arXiv change (95% CI)". A
  longer title starts with the same words.
- Legend entries use the article's words: "whole corpus", "held-out
  half", "abstracts", "bodies", "construction" and "pattern".
- The four mined groups have these plain names: "semicolon clause join",
  "\"every\" and \"no\" quantifiers", "pronoun at a clause edge" and
  "stacked clauses".

`check` prints MATCH for a figure when every plotted point, interval end
and count prints the same as its source row, and that row is a row of
the markdown report (H1). It then prints MATCH for the figure's labels when
they follow the rule above, or the labels that differ (H3).

Each figure shows aggregates only. No figure holds a sentence from any
corpus.

## F1. Likelihood ratios

- Files: `F1.svg`, `F1.png`, `F1.pdf`, `F1.json`
- Supports: Section 7.1, Table 9. Article Figure 1.
- Source: `eval/llm-lr-2026-12-03.json`, tables "LRs: construction" and
  "LRs: pattern": the 13 rows of Table 9 of the draft, fields `lr`,
  `lr_lo` and `lr_hi`. The report's `flag` field is not plotted and not
  read (TF-025).
- Proposed caption: The LR of each construction and pattern in Table 9,
  with its 95% interval, on a log scale. Filled circles are constructions
  and open circles are patterns. A pattern's label names its construction
  on a second line. The solid line at 1 and the dashed line at 3 are the
  cuts for `med` and `high`, applied to the lower end of the interval.

## F2. Whole corpus and held-out halves

- Files: `F2.svg`, `F2.png`, `F2.pdf`, `F2.json`
- Supports: Section 7.1, Table 10, and Section 6.3. Article Figure 2.
- Source: `eval/llm-lr-2026-12-03.json`. Whole-corpus LRs from "LRs:
  pattern". `SEMICOLON_JOIN` has one pattern, so the report leaves
  `semicolon_join` out of that table, and its whole-corpus LR is the
  construction row in "LRs: construction". Held-out LRs from "Held-out
  LRs" (key `SEMICOLON_JOIN|semicolon_join` for that pattern).
- Proposed caption: The LR of each pattern on the whole corpora (filled
  circles) and on the held-out halves (open squares), with 95% intervals.
  Each label names the pattern's construction on a second line. The top
  three are hand-written patterns. The other six come from the mined
  shapes of Section 6.2. Every held-out interval lies above 3.

## F3. arXiv change in abstracts and bodies

- Files: `F3.svg`, `F3.png`, `F3.pdf`, `F3.json`
- Supports: Section 7.2. Article Figure 3.
- Source: `eval/arxiv-bodies-full-2026-11-30.json`, table "Abstract
  against body": `ratio_a` (abstracts), `ratio_b` (bodies) and `inside`.
  The table has 10 rows. F3 draws the 9 construction rows. The tenth,
  the pattern `tricolon`, holds 805 of the 806 LLM findings of
  `TRICOLON` and 4,563 of its 4,569 pool findings, so it is left out
  under the labelling rule (TF-025). The arXiv ratios of `tricolon` equal
  those of `TRICOLON` at the report's precision.
- Proposed caption: The change from earlier to later arXiv papers, as a
  ratio of rates, in abstracts (squares) and in bodies (circles), with 95%
  intervals. Starred rows have a body ratio outside the abstract
  interval. For both, the body ratio is above the abstract ratio.

## F4. LR against arXiv change

- Files: `F4.svg`, `F4.png`, `F4.pdf`, `F4.json`
- Supports: Section 7.2. Article Figure 4.
- Source: `eval/llm-lr-2026-12-03.json`, the Table 9 rows of "LRs:
  construction" and "LRs: pattern": `lr`, `lr_lo`, `lr_hi`, and the
  `arxiv` ratio with its interval. The report's `flag` field is not
  plotted and not read (TF-025). `check` also compares the arXiv
  values with "Rates per text type: all, construction" and "Rates per
  text type: all, pattern" in `eval/arxiv-bodies-full-2026-11-30.json`.
- Layout (TF-025): the legend sits in one row above the plot, and the
  figure is 3.8 inches tall. Each point label is placed by hand in
  `F4_LABEL` of `eval/figures.py`. A label set away from its point has a
  thin gray leader line. `draw` measures every label against the
  interval bars, the markers, the other labels and leader lines, the
  legend and the axes, and prints the clashes it finds. It finds none.
- Proposed caption: Each row of Table 9 placed by its arXiv change (x) and
  its LR in the specifications (y), both on log scales, with 95% intervals.
  Filled circles are constructions and open circles are patterns,
  labelled with their construction. Rows in the upper right rose in
  published papers and are overused in the LLM corpus. Four rows have an
  LR below 1 in the specifications and an arXiv ratio above 1:
  `EMPHATIC_REFLEXIVE`, `PARTICIPIAL_TAIL`, `ABSTRACT_ADVERB` and
  `LLM_DICTION`. The last two measure vocabulary in this corpus (Section
  5.1). The third vocabulary row, `BORROWED_RIGOUR`, has an LR of 2.33.

## F5. Density heat strip

- Files: `F5.svg`, `F5.png`, `F5.pdf`, `F5.json`
- Supports: Sections 6.1 and 7.4. Article Figure 5.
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
- Colour bar label: "findings over expected" is kept. Section 6.1 does
  not name this ratio. The closest phrase there is findings "in excess
  of their expected count", which names a difference. The shade is a
  ratio.
- Proposed caption: One blog as first committed and as published, one cell
  per paragraph in document order. A cell's shade is the paragraph's
  findings over the count expected at the spec pool rate for its length,
  capped at 6. A white cell is a paragraph without findings. An outlined cell is a dense
  paragraph under the Poisson test of Section 6.1, which asks whether one
  construction occurs more often than chance would explain. The shade
  sums all constructions, so a short paragraph with a few findings can be
  dark and not dense. The draft has 83 paragraphs and the published
  version 95, so cells at the same position are different paragraphs. The
  draft has 10 dense paragraphs and the published version has 1.

## F6. Mined subtrees of the four chosen groups

- Files: `F6.svg`, `F6.png`, `F6.pdf`, `F6.json`
- Supports: Sections 6.2 and 6.3. Not in the article since 2026-12-07.
- Source: `eval/mine-2026-11-30.json`. The 13 rows of "Candidates:
  primary" in the four groups the user chose (roadmap section 27, "Review
  and the user's choice"): `subtree`, `heldout` and `replicates`. The
  arXiv change comes from "H3: arXiv, primary". All 13 replicate, so each
  has an arXiv point.
- Order: by group, in the order of Section 6.2, then by rank within a
  group. Each group has a header row with its plain name.
- Row labels: the rank and the ticfinder pattern built from the subtree.
  The five stacked-clause subtrees were not made into patterns, so each
  is labelled by its rank alone, under the "stacked clauses" header
  (TF-025). The mapping comes from the docstrings of the
  detectors in `tools/ticfinder.py`, which cite each TF-020 rank and
  subtree, and agrees with the article's Section 6.3 table:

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
  | 3 | `ROOT:VERB(<ccomp:VERB)` | none | none |
  | 32 | `ROOT:AUX:be(<ccomp:VERB)` | none | none |
  | 39 | `ROOT:VERB(>punct:PUNCT:., >punct:PUNCT::)` | none | none |
  | 41 | `ROOT:VERB(<ccomp:AUX:be)` | none | none |
  | 50 | `ROOT:AUX:be(<ccomp:AUX:be)` | none | none |

  Each subtree string is the `subtree` field of its rank in "Candidates:
  primary" of `eval/mine-2026-11-30.json`.
- Labels are set in DejaVu Sans Mono at 7 pt. The group headers are
  wider than the row labels, so `draw` moves both panels right until the
  widest header ends before the left panel's axis.
- Proposed caption: The 13 mined subtrees of the four groups chosen for
  detectors, by group and rank. The left panel gives each subtree's
  held-out LR and the right panel its change in arXiv papers, both with
  95% intervals. A row with
  a pattern name gives the subtree's rank and the ticfinder pattern
  built from it. The five stacked-clause rows are five subtrees of one
  group left for later work (Section 6.3), so they carry the rank alone.
  All 13 held-out intervals lie above 1, and all 13 arXiv ratios are
  above 1.
