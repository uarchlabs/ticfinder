# Figures for the article

`eval/figures.py` (TF-023) draws these figures. Each figure has an `.svg`, a
`.png` at 300 dpi, a `.pdf`, and a `.json` that holds every plotted value
with the source row of each value in its report. The PDFs embed their fonts as
TrueType (`pdf.fonttype` 42) and carry no creation date, so drawing again
from the same reports gives byte-identical files. All figures are 3.5
inches wide, with no text under 7 pt, and none has a title: the caption
goes in the paper.

```
python3 eval/figures.py draw           # all figures; or name some: draw F1 F4
python3 eval/figures.py check          # compare each plotted value with its report row
python3 eval/figures.py selftest       # part of make regress
```

`check` prints MATCH for a figure when every plotted point, interval end,
count and flag prints the same as its source row, and that row is a row of
the markdown report.

Each figure shows aggregates only. No figure holds a sentence from any
corpus.

## F1. Likelihood ratios

- Files: `F1.svg`, `F1.png`, `F1.pdf`, `F1.json`
- Supports: Section 5.1, Table 1.
- Source: `eval/llm-lr-2026-12-03.json`, tables "LRs: construction" and
  "LRs: pattern": the 13 rows of Table 1 of the draft, fields `lr`,
  `lr_lo`, `lr_hi` and `flag`.
- Proposed caption: The LR of each construction and pattern in Table 1,
  with its 95% interval, on a log scale. The solid line at 1 and the
  dashed line at 3 are the cuts for `med` and `high`, applied to the lower
  end of the interval. Open squares mark the precision flag and open
  triangles the vocabulary flag.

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
  The top three are hand-written patterns. The other six come from the
  mined shapes of Section 8.2. Every held-out interval lies above 3.

## F3. arXiv change in abstracts and bodies

- Files: `F3.svg`, `F3.png`, `F3.pdf`, `F3.json`
- Supports: Section 5.2.
- Source: `eval/arxiv-bodies-full-2026-11-30.json`, table "Abstract
  against body", all 10 rows: `ratio_a` (abstracts), `ratio_b` (bodies)
  and `inside`.
- Proposed caption: The change from earlier to later arXiv papers, as a
  ratio of rates, in abstracts (open squares) and in bodies (filled
  circles), with 95% intervals. Starred rows have a body ratio outside the
  abstract interval. Both rose more in bodies than in abstracts.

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
  Rows in the upper right rose in published papers and are overused in
  the LLM corpus. The vocabulary rows and `PARTICIPIAL_TAIL` rose in
  papers and have LRs below 1 in the specifications.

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
- Proposed caption: One blog as first committed and as published, one cell
  per paragraph in document order. A cell's shade is the paragraph's
  findings over the count expected at spec pool rates, and an outlined
  cell is a dense paragraph. The draft has 10 dense paragraphs and the
  published version has 1.

## F6. Mined subtrees

- Files: `F6.svg`, `F6.png`, `F6.pdf`, `F6.json`
- Supports: Section 8.2.
- Source: `eval/mine-2026-11-30.json`. The top 50 rows of "Candidates:
  primary": `subtree`, `heldout` and `replicates`. The arXiv change comes
  from "H3: arXiv, primary", which lists only the 49 candidates that
  replicate, so rank 36 has no arXiv point. The report has no plain
  reading of each subtree, so rows are labelled by the subtree string.
  The four groups are those the user chose (roadmap section 27, "Review
  and the user's choice"): ranks 2 and 23; 11, 26, 27 and 28; 25 and 42;
  3, 32, 39, 41 and 50.
- Labels are set in Liberation Sans Narrow at 7 pt, so the longest
  subtree string fits a 3.5 inch column. No narrow monospaced TrueType
  font is installed, and a CFF font such as Latin Modern Mono embeds in
  the PDF under a TrueType label that `pdffonts` reports as a mismatch.
- Proposed caption: The 50 highest-ranked subtrees from mining, by rank,
  with the held-out ratio (left) and the change in arXiv papers (right),
  each with its 95% interval. Shaded rows are the four groups chosen for
  detectors. Rank 36 did not replicate on the held-out halves, so it has
  no arXiv ratio.
