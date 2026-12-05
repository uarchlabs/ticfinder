# ticfinder: false positives and novel internals

Handoff notes from a working session, 2026-11-17. Covers a read of the
code, a first measurement of false positives from the Pacino edit history,
and a plan for reducing false positives in a way that also makes the
implementation novel.

## 1. Goal

Two linked goals:

1. **Reduce false positives.** On the Pacino blogs, most findings are
   waived, not rewritten.
2. **Make the internals and the results novel.** Go beyond a better set of
   pattern rules.

The idea that connects them: every construction ticfinder reports is
ordinary English. A construction is a tic only when **nothing in its
context licenses it**: not the document, not the register, not its density.
Today ticfinder asks *"does this sentence have shape S?"*. The question that
separates true from false positives is *"is shape S earned here?"*. No
linter or detector in the field asks the second question. Answering it with
measurement, rather than with more hand-written rules, is where the novelty
comes from.

## 2. Where ticfinder sits among AI-text detectors

Background, so the positioning is clear.

| family | mechanism | examples | weakness |
|---|---|---|---|
| zero-shot statistical | perplexity and burstiness under a reference LM; perturbation curvature; two-model cross-perplexity | DetectGPT, Binoculars | measures resemblance to model output, not authorship; formulaic human prose scores as AI |
| trained classifiers | fine-tuned transformer on labelled human/AI pairs, hard-negative mining | Pangram, GPTZero, Originality.ai | distribution shift; style-imitating AI text evades (Epoch AI, Jul 2026: up to 48% evasion on one cell) |
| watermarking | generation-time bias of token choice (green lists, SynthID tournament sampling); keyed statistical test | SynthID-Text (Gemini) | needs provider cooperation; paraphrase dilutes it |
| feature-based / stylometric | interpretable features (Biber's 67, dependency labels) plus a simple classifier | DependencyAI [AHME], Rallapalli et al. [RALL] | lower accuracy; mostly research |

ticfinder overlaps the fourth family in what it looks at, but its job is
the opposite. It marks individual sentences for an editor and names each
construction, rather than producing one probability per document. It is
not a detector-defeat tool. Fixing ticfinder findings moves neural
classifier scores only indirectly, and doesn't touch watermarks.

## 3. Code review findings (current `main`)

From reading `tools/ticfinder.py`. None of these is caught by `make regress`.

1. **Waiver ids don't cover the whole sentence.** In `analyse()` the
   context is truncated with `[:240]` before `fingerprint()` hashes it. An
   edit past character 240 of a long sentence leaves the waiver live. That
   contradicts the README's promise that changing a flagged sentence drops
   the waiver. Fix: hash the full normalised sentence and truncate only for
   display.
2. **False high-confidence em-dash hits.** `em_dash_findings` uses
   `"not" in before`, a substring test over the preceding text. "another —",
   "nothing —" and "notes —" are all labelled `pivot (not X — Y)` at high
   confidence. Fix: test tokens (`t.lower_ in {"not", "n't", "never"}`).
3. **Detector crashes are silent.** `run_construction` has
   `except Exception: continue`. A pattern that throws reports nothing,
   which is the same silent failure the `registry` test section was
   written to catch. Fix: warn on stderr, or re-raise under a `--strict`
   flag used by tests.
4. **Dead code.** `PRAGMA_RE`, `suppressed()` and `gated_words()` (the
   start of per-construction pragma regions) are never called.
   `DependencyMatcher` is imported but unused. `tools/html_report.py`
   duplicates `build_html`.
5. **Doc drift.**
   - The README says the phrase file ships five groups, but it has six
     (`HOUSE_STYLE`).
   - The README's waiver example calls `./tools/tic_finder.py`.
   - The blog's structural list omits `GAPPED_ANTITHESIS`.
   - The blog calls `figure` both "the highest confidence the tool offers"
     and "medium". It is medium; high exists elsewhere.
6. **Bug #5 in `notes/bugs-2026-09-08.md`** (one id reported twice when a
   sentence matches twice) is still possible under the current scheme.

## 4. Measuring false positives: `eval/harvest.py`

The tool already produces labels as a side effect of use:

- a **waived** finding is one the editor judged acceptable, so a false
  positive (or a tolerated one)
- a finding that **disappears because its sentence was rewritten** is one
  the editor judged a real tic, so a true positive

`harvest.py` runs the current ticfinder on the first committed draft and on
the published version of every Pacino post that has a waiver file, then
labels each finding:

| label | meaning |
|---|---|
| `accepted` | in the published text and waived |
| `removed` / `rewritten` | gone from the published text; a similar sentence (difflib ratio >= 0.6) survives |
| `removed` / `deleted` | gone, and the sentence is gone too (ambiguous: sections were restructured) |
| `open` | in the published text, not waived |

Usage, from the ticfinder repo root:

```bash
python3 eval/harvest.py $PACINO --waiver-dir waivers \
  --docs blogs/BLOG_bpu_14_directed_validation.md \
         blogs/BLOG_bpu_15_specification_under_test.md \
         blogs/BLOG_bpu_16_external_anchors.md \
         blogs/BLOG_bpu_18_before_the_cluster.md \
         blogs/BLOG_bpu_20_cluster_simulation.md \
         blogs/BLOG_bpu_21_loop_predictor.md \
         blogs/BLOG_tools_1_ticfinder.md
```

It writes `eval/labels.jsonl` and prints a summary per pattern. It needs
the full `pacino` history (`git fetch --unshallow` if the clone is
shallow).

### Baseline results

Totals: **142 accepted, 47 rewritten, 312 deleted.** All existing waivers
still match the current tool. (The first draft of this section said 125
accepted; the rows below and `eval/labels.jsonl` both sum to 142. Corrected
in TF-001.)

| construction / pattern | rewritten | deleted | accepted | prec* |
|---|---|---|---|---|
| TRICOLON `tricolon` | 17 | 138 | 84 | 0.17 |
| ALTERNATIVE_FRAMING `af_rather_instead` | 11 | 84 | 19 | 0.37 |
| PARTICIPIAL_TAIL | 6 | 14 | 9 | 0.40 |
| CORRECTIVE_CONTRAST `cc_negated_apposition` | 0 | 10 | 8 | 0.00 |
| EM_DASH | 6 | 11 | 0 | 1.00 |
| ALTERNATIVE_FRAMING `af_less_than` | 2 | 7 | 5 | 0.29 |
| BORROWED_RIGOUR | 0 | 10 | 3 | 0.00 |
| EMPHATIC_REFLEXIVE | 2 | 8 | 2 | 0.50 |
| CORRECTIVE_CONTRAST `cc_coordinated` | 0 | 3 | 5 | 0.00 |
| CORRECTIVE_CONTRAST `cc_parallel_sibling` | 1 | 3 | 2 | 0.33 |
| ABSTRACT_ADVERB | 0 | 8 | 1 | 0.00 |
| LLM_DICTION | 0 | 6 | 2 | 0.00 |

prec* = rewritten / (rewritten + accepted). Deleted sentences are excluded
as ambiguous evidence.

What this shows:

- **`TRICOLON` is 59% of all accepted findings (84 of 142).** Its
  `figure`/`list-like`/`enumeration` label does not discriminate in this
  register: `list-like` accounts for 52 of the accepted and 13 of the 17
  rewritten. The enumeration score is measuring the wrong thing for
  technical prose.
- Accepted `CORRECTIVE_CONTRAST` findings reject a live alternative: "the
  test, not the RTL", "a degraded fallback prediction, not a functional
  break", "a 32-bit input port, not a static parameter". In a debugging
  narrative the alternative was a real hypothesis, which is exactly the
  licensing condition in the README.
- Accepted `PARTICIPIAL_TAIL` findings carry new information ("closing TD
  #94 and TD #95", "resulting in incompatible implementations"). The
  rewritten ones restate.
- The similarity of removed findings is bimodal. Findings at 0.8 or above
  sit in lightly edited sentences; anything at 0.4 or below sits in a
  sentence that no longer exists. The 0.6 cut is at a natural gap.

### First licensing test: a null result

Hypothesis: a finding whose content words recur elsewhere in the document
is about things the document is really discussing, so it is licensed.

Measure: the fraction of the finding's content lemmas that occur at least
two more times elsewhere in the same document version.

| construction | accepted | rewritten |
|---|---|---|
| TRICOLON | 0.68 | 0.75 |
| ALTERNATIVE_FRAMING | 0.70 | 0.94 |
| CORRECTIVE_CONTRAST | 0.68 | 0.50 (n=1) |
| PARTICIPIAL_TAIL | 0.73 | 0.69 |

It does not separate the classes, and for some constructions it points the
wrong way. Technical prose reuses its vocabulary everywhere, so a bag of
words over the whole finding carries no signal. **Licensing checks have to
be specific to the role**: the negated X, the rejected alternative, the list
members, the information in the tail.

### Limits of the history

There are plenty of negatives (125) but few clean positives (47), which is
too few to tune each pattern. Two more label sources are needed (section 6).
Also record the decision explicitly: when a waiver goes stale, note whether
the sentence was *fixed* or just *changed*, so the ledger becomes a log of
decisions as well as a suppression list.

## 5. Plan: features that cut false positives and are novel

Recommended order: 1, then 2 and 3 (measured by 1), then 4 and 5 (which
need the base rates from 3).

### 5.1 Evaluation harness (started)

`harvest.py` plus a fixed evaluation set. Every change to a detector is
reported as the change in precision per pattern against the labels. This
turns detector development from anecdote into measurement.

Extensions:

- a small **labelling UI**: the existing HTML report plus a y/n button per
  card, writing to the labels file
- the **fixed/changed decision** recorded on stale waivers

### 5.2 Licensing checks, specific to the role

A second test per detector that looks at document context. Each one is a
measurable hypothesis: precision before and after.

- **`CORRECTIVE_CONTRAST`**: is the rejected X said or entertained
  earlier? Extract the negated constituent (not the whole span) and search
  earlier sentences for it as an argument of a related predicate, using
  lemma match on the head noun plus vector similarity on the phrase. A
  debugging narrative that considered "the RTL" as a cause licenses "the
  test, not the RTL".
- **`ALTERNATIVE_FRAMING`**: is the rejected alternative (the object of
  `rather than` / `instead of`) discussed as an option elsewhere in the
  document? "rather than a CAM" in a post that compares a CAM with a hash
  table is a real choice.
- **`PARTICIPIAL_TAIL`**: does the tail add information? Compare the
  tail's entities and content words with the main clause and the previous
  sentence. Restating means a tic; new entities (ticket numbers,
  identifiers, consequences) mean the tail is carrying content. The BP-045
  rewrite in the blog was the second kind, which is why promoting it to a
  main clause helped.
- **`EMPHATIC_REFLEXIVE`**: is there a contrast set? "the document itself"
  is earned when another referent of the same type is nearby (a summary of
  the document, a copy of it).
- **`TRICOLON`**: are the members referents, rather than qualities? Score
  each member as a catalog item if it is an identifier shape (underscores,
  digit suffix, mixed case, code in the source), a proper noun, or a
  defined term that recurs *as the same noun phrase*. Abstract nouns and
  adjectives that appear once ("simpler, faster, and easier to debug") are
  the figure. This replaces the noun-phrase-only enumeration signals and
  fixes the bare-identifier `figure` bug from the other direction.

### 5.3 Calibration against reference corpora (empirical confidence)

Replace hand-set high/med/low with a measured likelihood ratio per pattern:

```
LR(pattern) = rate in LLM text of register R / rate in human text of register R
```

- A pattern with LR near 1 is ordinary English in that register: mute it
  or report it at low confidence.
- Confidence tiers become LR bands, and each register gets its own table.
  That is the **register setting** from the blog's future-work list, with
  data behind it.

Corpora (section 6): the author's pre-LLM specifications, pre-2022 arXiv,
and the LLM-written specs and drafts in `pacino`.

**What the human rate is for.** ticfinder exists to make LLM prose easier
to edit: to find constructions that intrude and break the flow of
information for a reader. Two measurements decide whether a construction
deserves a confident finding, and each comes from a different source:

- **Is it LLM-typical?** The LR above. The human side needs competent
  technical writing in the same register, and it can come from any skilled
  writer. Matching the author's personal style is not required.
- **Does it intrude?** The editor's labels (section 4). These carry the
  author's judgement as a reader.

A construction should get high confidence when both hold. Density (5.4)
adds the third part: one "rather than" reads fine, and four in a paragraph
break the reading.

**Register still matters.** Academic papers, design descriptions,
progress reports and specifications each have their own normal rates for
coordination, hedging, "rather than" and set phrases. A baseline in the
wrong register can make constructions that are ordinary in the target
register look like tics. It can also hide real ones. A large corpus in the
wrong register gives a precise estimate of the wrong quantity. The registers that matter
now are design and progress descriptions, and next, technical
specifications.

**Corpora and their jobs** (details in section 6):

- **Public pre-2022 design and specification documents** by many authors
  (Python PEPs, IETF RFCs, Rust RFCs, the RISC-V ISA manuals, open hardware
  design docs). This is the primary human baseline for the design and spec
  registers. It is in register, large (millions of words), dated by
  version control, and mostly under simple licenses.
- **The author's pre-LLM specs.** About 82k words after masking (section
  9), too few on their own: a construction at 0.5 per 1,000 words gives
  about 40 instances, which cannot tell an LR of 1.5 from 3. They serve as
  a trusted check on the public baseline in the exact domain. Most of the
  author's earlier writing is company IP and unavailable. Email and other
  ad hoc text are a different register and are not worth mining for this.
- **arXiv before and after LLMs**: `cs.AR` 2018 to 2021 against 2025 to
  2026. Both sides are arXiv in one subfield. Genre cancels, so the
  change in rate is mostly LLM influence. This is the best evidence of
  which constructions LLMs increased, and it depends on no single author.
- **The pacino LLM specs, design notes and blog drafts**: the LLM side for
  each register.

**Combining them.** Estimate each LR from the public baseline and check
it against the author's specs. The arXiv change over time serves as a
prior (empirical Bayes): rare constructions borrow strength from it, and
common ones are set by in-register data. Where the sources disagree, the
gap measures the register effect.

Use 2021 as the cutoff for all pre-LLM corpora (ChatGPT launched in
November 2022). An earlier cutoff gives up data for little gain.

**Handling third-party text.** ticfinder processes these files the same
way as the author's own. The rule is also the same: cache the documents
outside the repo or under a git-ignored directory such as `private/`,
keep `--json` output from those runs there too (it holds full sentences),
and commit only aggregate tables. A normal analysis run writes nothing
else that holds source text: waivers are not needed, and `harvest.py`
does not apply without an edit history.

The questions behind this rationale are recorded in the Q&A section of
`tf_002_summary.md`.

### 5.4 Density with a null model

The tool's stated premise is clustering, but it reports single instances.
Given a base rate from 5.3, run a **scan statistic** over a sliding window
(paragraph or section): flag a construction only when its local count is
improbable under Poisson at the human base rate.

- "Three tricolons in one paragraph" is a finding; one in 3,000 words is
  not.
- The biggest gain is on the rate-signal constructions (`TRICOLON` and the
  phrase lists), which are exactly the noisiest classes.
- It gives a per-paragraph "tic load" heat map for the HTML report.

### 5.5 Discovery: induce constructions from corpora

The most novel piece. Parse matched human and LLM corpora and mine
**dependency-subtree patterns** that are significantly overrepresented in
the LLM side: frequent-subgraph mining over dependency labels and POS
tags, with lemmas optionally abstracted, ranked by log-likelihood ratio and
a minimum support. The output is a ranked list of candidate constructions
for a human to name and turn into detectors.

The Vale packages hand-enumerate surface forms; this *induces*
constructions, with interpretable results and a person reviewing them.

### 5.6 Smaller false-positive fixes

- **Parse agreement.** Run `en_core_web_md` and `en_core_web_trf`.
  Downgrade findings that only one parse produces. Many false positives are
  parse errors, and disagreement between the two parses is a cheap measure
  of parse uncertainty.
- **A code-aware masker.** Detect code-like lines and runs (high symbol
  density, `;{}()=`, identifier shapes like `foo_bar_p1`, port or register
  listings) and blank them the way fenced code is blanked. Report the
  masked percentage per file. This is required before the spec corpus is
  usable (section 6) and helps the blogs too.
- Section 3 bugs 1 to 3.

## 6. Corpora

| corpus | role | notes |
|---|---|---|
| public pre-2022 design and spec documents (Python PEPs, IETF RFCs, Rust RFCs, RISC-V ISA manuals, open hardware design docs) | primary human baseline for the design and spec registers | many authors, millions of words, dated by version control; mostly public domain, MIT, Apache or CC BY; RFCs and hardware docs carry ASCII diagrams and register layouts, so check per-file masked percentages first; cache under a git-ignored directory, commit aggregates only |
| author's pre-LLM specs (36 text files in `$WRITING_SAMPLES`, some under 20 lines, some heavy with code syntax) | in-domain check on the public baseline | about 82k words after masking, too few for rare constructions on their own; pool counts across files; masking still under-masks about 10 files and the indented-code rule over-masks 6 (section 9); keep private, report aggregates only |
| LLM-written specs and planning docs in `pacino` | matched LLM side for the design and spec registers | compare against the public design docs and the author's specs, not against the blogs, or the comparison measures genre |
| Pacino blog drafts vs published | LLM side and editor labels for the narrative register | `harvest.py` |
| arXiv `cs.AR` (also `cs.PF`, `cs.DC`) | change in rates before and after LLMs (genre cancels); prior for 5.3 | API reachable; abstracts are clean text but a compressed sub-register; full text is LaTeX or PDF and needs math and `\cite` masking; abstracts and metadata are fine for local counts, full texts have mixed licenses, so count only and don't redistribute; not a direct baseline for the spec register |

### The arXiv opportunity: excess constructions over time

Kobak et al. measured *excess words* in post-LLM abstracts; Rallapalli et
al. measured Biber features. As far as we know, nobody has measured
**excess dependency-level constructions**.

Design:

1. `cs.AR` abstracts from 2018 to 2021 (safe cutoff: ChatGPT launched in
   November 2022) against 2025 to 2026.
2. Run ticfinder over both.
3. Measure the change in rate for each construction and pattern, with
   confidence intervals.

Constructions whose rates rose after LLMs are measured tics. Flat ones are
ordinary English in that register, which is where the false positives come
from. The same run feeds 5.3 (empirical confidence) and 5.5 (where to mine
for candidates). It is also a natural follow-up blog post.

## 7. Next steps

Renumbered after TF-002. Its results (section 9) moved licensing ahead of
the base-rate work: the blog `TRICOLON` false positives are prose lists,
which masking cannot reach. They also added masking fixes and a public
corpus ahead of the LR steps (5.3).

Tidied after TF-004. Step numbers are kept stable because task files
cite them, so they do not give the order of work. The order is listed
after the steps.

Done: steps 1 to 11, 13 to 23, 25 to 29 and 31. Step 13 was done in two halves:
density as step 21 and subtree mining as step 22. Planned: steps 12, 24 and 30. The list stays in step
order, so the numbers render as written.

The roadmap was marked done except step 12 on 2026-11-30. Steps 24
to 29 were added later for the article, and step 24 is still
planned. Step 12 waits on
blog edits made with the current ticfinder report, which give the
accepted labels it needs. Debt rows 5 and 9 wait on the same labels.
Further work (stacked clauses, the `semicolon_join` shape, the eval
pins) is listed as Future Work in `planning/PROJECT_STATUS.md` and is
not planned.

1. Drop `harvest.py` into `ticfinder/eval/`, run it, and confirm the
   baseline numbers (TF-001, section 8).
2. Fix section 3 bugs 1 to 3, with a `tests.py` case for each (TF-001).
3. Build the code-aware masker and check the masked percentage on the
   specs and the blogs (TF-002, section 9).
4. **Masking fixes for plain-text corpora** (TF-003, phase 1). Done: the
   indented-code rule applies to markdown files only, code lines with
   trailing `#` or `//` comments are scored on the code part as well, and
   `name : value.call(arg)` DSL lines are blanked. Harvest is unchanged.
   Results in section 10.
5. **Role-specific licensing for `TRICOLON`** (TF-003, phase 2; 5.2).
   Null result: the referent score does not separate accepted from
   rewritten findings, and no code was added (section 10). The
   clause-versus-noun split it exposed needs fresh labels. Next come
   `CORRECTIVE_CONTRAST`, `ALTERNATIVE_FRAMING` and `PARTICIPIAL_TAIL`.
6. **arXiv before and after LLMs** (TF-004). Done: 955 and 2,627
   primary `cs.AR` abstracts. `PARTICIPIAL_TAIL` rose 3.1 times,
   `rather than` 3.8 times and `TRICOLON` 1.4 times. `CORRECTIVE_CONTRAST`,
   `BORROWED_RIGOUR` and `more/less ... than` were flat. `EM_DASH` could
   not be measured. Results in section 11. `harvest.py` gained
   `--by-subtype` and `--summary-only`.
7. **Collect the public design and spec baseline** (TF-009, 5.3,
   section 6). Done: 602 documents dated 2018 to 2021 from five
   sources (PEPs, IETF RFCs capped at 1.5M raw words, Rust RFCs, the
   RISC-V manuals and the OpenTitan hardware docs), 1.82M words after
   per-source exclusions in `eval/spec_baseline.py` and ticfinder's own
   masking. Every source has a median masked share of 28 to 34% and at
   most 1 of 40 spot-checked sentences with residue. Against the arXiv
   pre-window bodies, 21 of 26 rows differ (H2 holds), so register
   matters. The author's specs agree with the pool on 5 of 9 rows (H3
   fails), and 5 of 6 constructions have a source outside the pool (H4
   holds). The sanity reading found that `CORRECTIVE_CONTRAST`,
   `NEG_ESCALATION` and the `af_less_than` pattern of
   `ALTERNATIVE_FRAMING` fire on ordinary normative spec language, so
   some of the register difference is detector noise. Results in
   section 16.
8. **Per-pattern LRs** for the design and spec registers: the public
   baseline and the author's specs against the `pacino` LLM specs, with
   the arXiv change as a prior.
   Part 1 done (TF-012): 70 pacino design and interface files, 140,849
   words after masking, analysed as `.txt` so the hang-indented
   decision prose is kept. 12 construction and pattern rows have an LR.
   `CORRECTIVE_CONTRAST` runs 6.58 times the pool (its apposition
   pattern 19.5) and reads 19 of 20 real, against 49% in the pool.
   `af_rather_than` and `TRICOLON` run about 2 times the pool.
   `PARTICIPIAL_TAIL`, `ABSTRACT_ADVERB` and `LLM_DICTION` run below
   it, and `EM_DASH` and `CONSULTANT_REGISTER` are absent from the
   LLM side, which pacino's generation rules steer. The arXiv prior is
   weak (tau2 1.11), so shrinkage moves rows little. Three rows count
   domain vocabulary more than the construction. H2 and H3 hold and H4
   fails. Three candidate cut sets are proposed and no level changed.
   Results in section 19.
   Part 2 done (TF-013): the levels of set C (med when the LR
   interval's lower end is above 1, high when it is 3 or more).
   `TRICOLON` went from low to med and `EMPHATIC_REFLEXIVE` from med to
   low. Each `tricolon` label has an LR interval above 1 (`enumeration`
   1.98, `list-like` 1.93, `figure` 2.63), and the user chose med for all
   three; `tricolon_parataxis` stays at med. `PARTICIPIAL_TAIL` stays at
   high, a recorded exception: the steered corpus runs low on it while
   arXiv shows a 3.5 times rise. The flagged rows keep their levels.
   Every finding, span and fingerprint is unchanged, and so are the
   harvest labels. Harvest prec* at med or above fell from 0.40 to 0.28,
   because the editor kept most blog `TRICOLON` findings: the spec LR and
   the blog labels disagree for this construction. Results in section
   20.
9. **arXiv paper bodies, a pilot** (TF-005). Done: 200 papers per
   window from the TF-004 set, measured from v1 LaTeX source with a new
   masker in `eval/arxiv_bodies.py`. For 5 of the 7 constructions with
   enough findings, the body ratio lies inside the abstract interval.
   `ABSTRACT_ADVERB` rose more in bodies and `TRICOLON` less. The
   introduction ratios match the abstract ratios. Body ratios are not
   smaller, so the LLM change is not confined to abstracts and
   introductions. `EM_DASH` rose 5.3 times in bodies, and
   `HOLLOW_BOOSTER` rose 3.3 times. Results in section 12. A full run
   is recommended after steps 10 and 11.
10. **`DISGUISE_METAPHOR` and `HOLLOW_BOOSTER` fixes** (TF-006). Done.
    `pose` and `pass` now need an `as` frame that is intransitive,
    reflexive or has `off`. Of 69 arXiv findings the old code
    reproduces, the new code keeps 4, and none of the 4 is real.
    `significantly,` fires only at the start of a sentence, or as
    `More`/`Even more significantly,` there. That drops 31 manner
    adverbs and no real booster. The adjusted `HOLLOW_BOOSTER` body
    ratio is 4.07, against 3.31 in TF-005. Results in section 13.
11. **Pattern splits from TF-004** (TF-007). Done. `rather than` and
    `instead of` are now separate patterns, `af_rather_than` at `med`
    and `af_instead_of` at `low`, and `--migrate-waivers` rekeys
    waivers written under the old name. A lemma list for the
    `PARTICIPIAL_TAIL` verbs that rose is a null result, because 22 of
    the 26 frequent verbs rose in both corpora. A reading found `,
    using ...` tails almost all instrumental, so lemma `use` runs at
    `med`. Phrase entries may now carry a confidence per phrase or per
    matched form. Six forms that rose in both corpora run at `med`.
    Levels come from an interim rule over the arXiv ratios until step 8.
    Harvest labels did not change. Results in section 14.
12. **Licensing, continued from step 5.** Fresh labels for the
    `TRICOLON` clause and noun split, then the licensing tests for
    `CORRECTIVE_CONTRAST`, `ALTERNATIVE_FRAMING` and `PARTICIPIAL_TAIL`.
13. Scan-statistic density (5.4), then subtree mining (5.5). This was
    step 9 before TF-004.
14. **Full arXiv body run** (recommended in section 12). Done
    (TF-008, section 15). Every pre id was walked and 778 papers kept,
    and the post shuffle was walked until it kept 778 too; the pilot's
    papers are the first 200 of each. One analysis at 651302d measures
    the fixed and split patterns. All 39 construction and pattern ratios
    with at least 20 findings lie inside their pilot intervals, and the
    intervals are about half as wide on the log scale, as sampling
    predicts. The pilot subset rebuilt from the new tables differs from
    the pilot report only in the rows TF-006 and TF-007 changed. Every
    level TF-007 raised still rises. `increasingly` is the one new
    candidate for `med`. `GAPPED_ANTITHESIS` and `NEG_ESCALATION` read
    poorly in papers. The reports and their JSON summaries are inputs
    for step 8.
15. **Object relatives and trailing verbs.** Done: items 1 to 3
    (TF-014) and items 4 to 6 (TF-015, section 22). The design, the vocabulary
    and the evidence are in `notes/ticfinder-orc-context.md`, with a
    patch, `notes/adv1-object-relative.patch`, built against c0d95d4.
    The target is a verb that ends its phrase after the clause's own
    subject: "every variable the loops assign", "the array write the
    last primitive made". Clark, Martin and Mahowald (2026,
    arXiv:2610.29162) find that frontier models overuse reduced object
    relatives and underuse ones with "that". The patch adds
    `TRAILING_LIGHT_VERB` and `OBJECT_RELATIVE`, with the patterns
    `zero_object_relative` and `that_object_relative`, and matches POS
    sequences because spaCy misparses these sentences. Work, in order:
    1. Done (TF-014 phase 2). The patch was rebuilt on main after a
       span fix in phase 1, with rewrite suggestions and the optional
       `lemminflect`. All 40 of its test rows pass in the full suite,
       and every existing finding is unchanged. `eval/jsoncheck.py`
       gives MATCH on every committed report; it does not read
       ticfinder's `--json`, where `suggestion` is a new string field.
    2. Done (TF-014 phase 2). Both constructions and every load report
       at `low`; the label keeps the load.
    3. Done (TF-014 phase 3). The 7 harvested blogs give 18 labels for
       the new constructions and no accepted ones, too few to tell
       whether load predicts rewriting (H3). In a reading of the blogs,
       16 of 20 `zero_object_relative` findings, 2 of 5
       `that_object_relative` findings and 2 of 2 `TRAILING_LIGHT_VERB`
       findings are real. The `that` pattern mostly finds complement
       clauses after a noun ("the rule that a defect found is fixed").
    4. Done (TF-015 phase 2). The spec baseline, the arXiv full run
       and the LLM corpus were rerun at 22cf4fa with no change to any
       existing row. The analysis scripts gained a zero to `that`
       ratio row with a paired bootstrap. In arXiv bodies the ratio
       rose from 2.89 to 4.59 (post over pre 1.59, 1.12 to 2.27). The
       zero form's LR over the pool is 8.70 (5.06 to 14.01), which set
       C would band `high`; the other patterns and the light verbs have
       too few LLM findings. In a reading only 9 of 20 pool findings of
       the zero form are real, against 17 of 20 in the LLM corpus.
    5. Done (TF-015 phase 3). `trf` gives the relative-clause arc on
       29 of 33 positive test rows and `md` on 19, and `trf` gives none
       on the 3 complement-clause rows where `md` gives 2. A dependency
       path is worth a later task.
    6. Done (TF-015 phase 1). `aux_object_relative` and
       `as_parenthetical` landed at `low` with test rows first, with a
       complement-clause guard on `that_object_relative` and no
       suggestion on a `whose` head.

    Left after TF-015: every pattern stays at `low`, and levels for the
    new patterns wait on a decision by the user; a dependency path with
    `trf`, timed on the blogs; and accepted labels, which come only
    from blogs edited and waived after this step. Closed by TF-016
    (step 18): the precision fix for the zero form in human specs,
    `as_parenthetical` (a null result, the pattern now finds nothing in
    the corpora), and the CPU `trf` parse of the readings. Closed by
    TF-017 (step 19): the levels. `zero_object_relative` reports at
    `high`, the other patterns and `TRAILING_LIGHT_VERB` stay at `low`,
    and `as_parenthetical` was removed. The surprisal prototype, a
    checker for comments in source code, and new entries in the
    CLAUDE.md used for generation stay out of this step.
16. **Precision fixes for the spec register** (TF-010). Done.
    `cc_coordinated` needs the negation in the first conjunct, and the
    additive `not only X but also Y` is now its own pattern,
    `cc_additive`. `cc_cleft` needs two main clauses that correct each
    other. `af_less_than` fires only when one description is framed
    against another. `neg_escalation` needs a gapped second conjunct.
    Harvest went to 132 accepted, 52 rewritten and 292 deleted. The
    spec baseline and the arXiv full run were rerun at the new version,
    and the pool over arXiv ratio for `CORRECTIVE_CONTRAST` fell from
    2.78 to 1.93. `NEG_ESCALATION` and `af_less_than` now have under 20
    findings in the pool. A fresh reading finds 49% of the
    `cc_coordinated` and `cc_cleft` findings real, under the 60% aimed
    for; concessive pairs are the largest remaining failure kind.
    Results in section 17.
17. **Concessive pairs in `cc_coordinated`** (TF-011). Done, a null
    result. Five cues and one variant were tested one at a time on a
    development set and scored on a held-out reading of 60 findings.
    Emphatic `do`, a negated second conjunct, and a `there` or clausal
    subject in the second conjunct dropped no held-out finding read as
    not real. A different verb with no corrective marker, and a negated
    adjective followed by a lexical verb, kept 82% of the real
    findings, under the 90% bar. A variant of the first that keeps
    passive second conjuncts passed the held-out rule at 94%, but it was
    designed after the held-out result was read, and 8 of 20 arXiv
    findings it dropped were real, where H3 allowed 2. It was reverted.
    `ticfinder.py` is unchanged from 494e4dd, so the spec baseline and
    the arXiv full run were not rerun, and the concessive test rows stay
    pending. Results in section 18.
18. **Zero-form precision and the `trf` readings** (TF-016). Done. Six
    guards in `_zero_guard()` drop a zero or aux form match whose verb
    is the main verb of a pronoun or noun before it, whose head is a
    form of `be`, that opens with `which` or `what`, or that sits after
    a fronted phrase or a subordinate clause with no comma. On held-out
    readings they drop 71% of the human findings read as not real and
    keep 95% of the real ones; in the LLM corpus they keep 97%. A
    fresh pool reading finds 15 of 20 real, up from 9 of 20, and the
    zero form's LR over the pool rose from 8.70 to 14.28 (7.41 to
    27.86), which set C would band `high`. `as_parenthetical` found no
    real case in 23 read; it now needs its verb to end the clause and
    finds nothing in the corpora. `trf` keeps 95% of the real human
    findings and drops 98% of the false ones, but keeps only 81% in
    the LLM corpus, and parses about 20 times slower than `md`. Every
    level stays at `low`. Results in section 23.
19. **Object relative levels** (TF-017). Done. Under set C,
    `zero_object_relative` went from `low` to `high` at every load, from
    its TF-016 LR of 14.28 (7.41 to 27.86). The load stays in the label
    only. `that_object_relative`, `aux_object_relative` and
    `TRAILING_LIGHT_VERB` stay at `low`, too few LLM findings to band,
    and so does the construction's declared level. `as_parenthetical`
    was removed, with its word lists, test rows and analysis rows,
    after no real case in 23 read. No other finding changed in the
    blogs or README; in `notes/` the one finding removed is a quoted
    example of the pattern. Harvest labels are unchanged, and prec* at
    `high` rose from 0.290 to 0.333. Results in section 24.
20. **Code masking, harvest flag and citation** (TF-018). Done. The
    code masker now blanks whole-line comments and rule lines,
    preprocessor lines, assembly, bit-encoding rows, pseudocode and
    bare assignments; of 40 lines it newly blanks in the author's
    specs, 39 are code, and of 40 kept lines with a code signal, 8
    are code, down from 17. `harvest.py --no-code-mask` turns the
    masker off for one run. No source gives the 55% isocolon
    threshold, so the attribution was removed. The
    `subordinate_no_comma` variant could not be tested: its fresh
    held-out set has 4 real findings, under 10, so the guard stays.
    The corpus reruns change counts only where the masked text
    changed; the zero form's LR is 14.32 (7.43 to 27.90) and set C
    gives every row its TF-016 band. Debt rows 1 to 4 are closed.
    Results in section 25.
21. **Density with a null model** (TF-019, the density half of step
    13; 5.4). Done. `eval/density.py` splits the masked text into
    paragraphs and calls a paragraph dense for a construction when it
    holds 2 or more of its findings with a Poisson tail of 0.01 or
    less at the spec pool's equal-weight rate. The null holds on human
    specs: 0.81% of pool paragraphs and 0.66% of the author's have a
    dense construction, against 1.92% in the LLM corpus. Measured in
    the blog drafts, prec* is 1.00 for findings in a dense paragraph
    (15 rewritten, 0 accepted) and 0.61 elsewhere, a difference of
    0.39 (0.25 to 0.53); 107 of the 132 accepted findings are not in
    the draft and are left out. Editing cut the share of dense
    paragraphs from 4.22% to 0.74%. `ticfinder --density` marks
    findings in dense paragraphs, reports each paragraph's tic load
    and draws a heat strip in the HTML report; without the flag the
    output is byte-identical. The blogs run above the pool rate for
    several constructions, a recorded limit. Results in section 26.
22. **Subtree mining** (TF-020, the mining half of step 13; 5.5).
    Done. `eval/mine.py` counts every dependency subtree of 2 to 4
    words in the spec pool, the author's specs, the LLM corpus and the
    arXiv bodies, ranks them by G2 on discovery halves and folds
    near-duplicates. The miner was fixed before any rank was seen. H1
    fails: no top-100 candidate recovers `zero_object_relative`. Its
    core shape, `relcl:VERB(<nsubj:NOUN)`, ranks 648 because it also
    matches every object relative with `that`, and a subtree cannot
    express a missing word. H2 holds (49 of the top 50 replicate on
    held-out documents), H3 holds (37 of those 49 rose in arXiv
    `cs.AR` after LLMs) and H4 holds (37 of 49 not domain). The user
    chose four groups to take further: semicolon clause joins,
    `every` and `no` quantifiers, a closing `verb it.` with `its` on a
    subject, and stacked clauses. No detector was written. Results in
    section 27.
23. **Detectors from the mined groups** (TF-021). Done. Three of the
    four groups are now constructions: `SEMICOLON_JOIN`
    (`semicolon_join`), `ABSOLUTE_QUANTIFIER` (`every_subject`,
    `every_object`, `no_subject`, `no_object`) and `PRONOUN_REFERENCE`
    (`closing_it`, `its_subject`). Each pattern matches the mined
    shape; test rows came first. Nearly every LLM-corpus finding
    contains a mined occurrence (582 of 583 or better). Guards on
    `semicolon_join`, `every_subject` and `its_subject` brought each
    pattern's shape reading near 18 of 20. On held-out documents six
    patterns have an LR whose lower end is 4.28 or more, and the same
    six rose in arXiv. `closing_it` has too few held-out pool findings
    to band. The user set the three constructions and six patterns to
    `high` under set C and left `closing_it` at `low`. The blog
    harvest cannot test them yet: no finding of a new construction
    can be waived, because every waiver predates them. No existing
    finding, fingerprint or level changed. Stacked clauses stay open.
    Results in section 28.
24. **More LLM corpora** (gap G1 in `notes/tf_article_outline.md`,
    added 2026-12-01). Every LR so far comes from one LLM corpus, the
    `pacino` files, written with one tool under rules that ban some
    forms. This step tests whether the overuse holds for other models
    and writers. Three parts, each against a human baseline from
    before LLMs in the same kind of writing:
    1. Design specs generated by three models from different vendors,
       from fixed neutral prompts with no style rules, against the
       spec pool.
    2. The scientific abstracts in RAID and M4, against the pre-LLM
       arXiv `cs.AR` abstracts (TF-004). Check each dataset's models,
       dates and license first, and use its paired human texts if it
       has them.
    3. Comments in the `pacino` code, against comments from comparable
       open-source projects committed before 2022. This is the same
       source in a new kind of writing, not an independent corpus.
    4. Optional: the Defactify dataset (arXiv 2510.22874, Hugging
       Face `Rajarshi-Roy-research/Defactify_Text_Dataset`). Six
       models each wrote a news article from a New York Times
       abstract, paired with the human article. Keep only human
       articles dated before 2022 by URL, drop refusals, error rows,
       placeholder rows and boilerplate first, and report how many
       were dropped. No dataset license is stated and the human side
       is NYT text, so report counts only. This tests whether the
       overuse holds outside technical writing.
    The test: the C6 and C14 rows keep an LR lower end above 1 in
    parts 1 and 2. Part 4 is reported either way. Beemo (expert edits
    of model output) is part of step 25, not this step.
25. **External editor labels** (added 2026-12-03). prec* rests on one
    editor's edits of 7 blogs. This step labels findings from public
    datasets in which people edited LLM drafts, with both versions
    released: each flagged sentence is rewritten, unchanged or
    deleted, as in `harvest.py`. An adapter turns each pre/post pair
    into harvest-style labels at the current ticfinder.
    1. LAMP (Chakrabarty, Laban and Wu, CHI 2025, arXiv 2409.14509;
       `salesforce/creativity_eval`, `Writing_Alignment/LAMP/LAMP.json`,
       BSD-3-Clause repo, no separate data license). 1,057 paragraphs
       from GPT-4o, Claude 3.5 Sonnet and Llama 3.1 70B, about 217k
       words, edited by 18 professional writers. Mostly literary
       fiction. 8,035 span edits carry one of 11 categories (Cliche,
       Purple Prose, Poor Sentence Structure and others); 7 hold all
       but 34 of them. Cross-tab findings against them. The file is
       malformed JSON and needs a repair before it loads. Writers were
       trained on the categories first. Each item's `id` names its
       writer and batch (W1 to W18), so a bootstrap over writers is
       possible as a later check; TF-026 resampled items.
    2. Beemo (Artemova et al., NAACL 2025, arXiv 2411.04032; Hugging
       Face `toloka/beemo`). 2,187 short outputs from 10 open models
       (QA, summaries, rewrites), edited by 27 editors. Prompts are
       CC-BY-NC, edits MIT. Editors were told to make texts "more
       human-like" at a 20 to 40% edit ratio, and texts needing no
       edit were discarded, so rewrite rates run high and the accepted
       side is thin. The edits run heavier than the stated ratio: the
       median draft-to-edit similarity is about 0.40 (difflib, 300
       items).
    Rejected: CoAuthor (GPT-3 suggestions), PRELUDE (simulated edits),
    APT-Eval (LLMs editing human text). Wikipedia AI cleanup has no
    released revision set.
    Both datasets bias what editors rewrite, so report each
    construction's rewrite rate relative to the dataset's base rate,
    never absolute prec*. The test: for constructions with 10 or more
    labels on both sides, the ordering agrees with the harvest's prec*.
    Cache the data outside the repo and report counts only. This gives
    the mined constructions their first editor-side numbers (debt row
    9) and answers the one-editor limit on C10. Done (TF-026): H1
    (label check) and H2 failed, H3 gives the mined constructions'
    first editor-side ratios, H4 is provisional; see section 33.
26. **Held-out rerun of the C6 rows** (added 2026-12-03). The C6 LRs
    (`cc_negated_apposition`, `zero_object_relative`,
    `cc_parallel_sibling`) are whole-corpus. Recompute them on the
    TF-021 held-out halves (`mine.split_of()`, seed 20020: 35 LLM
    files, 299 pool documents), with the same bootstrap and 20-finding
    cut. Whole-corpus findings (LLM / pool) are 213 / 132, 37 / 32 and
    41 / 37, so only `cc_negated_apposition` is expected to clear the
    cut. Report the others as too few, with the whole-corpus figures
    and the TF-016 guard change (zero form 8.70 to 14.28). Check how
    many TF-016 development findings fall in held-out documents and
    report it. Debt row 11 (eval pins) applies. Done (TF-022): all
    three cleared the cut and hold on the held-out halves; see
    section 29.
27. **Figures for the article** (TF-023, added 2026-12-03). One
    script, `eval/figures.py`, draws six figures for the draft from the
    committed reports, and one from a ticfinder run on two versions of
    a `pacino` blog. A `check` subcommand compares every plotted value
    with its report row. No detector, count or report changes. Done:
    six figures in `images/paper/` as SVG, PNG and PDF, each matching
    its sources; see section 30.
28. **Figure fixups** (TF-024, added 2026-12-03). After the user's
    review of the step 27 figures: a labelling rule for every figure,
    with construction and pattern rows told apart and each pattern
    naming its construction, axis titles and legend entries in the
    article's words, F6 cut to the 13 rows of the four chosen groups,
    and an F5 caption that says what the shade and the outline measure.
    `figures.py check` tests the rule. No detector, count or report
    changes. Done: see section 31.
29. **Second figure fixups** (TF-025, added 2026-12-03). After the
    user's review of the step 28 figures: F1 and F4 stop coding the
    report's flag as marker shape, F3 drops the `tricolon` row that
    repeats `TRICOLON`, and F6 labels the stacked-clause rows by rank
    alone. The labelling rule, the label check and the captions change
    to match. After a second review, F4's point labels were placed
    again and checked for clashes. No detector, count or report
    changes. Done: see section 32.
30. **Harvest match fix** (debt row 15, added 2026-12-04).
    `best_match` in `eval/harvest.py` can replace a better match with
    a worse one, which moves findings from rewritten to deleted. Fix it
    with a test row first, re-harvest the 7 blogs and report old and
    new prec* side by side. Regenerate `eval/labels.jsonl`, and decide
    whether to turn off difflib's autojunk in both `harvest.py` and
    `external.py`. Update the blog counts in Sections 4.5 and 8.1 of
    the article. TF-026's H4 becomes final after this step. It goes
    before or with step 12, so the new blog labels come from the fixed
    function.
31. **Pool reading of two C6 patterns** (added 2026-12-05). The
    article's claim that pool findings of the corrective contrast are
    genuine less often than LLM findings rested on the 49% reading of
    `cc_coordinated` and `cc_cleft` (TF-010). `cc_negated_apposition`
    and `cc_parallel_sibling` had no pool reading of their own. Read
    20 pool findings of each from the tables behind the LRs. Done in
    session, with no task file: 12 of 20 and 10 of 20 genuine; see
    section 34.

Order: 9 and 10 are done. 11 and 7 do not depend on each other and can
run side by side. 14 goes after 11, so that one analysis measures the
fixed and split patterns. 8 needs 7 and uses 14's body ratios as its
prior (9's if 14 has not run). 16 goes after 7 and before 8, because
TF-009 found three detectors firing on normative spec text; 8 reads the
reports 16 reran, at one ticfinder version. 17 goes after 16 and before 8; it
changed no code, so 8 reads the TF-010 reports. Both parts of 8 are done,
so 15 can start at levels set from measured LRs. 12 needs new labels from blog editing, so
it goes when they exist. 13 comes after 8. 15 comes after 8, so its
levels come from measured LRs. It is done (TF-014, TF-015), with
every pattern at `low` until the user sets levels from section 23.
18 went after 15 and fixed the zero form's precision before any level
is set. 19 went after 18 and set the levels from its LR. 20 went after
19 and closed the debt rows. Step 13 is split in two. TF-019 (step 21)
did density (5.4): its null is the spec pool rate, its test set is the
blog harvest, and the register mismatch is recorded as a limit.
TF-020 (step 22) did subtree mining (5.5), the rest of step 13. Its
blind check did not find reduced object relatives: the miner can only
describe words that are present, and the zero form is marked by a
missing `that`. The four candidate groups the user chose go to a later
task that writes test rows and detectors for them, so they are measured
by the LR method of step 8 before any level is set. 12's blog editing
also collects accepted labels for the new constructions.
TF-021 (step 23) built three of the four groups and set their levels
from held-out LRs. Stacked clauses wait for a later task. The blog
test of the new constructions needs accepted labels, so it goes with
12's editing.
After TF-021 the roadmap was marked done except step 12.
Step 24 was added on 2026-12-01 for the article. It does not depend
on step 12, and its parts can run in any order. Steps 25 and 26 were
added on 2026-12-03, also for the article. Neither depends on step 12,
24 or each other. Both are done. Step 30 was added on 2026-12-04, and
it goes before or with step 12.

Technical debt outside the steps is in `planning/PROJECT_STATUS.md`,
and closed rows are in `planning/CLOSED_TECH_DEBT.md`. TF-018 closed
rows 1 to 4. Item 4, from TF-015, asked whether `en_core_web_trf`
raises precision on real text and whether it needs a GPU: its CPU
parse of the readings was done in step 18, no `trf` check is built,
and no GPU option is needed while `md` is the document model.

## 8. TF-001 results (2026-11-17)

**Step 1.** `harvest.py` reproduces the baseline. Every per-pattern row
matches section 4, and the regenerated `labels.jsonl` is identical to the
committed one. The accepted total in section 4 was a miscount; it is
142, corrected above.

**Step 2.** Bugs 1 to 3 fixed, each with a `tests.py` case that failed
before the fix.

1. Waiver ids hash the full sentence. Ids change for any finding whose
   sentence is over 240 characters: 17 of 142 waivers in `$PACINO/waivers`
   and 7 in `waivers/BLOG_bpu_14_directed_validation.waivers.json`. A normal
   run lists them as stale and names `--migrate-waivers`, which rekeys them.
   Migration cannot tell whether the sentence was edited past character 240
   since it was waived, so check the sentences it prints.
2. The em-dash pivot check tests tokens (`not`, `n't`) within the
   sentence. Across the pacino blogs, `notes/` and README (35 files) the
   substring false positives never occurred, so no finding changed subtype.
   Adding `never` produced one new high-confidence hit, "never again --
   fixed by ...", which is not a pivot, so `never` was left out.
3. A pattern that throws warns on stderr. `--strict` re-raises, and
   `tests.py` runs strict. No detector throws on any of the 35 files.

Harvest after, with migrated waivers. Accepted counts are unchanged. Eight
findings moved from `deleted` to `rewritten`, all with sentences cut at 240
characters before: harvest's similarity match now sees the whole sentence.

| pattern | rewritten | deleted | prec* before | prec* after |
|---|---|---|---|---|
| TRICOLON `tricolon` | 17 -> 19 | 138 -> 136 | 0.17 | 0.18 |
| ALTERNATIVE_FRAMING `af_rather_instead` | 11 -> 15 | 84 -> 80 | 0.37 | 0.44 |
| EM_DASH | 6 -> 8 | 11 -> 9 | 1.00 | 1.00 |

These are label corrections; the detectors did not change. Before the pacino waivers
were migrated, harvest showed those 17 waivers as `open`. All 24 were
migrated after TF-001 (entry contents unchanged, keys only), and
`labels.jsonl` was regenerated from the migrated waivers; the table above
is what it reports.


## 9. TF-002 results (2026-11-17)

**Baseline.** `make regress` passed and harvest matched the TF-001 numbers
row for row (142 accepted; `TRICOLON` 19 rewritten, 136 deleted, 84
accepted, prec* 0.18).

**`masked_pct` fix.** It is now computed over non-whitespace characters,
with `ticfinder_off` and `ticfinder_skip` regions left out of both sides.
A `cli` test with a fenced block mid-file reported 0.0 against an
expected 25.4 before the fix. It now passes. `--stats` and `--json` report
`md_masked_pct` and `code_masked_pct` alongside the total, and
`--no-code-mask` turns the new masker off. The figures quoted in the
TF-002 background (README 30%, BLOG_bpu_14 22%, BLOG_bpu_16 29%) counted
pragma regions as masked. Without them the figures are 24.5%, 20.6% and
20.8%. Only one file in the public corpus crosses the 40% warning:
`BLOG_fe_rtl_complete.md` at 46.4%. Nothing in `notes/`, README or
`samples/` does.

**The masker.** `mask_code_lines()` runs after the markdown patterns. It
scores each line on symbol density over `;{}()=[]<>` (balanced pairs
only, so link text and wrapped parentheses do not count), the share of
identifier-shaped tokens, a plain-word share used as a guard, and port,
declaration and register keywords. A code-like line is blanked when it
cannot be the middle of a sentence: it starts a block, follows a line that
ends with `.:;!?`, or follows another blanked line. A line that is very
dense in symbols and ends with `;`, `)`, `{`, `}` or `,` is blanked
anywhere. Lines containing inline code are left alone. Thresholds are
module constants with a comment on how each was set.

**Blogs: a null result.** Harvest after the change is identical to
harvest before, down to `labels.jsonl` byte for byte. The masker removed
no finding from the 7 blogs in either their draft or published form, so
prec* is unchanged for every pattern. The hypothesis fails on its second
condition: it removes nothing from the blogs. Across all 32 pacino blogs,
their drafts, `notes/`, README and `samples/` it blanks 3 lines, all real
expressions in `BLOG_bpu_2`, which is not a harvest blog. The harvest
blogs put their code in fences or backticks. Their identifier runs sit
inside backticks, and the masker leaves inline code alone by design.
The `TRICOLON` false positives in the blogs are prose lists, so they need
the licensing work in 5.2.

| file | markdown % | code % |
|---|---|---|
| BLOG_bpu_14_directed_validation | 20.6 | 0.0 |
| BLOG_bpu_15_specification_under_test | 16.3 | 0.0 |
| BLOG_bpu_16_external_anchors | 20.8 | 0.0 |
| BLOG_bpu_18_before_the_cluster | 21.4 | 0.0 |
| BLOG_bpu_20_cluster_simulation | 18.1 | 0.0 |
| BLOG_bpu_21_loop_predictor | 26.9 | 0.0 |
| BLOG_tools_1_ticfinder | 13.1 | 0.0 |
| notes/bugs-2026-09-08 | 23.4 | 0.0 |
| notes/competitive-review | 19.8 | 0.0 |
| README | 24.5 | 0.0 |

**Waivers.** The masked text of every waivered document is unchanged, so
no waiver in `$PACINO/waivers` or `waivers/` goes stale. The 3 stale
entries in `waivers/BLOG_bpu_13_contradiction_detection.waivers.json`
show with and without `--no-code-mask`, so they predate this change.

**Specs corpus.** Aggregates only. 36 text files and 18,315 lines, 2 of
them under 20 lines; one `.docx` was skipped. The specs share a directory
with the other writing samples, so all 36 were pooled.

| measure | value |
|---|---|
| words, raw | 97,901 |
| words after markdown masking | 87,301 |
| words after code masking | 81,921 (6.2% fewer than markdown alone) |
| code-masked % per file | min 0.0, median 0.3, max 33.5, none over 40, 12 at zero |
| markdown-masked % per file | min 0.0, median 3.2, max 55.2, 3 over 40 |

The first version of the masker missed two kinds of line. A netlist
instance line is a cell name plus one long port-map token, so the guard
read the cell name as half prose. A code line after an unpunctuated label
looked like the middle of a sentence. The dense-symbol
rule was added with test rows for both. It took the code-masked maximum
from 24.0% to 33.5% and cut the dense-symbol lines left in from 186 to 23.
The blogs did not change.

Spot-check, by random sample and per file:

- Over-masking by the code masker is small. 39 of 40 sampled blanked lines
  were code. In about 7 files a few short non-code lines go: bracketed
  redaction placeholders on their own line, and short labels in
  parentheses. Each such file loses only a few lines.
- Under-masking affects about 10 of 36 files. Of 40 sampled kept lines
  with code signals, about 11 were code. The kinds: DSL lines of the form
  `name : value.call(arg)` whose keywords read as words, code lines that
  end in a prose comment (`#`, `//` or a tab-separated description), XML
  attribute lines, bit-encoding table rows, and comment rule lines.
- The larger problem is in markdown masking. The 4-space indented-code
  rule blanks about 530 lines of indented prose in 6 plain-text files, and
  it accounts for all 3 files over 40%. In plain text, indentation is
  layout. This over-masking removes human prose from the base rates, which
  is the opposite error to the one this task set out to fix.

**Before 5.3 uses the specs:** (1) do not apply the indented-code rule to
`.txt` files, or let the code masker decide indented lines; (2) score a
line with a trailing `#` or `//` comment on the code part only; (3) add
the `name : value` DSL form. Each needs test rows from the failure kinds
above, written without quoting the specs.


## 10. TF-003 results (2026-11-18)

### Phase 1: masking fixes

**Baseline.** `make regress` passed. Harvest matched section 9 on every
row. `labels.jsonl` was byte-identical to the committed file. The
specs aggregates matched TF-002 exactly (97,901 / 87,301 / 81,921 words;
words counted as runs of ASCII letters).

**Changes.** Each one has test rows that failed before it.

1. `mask_markdown(..., markdown=True)`. With `markdown=False` the 4-space
   indented-code rule is skipped and indented lines go to the code masker.
   `analyse()` sets it from the file suffix with `is_markdown_path()`:
   `.md`, `.markdown`, `.mdown`, `.mkd` and `.mkdn` are markdown, and any
   other suffix, or none, is plain text. The default is markdown, so
   `harvest.py`, which calls `mask_markdown(text)` directly and writes its
   temporary files as `.md`, behaves as before.
2. Trailing comments. A line is scored twice, on the whole line and on
   the part before a trailing `//` or `#`, and it is code when either
   reads as code. The whole line is blanked, comment included. The marker
   must follow whitespace; `#` must also be followed by whitespace, which
   keeps "TD #104" and URLs out. Scoring only the code part lost 5 lines
   that had scored as code with their comment, hence both.
3. DSL statements. `name : obj.call(arg)` and `name : a.b(c).d(e)`, with
   one or two name words and one or more call chains, are blanked
   wherever they sit, like the dense-symbol lines. Glossary lines
   ("Term: a description") and "Note: ..." lines have no call chain and
   are kept.

**Harvest.** Identical before and after: summary and `labels.jsonl` byte
for byte. The blogs are markdown, so the indented-code rule still applies
to them, and they have no DSL lines or code lines with trailing comments
outside fences.

**Public files.** The masked text of all 32 pacino blogs, `notes/`,
README, `samples/` and every waivered document is unchanged. Per-file
shares for the harvest blogs, `notes/` and README are the section 9
figures. No waiver goes stale in `$PACINO/waivers` or `waivers/`; the 3
stale entries in `waivers/BLOG_bpu_13_contradiction_detection.waivers.json`
predate TF-002.

**Specs corpus.** Aggregates only, 36 text files.

| measure | TF-002 | TF-003 phase 1 |
|---|---|---|
| words, raw | 97,901 | 97,901 |
| words after markdown masking | 87,301 | 96,053 |
| words after code masking | 81,921 | 89,371 |
| words removed by the code masker | 5,380 | 6,682 |
| markdown-masked % per file (min / median / max, over 40) | 0.0 / 3.2 / 55.2, 3 | 0.0 / 0.7 / 49.2, 1 |
| code-masked % per file (min / median / max, over 40) | 0.0 / 0.3 / 33.5, 0 | 0.0 / 0.6 / 34.6, 0 |
| total masked % per file (min / median / max, over 40) | 0.0 / 9.2 / 55.2, 3 | 0.0 / 2.2 / 49.2, 1 |

The one file over 40% is a `.md` file with 14 fenced blocks, so its
masking is correct. By line: 1,592 lines were blanked by the
indented-code rule before. Of these, 1,069 are now kept, 126 are blanked
by the code masker, and 397 are still markdown-masked (the two `.md`
files). The code masker blanks 79 lines it kept before, and keeps 4 it
blanked before. Those 4 were judged by their neighbours, and the
neighbours changed when indented prose came back.

Spot-check, random samples of 40, nothing quoted:

- Lines restored from the indented-code rule: 30 prose or headings, 7
  code, 3 table or layout cells. About a fifth of the restored lines are
  code the masker does not catch: shell commands, single assignments,
  mnemonic listings and comment lines. The code-masked share still rose:
  the code masker now blanks 126 of the formerly indented lines and 79
  lines it kept before.
- Lines newly blanked by the code masker: 40 of 40 code, from two
  samples. No new over-masking was found.
- Kept lines with code signals: 17 of 40 code. TF-002 found 11 of 40, but
  its pool held no indented lines. About half of the remaining misses are
  whole-line comment and rule lines (`//...`, `# ----`). The rest are
  assembly lines, bit-encoding rows, pseudocode and fragments.

**Verdict.** The phase 1 hypothesis holds on each of its three failure
conditions: (1) harvest is unchanged; (2) the code-masked share rose;
(3) the spot-checks found no new over-masking. One qualification: about
190 code lines came back with the indented prose, an estimate from 7 of
40 sampled.

**Deferred.** Whole-line comment and rule lines are the largest
remaining kind of missed code. Next come assembly lines and bit-encoding
rows. All need test rows written without quoting the specs.

### Phase 2: TRICOLON referent score, a null result

**Baseline.** Harvest after the phase 1 commit is identical to the
phase 1 harvest, and `labels.jsonl` is unchanged.

**Offline test.** All 239 `tricolon` rows in `labels.jsonl` were matched
back to their series and scored. A member is a referent when it holds
inline code or an identifier shape, a proper noun, a number, or a noun
phrase that recurs word for word in the document. The score is the share
of referent members. Full method and tables are in
`notes/tricolon-referent-null-2026-11-18.md`.

| score | AUC, accepted over rewritten |
|---|---|
| current label | 0.53 |
| referent score, as specified | 0.49 |
| referent score, core phrase only, clause members not referents | 0.61 (95% interval 0.47 to 0.72) |
| the series has no clause members | 0.63 |

As specified, the score carries no signal. Mean scores are 0.55 for
accepted and 0.56 for rewritten. Clause members with identifiers in them
score as referents, and the rewritten blog sentences are full of
identifiers. The stricter reading's gain comes from noun lists against
clause lists. Within noun lists it does not separate (means 0.64 and
0.62).

**Decision.** Null result. No detector code changed, so no waiver moves. Steps 9 to 12 of TF-003 did not run, so
`harvest.py` has no `--by-subtype`.

**Lead.** Clause series hold 15 of 19 rewritten and 44 of 84 accepted
(prec* 0.25). Noun series hold 4 and 40 (prec* 0.09). This was found
after looking at the data. It needs fresh labels before it becomes a
detector change.

## 11. TF-004 results (2026-11-18)

### arXiv cs.AR abstracts before and after LLMs

**Data.** The arXiv API, primary category `cs.AR` only, by
first-version date. Pre window: 2018-01-01 to 2021-12-31, 955 papers.
Post window: 2025-01-01 to 2026-11-17 (the latest available), 2,627
papers. Neither window exceeds 3,000, so nothing was sampled. 797 and
1,307 cross-listed papers were counted and excluded. Abstracts and
metadata are cached under `private/arxiv/`; the committed table is
`eval/arxiv-rates-2026-11-18.md`, which holds aggregates only.

**Papers per year.** The windows differ in size because `cs.AR` grew.
Per year, post has about 5.7 times as many primary papers as pre
(about 1,370 a year against 240). Rates are per 1,000 words and mean
length barely changed, so the imbalance does not bias the rates. It
makes the pre side the main source of interval width. A shift in topic
mix (ML and LLM hardware) came with the growth; see the caveats below.

**Completeness check.** The set `cs:cs:AR` was harvested through
OAI-PMH (`oaipmh.arxiv.org/oai`, `from=2018-01-01`, 7 pages) as an
independent count. OAI's `<created>` field is not the v1 date (some
2018 papers show 2022), so the comparison dates papers by the YYMM
prefix of the arXiv id. Columns 3 to 5 use that dating. Column 2 is the
API's v1 date, which the windows use.

| year | API primary, v1 date | OAI primary, id year | API primary, id year | OAI only | API cross-listed, excluded |
|---|---|---|---|---|---|
| 2018 | 122 | 122 | 122 | 0 | 128 |
| 2019 | 136 | 136 | 136 | 0 | 109 |
| 2020 | 310 | 308 | 308 | 0 | 221 |
| 2021 | 387 | 388 | 388 | 0 | 339 |
| 2025 | 1,116 | 1,105 | 1,103 | 2 | 598 |
| 2026 (to Nov 17) | 1,511 | 1,524 | 1,524 | 0 | 709 |

The API missed no paper in either window. The 2 OAI-only papers have
v1 dates of 2024-12-20 and 2024-12-31 and January 2025 ids, so they are
outside the post window. Every API paper is primary `cs.AR` in OAI as
well. The two datings differ near month ends, where a late submission
gets the next month's id. `eval/arxiv_rates.py check` reruns the
check from the harvested pages in `private/arxiv/oai/` (`--refresh`
harvests again). It exits 1 if the fetch missed a paper.

**Method.** `eval/arxiv_rates.py fetch` and `analyse`. LaTeX math and
reference commands are blanked in place, and `\emph{}`-style commands
keep their argument. ticfinder runs with its defaults (`en_core_web_md`,
code masker, phrase lists) at commit 69e1743 with no uncommitted
changes. Each abstract is written as a `.txt` file, since abstracts are
not markdown. Rates are pooled findings per 1,000 words. Intervals come
from a bootstrap over papers: 2,000 draws, seed 4004.

**Sanity measures.**

| measure | pre | post |
|---|---|---|
| words analysed | 179,136 | 500,093 |
| mean abstract length, words | 187.6 (183.9 to 191.2) | 190.4 (188.5 to 192.2) |
| LaTeX-masked share of non-space characters | 0.21% | 0.46% |
| Unicode em and en dashes | 0 | 0 |

Length barely moved, so it does not explain the changes in rate.
The arXiv API serves abstracts in ASCII. `EM_DASH` finds nothing in
either window, so the hypothesis cannot be tested for it here. A proxy
(TeX `---` and spaced ` -- `) went from 0.24 to 0.32 per 1,000 words,
ratio 1.32 (0.85 to 2.25): flat, with few instances.

**Results per construction** (ratio of post rate over pre rate, 95%
interval; rows with fewer than 20 findings left out):

| construction | pre rate | post rate | ratio | verdict |
|---|---|---|---|---|
| `PARTICIPIAL_TAIL` | 1.81 | 5.67 | 3.14 (2.79 to 3.57) | rose |
| `DISGUISE_METAPHOR` | 0.02 | 0.05 | 2.87 (1.10 to inf) | rose, false positives |
| `TRICOLON` | 4.24 | 6.11 | 1.44 (1.32 to 1.56) | rose |
| `CONSULTANT_REGISTER` | 1.65 | 2.35 | 1.43 (1.23 to 1.67) | rose |
| `LLM_DICTION` | 2.99 | 3.81 | 1.27 (1.14 to 1.44) | rose |
| `ABSTRACT_ADVERB` | 0.69 | 0.88 | 1.27 (1.02 to 1.59) | rose |
| `ALTERNATIVE_FRAMING` | 0.76 | 0.94 | 1.23 (1.02 to 1.51) | rose |
| `HOLLOW_BOOSTER` | 0.06 | 0.08 | 1.43 (0.79 to 3.56) | flat |
| `EMPHATIC_REFLEXIVE` | 0.07 | 0.09 | 1.30 (0.74 to 2.63) | flat |
| `CORRECTIVE_CONTRAST` | 0.21 | 0.22 | 1.04 (0.71 to 1.57) | flat |
| `BORROWED_RIGOUR` | 0.31 | 0.31 | 1.02 (0.74 to 1.45) | flat |
| `VAGUE_QUANTIFIER` | 0.87 | 0.73 | 0.85 (0.70 to 1.03) | flat |
| `FRAME_MARKER` | 0.09 | 0.02 | 0.27 (0.12 to 0.56) | fell, mixed |

**Within constructions** the split is often sharper than between them:

- `ALTERNATIVE_FRAMING`: `rather than` rose 3.84 (2.29 to 8.06).
  `instead of` (1.07), `less ... than` (1.20) and `more ... than` (0.79)
  were flat. The harvest labels agree: by subtype, `rather than` has prec*
  0.54 on the blogs and `instead of` 0.12.
- `TRICOLON`: `list-like` rose 1.56 and `enumeration` 1.49; `figure` was
  flat at 1.00. The blog prec* order is the same (0.22, 0.12, 0.10).
- `PARTICIPIAL_TAIL`: the rise is in particular verbs. `Enabling` rose
  6.6 times, `achieving` 4.5, `demonstrating` 8.1, `highlighting` and
  `leaving` from zero to 45 and 48. `Using`, `resulting` and `allowing`
  were flat.
- Phrase lists: `leverages` rose 3.5, `landscape` 4.7, `essential` 1.9,
  `comprehensive` 1.6 and `increasingly` 2.0. `Dynamic`, `paradigm`,
  `robust`, `crucial` and `optimize` were flat. `A wide range of` (0.37)
  and `a variety of` (0.16) fell.

With about 20 pattern rows tested at 95%, one or two verdicts near an
interval edge are expected by chance.

**Sanity reading.** 20 random findings per window (all of them when
fewer) for the three constructions with the largest change in either
direction, among rows with at least 20 findings. Counts only.

| construction | pre: real / read | post: real / read |
|---|---|---|
| `PARTICIPIAL_TAIL` | 17 / 20 | 20 / 20 |
| `DISGUISE_METAPHOR` | 0 / 3 | 0 / 20 |
| `FRAME_MARKER` | 8 / 16 | 6 / 12 |

- `PARTICIPIAL_TAIL` is accurate here. The 3 misses were parse errors:
  a gerund subject, a participle inside a from/to phrase, and one inside
  a parenthetical example.
- `DISGUISE_METAPHOR` has no real instance. Every `pose` finding is
  `posing (significant) challenges`, and every `pass` finding is literal
  (`passing tests`, `message passing`). `pose` and `pass` are in the
  always-metaphorical set, so the detector fires without `as`. Its
  rise measures `posing challenges`, a phrase that did rise, under the
  wrong id. A fix needs a test row first (requiring `as`, as in
  `poses as` and `passes for`); this task could not change `tools/`.
- `FRAME_MARKER` changed composition. `It is important to` and
  `it is worth mentioning` (7 pre, 0 post) are advance organizers.
  `In today's ...` is mostly a plain time phrase (counted as not real,
  except one `in today's era`). `At its core,` (6 post) is an organizer;
  `At its core is a ...` (4 post) describes a component and was counted
  as not real. With 28 findings the fall is not reliable.

**Verdict.** The hypothesis holds in part. It is not a null result: six
constructions rose beyond their intervals, and the measured risers
match the blog labels where both exist. Two of its predictions failed.
`TRICOLON` was expected flat and rose 1.44, carried by `list-like` and
`enumeration`. `EM_DASH` could not be tested on ASCII abstracts.

**What it implies for confidence in the academic register.**

- Raise: `PARTICIPIAL_TAIL` (3.1 times, accurate here), and
  `rather than` as its own pattern or subtype. A lemma list for the participial
  verbs that rose is a candidate pattern split.
- Keep low and treat as a rate signal: `TRICOLON` `list-like` and
  `enumeration` (about 1.5 times), via density (5.4). `figure` is
  ordinary academic English.
- Lower in this register: `CORRECTIVE_CONTRAST` `cc_coordinated`,
  `BORROWED_RIGOUR`, `af_less_than`, `instead of`, `VAGUE_QUANTIFIER`
  and the flat `LLM_DICTION` words (`dynamic`, `paradigm`, `robust`,
  `crucial`). Their rates did not move, so here they mark the register.
  They do not mark LLM influence.
- Split by phrase: `LLM_DICTION` and `CONSULTANT_REGISTER` hold both
  risers and flat words. Per-phrase confidence fits the data better
  than one confidence per list.
- Fix before trusting: `DISGUISE_METAPHOR` (`pose`, `pass` without
  `as`).

The post window mixes human and LLM-assisted papers, so each ratio
understates the LLM rate. Topic also shifted (LLM accelerators
and LLM-for-EDA papers are new in 2025 to 2026), which genre matching
does not remove. These ratios fit the empirical-Bayes prior in 5.3.
They are not LRs.

### harvest.py by subtype

`eval/harvest.py --by-subtype` groups the summary by construction,
pattern and subtype. `--summary-only PATH` regroups an existing
`labels.jsonl` without loading spaCy or reading `$PACINO` (about 0.1 s).

**Parsing rule.** Take the last `[...]` group at the end of
`label_text`. If it starts with a member-count field (`3-part NOUN, `
or `3 clauses, `), drop that field. Otherwise the whole bracket is the
subtype. A label with no bracket groups as `-`. The rule does not split
on every comma, because `[X, not Y]` and `[cleft, across sentences]`
are single names with commas in them. Splitting would merge
`cc_negated_apposition` `X, not Y` into a `not Y` row.

**Byte identity.** Without the option, a full harvest before and after
the change gave the same summary and `labels.jsonl`, byte for byte, and
both match the committed `labels.jsonl`. `--summary-only` on the
committed file prints the same summary. A full harvest with
`--by-subtype` writes the same `labels.jsonl`, and its summary equals
the regrouped one.

**Check against TF-003's hand counts** (`TRICOLON tricolon`):

| subtype | accepted | rewritten | deleted | prec* | TF-003 by hand |
|---|---|---|---|---|---|
| `list-like` | 52 | 15 | 89 | 0.22 | 52 / 15 / 89 |
| `enumeration` | 23 | 3 | 39 | 0.12 | 23 / 3 / 39 |
| `figure` | 9 | 1 | 8 | 0.10 | 9 / 1 / 8 |

No difference. `tools/tests.py` is unchanged; this table stands in for
a test row.

## 12. TF-005 results (2026-11-18)

### arXiv cs.AR paper bodies, a pilot

**Data.** Each window's TF-004 primary `cs.AR` ids were shuffled with
seed `20261118-bodies-<window>` and walked in order until 200 papers
had usable LaTeX source. Source came from
`export.arxiv.org/e-print/<id>v1`, the v1 version, so a pre-window body
cannot hold a later revision. The API abstracts are the latest version,
as in TF-004. Source, expanded text and findings are under
`private/arxiv/`; the committed table is `eval/arxiv-bodies-2026-11-18.md`.

| measure | pre | post |
|---|---|---|
| walked / kept | 246 / 200 | 223 / 200 |
| skipped: PDF only | 41 | 13 |
| skipped: no main file found | 0 | 8 |
| skipped: under 300 words after masking | 4 | 2 |
| skipped: placeholder text (pages as images) | 1 | 0 |
| body words (all sections) | 1,298,043 | 931,293 |
| mean paper length, words | 6,490 | 4,656 |
| abstract words | 38,478 | 37,794 |

The pre side lost more papers to PDF-only source, which may select for
LaTeX users. Post papers are shorter. Rates are per 1,000 words, so
length does not bias them.

**Method.** `eval/arxiv_bodies.py`. The main file is the one with
`\documentclass` and `\begin{document}`; `\input` and `\include` are
expanded. A LaTeX masker blanks in place: preamble, comments, back
matter, math, floats and code with their captions, references,
footnotes, headings, command names, the abstract and the
acknowledgements. Text commands keep their argument. TeX `---` becomes
U+2014. `selftest` holds 64 rows on synthetic LaTeX. Sections are
classified from `\section` headings: the first section or an
"introduction" heading is introduction, then conclusion, related and
body by keyword. ticfinder ran with its defaults at 69e1743 (sha256
c1c7d5943a28), with no uncommitted changes. The bootstrap uses 2,000
draws over papers, seed 5005, with one index matrix per window shared
by all text types, so the comparisons between text types are paired.

**Masking checks.** The median masked share inside the kept body is
29.9% pre and 33.8% post; 39 and 56 papers exceed 40%, almost all
because of large figures and tables. No float was left unclosed. A
spot-check of 40 random masked sentences per window found LaTeX
residue in 1 pre and 0 post, under the pilot limit of 2. An automatic
scan of all 102k sentences found user reference macros
(`\Fig{fig:x}`) leaking label keys; the masker drops them now, with
self-test rows.

**Hypothesis: abstract ratios hold for bodies.** Rows with at least 20
findings in both windows of both text types. Ratio is post rate over
pre rate.

| construction | abstract ratio (95% CI) | body ratio (95% CI) | body over abstract (95% CI) | inside |
|---|---|---|---|---|
| `PARTICIPIAL_TAIL` | 3.31 (2.51 to 4.53) | 4.06 (3.46 to 4.74) | 1.22 (0.88 to 1.61) | yes |
| `TRICOLON` | 1.80 (1.48 to 2.23) | 1.41 (1.27 to 1.57) | 0.79 (0.63 to 0.95) | no |
| `LLM_DICTION` | 1.20 (0.90 to 1.60) | 1.29 (1.03 to 1.63) | 1.08 (0.81 to 1.44) | yes |
| `CONSULTANT_REGISTER` | 1.16 (0.79 to 1.73) | 1.52 (1.19 to 1.96) | 1.31 (0.89 to 1.94) | yes |
| `ALTERNATIVE_FRAMING` | 1.10 (0.67 to 1.85) | 1.17 (1.02 to 1.34) | 1.06 (0.64 to 1.73) | yes |
| `VAGUE_QUANTIFIER` | 0.96 (0.61 to 1.53) | 1.10 (0.74 to 1.56) | 1.14 (0.66 to 1.97) | yes |
| `ABSTRACT_ADVERB` | 0.93 (0.54 to 1.60) | 1.84 (1.50 to 2.25) | 1.98 (1.21 to 3.34) | no |

The hypothesis holds for 5 of 7 constructions, so it is not rejected.
The test is weak: 200 abstracts hold about 38k words per window, and
the abstract intervals are wide. The two exceptions differ in kind.

- `TRICOLON`: the sample's abstract ratio (1.80) is high against the
  full TF-004 set (1.44, 1.32 to 1.56). The body ratio (1.41) agrees
  with TF-004. The exception comes from the 200-abstract sample.
- `ABSTRACT_ADVERB`: the body ratio (1.84) is above both the sample
  abstract ratio and TF-004's (1.27, 1.02 to 1.59). This construction
  rose more in bodies.

**Alternative: LLM editing concentrates in abstracts and
introductions.** The introduction ratios lie inside the abstract
intervals for all 7 rows. The body ratios are not smaller. For 8 of
10 rows the body ratio lies inside the introduction interval. The two
exceptions are larger in bodies: `ABSTRACT_ADVERB` by 1.54 times and
`BORROWED_RIGOUR` by 2.35 times. Only `TRICOLON` is smaller in bodies than
in sample abstracts. The data does not support the alternative for
these constructions.

**Related work and conclusions.** The report also compares these
sections with abstracts and with bodies. Related sections hold 167k
words pre and 105k post. Conclusions hold 46k and 32k. Against abstracts, the section
ratio lies inside the abstract interval for 6 of 7 rows (related) and
5 of 6 (conclusion). Body intervals are narrow, so the fairer test
against bodies is the paired ratio of ratios. Its interval excludes 1
for five rows:

| row | section over body (95% CI) |
|---|---|
| related: `ALTERNATIVE_FRAMING` | 1.48 (1.11 to 1.95) |
| related: `ABSTRACT_ADVERB` | 0.69 (0.51 to 0.94) |
| related: `BORROWED_RIGOUR` | 0.52 (0.30 to 0.97) |
| conclusion: `TRICOLON` | 1.36 (1.07 to 1.72) |
| conclusion: `ABSTRACT_ADVERB` | 0.52 (0.29 to 0.88) |

For `PARTICIPIAL_TAIL` the conclusion ratio is 1.60 times the abstract
ratio (1.05 to 2.41). These sections have few findings. With about 40
paired comparisons, one or two of these rows could be chance.
`ABSTRACT_ADVERB` and `BORROWED_RIGOUR` rose most in body sections.

**What changed most in bodies** (construction or pattern, at least 20
findings):

| row | pre rate | post rate | ratio (95% CI) | in TF-004 abstracts |
|---|---|---|---|---|
| `EM_DASH` | 0.18 | 0.95 | 5.28 (2.87 to 10.98) | not measurable |
| `cc_negated_apposition` | 0.02 | 0.10 | 4.96 (2.37 to 11.53) | too few |
| `PARTICIPIAL_TAIL` | 1.13 | 4.57 | 4.06 (3.46 to 4.74) | 3.14 |
| `HOLLOW_BOOSTER` | 0.06 | 0.18 | 3.31 (2.25 to 4.93) | flat, few |
| `af_rather_instead` | 0.29 | 0.74 | 2.51 (2.01 to 3.14) | 2.15 |
| `ABSTRACT_ADVERB` | 0.47 | 0.86 | 1.84 (1.50 to 2.25) | 1.27 |
| `BORROWED_RIGOUR` | 0.16 | 0.26 | 1.60 (1.16 to 2.18) | 1.02, flat |
| `CORRECTIVE_CONTRAST` | 0.29 | 0.40 | 1.41 (1.06 to 1.91) | 1.04, flat |
| `af_less_than` | 0.74 | 0.47 | 0.64 (0.53 to 0.78) | 0.90, flat |
| `EMPTY_FRAME` | 0.11 | 0.07 | 0.62 (0.39 to 0.96) | too few |
| `HEDGE_STACK` | 0.02 | 0.01 | 0.25 (0.05 to 0.73) | too few |

`BORROWED_RIGOUR` and `CORRECTIVE_CONTRAST` were flat in abstracts and
rose in bodies. TF-004 listed both as candidates to lower in this
register; the body data says to keep them. `HEDGE_STACK` fell, on 26
findings.

**`EM_DASH`.** Bodies have the dashes that abstracts lack. The kept
text held 259 TeX `---` pre and 350 post, and 1 Unicode em dash pre
against 433 post. The rate rose in every section, from 3.6 times in
introductions to 8.8 in conclusions (55 findings there). One caveat:
spaced ` -- ` (219 pre, 195 post) is an en dash in TeX that some
authors use as an em dash, and ticfinder does not count it. Counted as
em dashes, they bring the ratio over all sections from 4.9 to about
3.3. Either way it rose.

**Sanity reading.** 20 random body findings per window for the three
constructions with the largest body ratio change (`EM_DASH`,
`PARTICIPIAL_TAIL`, `HEDGE_STACK`), plus `HOLLOW_BOOSTER` since
`EM_DASH` was in the three. Counts only.

| construction | pre: real / read | post: real / read |
|---|---|---|
| `EM_DASH` | 19 / 20 | 18 / 20 |
| `PARTICIPIAL_TAIL` | 18 / 20 | 20 / 20 |
| `HEDGE_STACK` | 20 / 20 | 4 / 4 |
| `HOLLOW_BOOSTER` | 15 / 20 | 20 / 20 |

- `EM_DASH` misses are en dashes in a byte range and in a hyphenated
  compound.
- `PARTICIPIAL_TAIL` misses are a participle followed by a coordinated
  main verb, and a gerund subject.
- `HOLLOW_BOOSTER` misses are all the manner adverb `significantly,`
  before a comma (`drop significantly, about 73%`). Post findings are
  sentence-initial `Notably,`, `Crucially,` and `Importantly,`. The
  misses sit in pre, so the true ratio is higher than 3.3. A fix needs
  a test row first.

**Check against TF-004.** The sample's abstract counts equal the
TF-004 per-paper counts for the same papers. The sample's abstract
ratio lies inside the TF-004 interval for 9 of 17 rows, and the TF-004
ratio lies inside the sample interval for 14 of 17. A 200-paper
interval is two to three times as wide as the TF-004 one, so about half
the sample points are expected inside it by sampling alone. The rows
where neither holds are `TRICOLON` (above) and `FRAME_MARKER` (5 and 0
findings). This is what sampling 200 papers costs: abstract ratios from
the pilot alone are not reliable, and bodies give 25 to 34 times the
words.

**For step 8.** Use the body ratios (all sections) as the prior, with
the TF-004 abstract ratios as a check. Bodies are closer to the design
register and hold 25 to 34 times the words per paper. They also give
`EM_DASH` a value. Where the two agree, either serves. Where they differ
(`ABSTRACT_ADVERB`, `BORROWED_RIGOUR`, `CORRECTIVE_CONTRAST`), the body
value is the one in register. Both remain ratios over a mixed post
window, so they understate the LLM rate and are not LRs. The topic
shift noted in section 11 applies here too.

**A full run.** Worth doing. The pre window has 955 papers, and at this
pilot's skip rate about 775 have usable source, which would give about
four times the pre words. That narrows the intervals for the rare rows
(`HEDGE_STACK`, `GAPPED_ANTITHESIS`, `cc_parallel_sibling`,
`DISGUISE_METAPHOR`) and makes subtype splits measurable. Do it after
steps 10 and 11, so that one analysis measures the fixed and split
patterns. The source cache is reusable; analysis took about 4 seconds
per paper.

## 13. TF-006 results (2026-11-18)

Both fixes follow the same method. Test rows come first and fail
before the change. `make regress` and `harvest.py --by-subtype` run
before and after. `eval/arxiv_recheck.py` takes the stored arXiv
findings for one construction (TF-004 abstracts, TF-005 bodies),
parses each stored sentence on its own, and runs the committed and the
new detector on it. A stored finding is reproduced when the old code
gives the same matched text. It is kept when a new span covers it. The
adjusted rate is kept findings over the words in the private per-paper
tables, a point estimate. The committed arXiv reports were not rerun
(step 14).

### Phase 1: `DISGUISE_METAPHOR`

**Fix.** `pose` and `pass` fire only with an `as` frame. The frame
must be intransitive (`posing as`), reflexive (`passing itself off
as`) or have `off` (`passed off as`). A literal `as` use is passive or
has an object: `is passed as an argument`, `is posed as an integer
program`, `passing it as an argument`. Those stay silent. `pass for`
is not supported, because `passing for all seeds` is literal in
verification prose and parses the same way as the disguise use. The
other verbs are unchanged. 14 new rows; 7 of the 11 negatives failed
before the fix. The other 4 were already silent. The detector reads
only participles, so it never fired on finite `pose` or `passes`.

**Harvest.** The 3 `DISGUISE_METAPHOR` labels were all literal `pass`
(1 accepted, 2 deleted, 0 rewritten). All 3 drop out, so prec* cannot
be measured before or after. Totals went from 142 accepted, 54
rewritten and 304 deleted to 141, 54 and 302. No other row changed.
The one accepted label has a waiver in the pacino waiver directory,
which now matches nothing and shows as stale.

**arXiv recheck.**

| source | window | stored | reproduced | kept | stored /1k | kept /1k |
|---|---|---|---|---|---|---|
| TF-004 abstracts | pre | 3 | 3 | 0 | 0.017 | 0.000 |
| TF-004 abstracts | post | 24 | 23 | 0 | 0.048 | 0.000 |
| TF-005 bodies, all sections | pre | 20 | 19 | 2 | 0.015 | 0.002 |
| TF-005 bodies, all sections | post | 24 | 24 | 2 | 0.026 | 0.002 |

The isolated parse reproduces 69 of 71 stored findings. The new code
adds none. The adjusted body ratio is 1.39 on 2 findings against 2, so
it carries no information. The abstract ratio is undefined.

**Reading.** Counts only.

| group | real / read |
|---|---|
| pre dropped | 0 / 20 (all) |
| post dropped | 0 / 20 (sampled from 45) |
| pre kept | 0 / 2 |
| post kept | 0 / 2 |

The other 25 post findings were scanned for `off`, `-self` and
`posing as`, and none matched. Dropped findings are `posing ...
challenges` and literal `pass` (`passing tests`, `message passing`,
`passed as input`). Three of the 4 kept findings come from `mask ...
as` and `package ... as`, which this fix did not change. The fourth is
`passing off ... as`, used literally about counterfeit parts.

**Verdict.** The hypothesis holds. The fix removes every false
positive read and loses no real instance. The TF-004 rise for this
construction measured `posing challenges`. A candidate follow-up is a
literal `package as` and `mask as` with an `as` frame, which needs
rows first.

### Phase 2: `HOLLOW_BOOSTER`

**Phrase rows.** `test_detectors()` routes a row whose id is a phrase
construction (built in or from the phrase file) through
`analyse(..., only={cid})`. The verbose detector output for the
existing rows is identical before and after the change.

**Fix.** `significantly` left the shared booster pattern. It now has
three patterns: `Significantly ,` with `IS_SENT_START`, `More` or
`Most significantly ,` at the start of a sentence, and `Even more` or
`Even most significantly ,` there. The other booster words keep their
pattern and span. Phrase patterns carry no pattern name, so the
fingerprint of a finding that keeps its span is unchanged. 12 new
rows; the 3 manner-adverb negatives failed before the change.

The first version used `IS_SENT_START` alone. On the stored findings
it dropped 2 real boosters, `More significantly,` and `Even more
significantly,`, so the two `more` patterns were added with rows first.
The Matcher cannot look behind a token, so those spans start at `More`
or `Even`. This changes the matched text and fingerprint of those
findings only. No waiver holds `HOLLOW_BOOSTER`. A mid-sentence
comparative (`area grew more significantly, by about 40%`) stays
silent, which is why the `more` patterns are anchored at the start of
the sentence.

**Harvest.** No `HOLLOW_BOOSTER` labels. Summary and `labels.jsonl` are
byte-identical before and after.

**arXiv recheck.** The old code reproduces every stored finding, and
the new code adds none.

| source | window | stored | kept | stored /1k | kept /1k |
|---|---|---|---|---|---|
| TF-004 abstracts | pre | 10 | 9 | 0.056 | 0.050 |
| TF-004 abstracts | post | 40 | 37 | 0.080 | 0.074 |
| TF-005 bodies, all sections | pre | 74 | 57 | 0.057 | 0.044 |
| TF-005 bodies, all sections | post | 158 | 148 | 0.170 | 0.159 |
| TF-005 body sections | pre | 51 | 39 | 0.056 | 0.042 |
| TF-005 body sections | post | 121 | 114 | 0.184 | 0.173 |

| source | stored ratio | adjusted ratio |
|---|---|---|
| TF-004 abstracts | 1.43 | 1.47 |
| TF-005 bodies, all sections | 2.98 | 3.62 |
| TF-005 body sections | 3.31 (2.25 to 4.93) | 4.07 |

The 3.31 in section 12 is the `body` section type. All sections give
2.98 in the committed report. Both adjusted ratios rose, as predicted,
because the removed findings sit mostly in pre.

**Reading.** Counts only.

| group | real / read |
|---|---|
| pre dropped | 0 / 18 (all) |
| post dropped | 0 / 13 (all) |
| pre kept | 20 / 20 (sampled from 66) |
| post kept | 20 / 20 (sampled from 185) |

Every dropped finding is a manner or degree adverb before a comma
(`slowed down significantly, resulting in`). Kept findings are
`Notably,`, `Importantly,`, `Crucially,`, `Critically,` and the two
`more significantly,` forms.

**Not covered.** In markdown the bullet token takes the sentence start,
so `- Significantly,` and `**Significantly,**` no longer fire.
`And, significantly,` does not fire either. Neither form occurs in the
pacino markdown, and `\item` is blanked in the arXiv text.

**Verdict.** The hypothesis holds with one correction. Sentence-initial
use alone dropped `More significantly,`, a real booster. With the
`more` patterns, the fix removes 31 false positives and no real
instance. The adjusted body ratio rises from 3.31 to 4.07.

## 14. TF-007 results (2026-11-19)

Step 11: pattern splits and interim confidence from the TF-004 and
TF-005 ratios. Each phase ran `make regress` and `harvest.py
--by-subtype` before and after.

### Interim confidence rule

Used in all three phases until calibration (step 8) replaces it.

- A pattern, lemma or phrase gets `med` when its ratio interval lies
  above 1 in both the TF-004 abstracts and the TF-005 bodies (all
  sections), with at least 20 findings in each corpus (pre and post
  together). Otherwise it keeps its construction's confidence.
- A level is never raised more than one step above the construction's
  confidence.
- The rule only raises. A pattern or phrase that fell keeps the
  default.

Abstract values come from the committed TF-004 report
(`eval/arxiv-rates-2026-11-18.md`). The committed TF-005 report gives
subtype rows for the `body` section type only, so body values over all
sections are computed from the private per-paper tables with the TF-005
bootstrap (2,000 draws over papers, seed 5005, the same index matrix).
That computation reproduces the committed `body` rows exactly, for
example `use` at 1.33 (0.90 to 2.05).

### Phase 1: `ALTERNATIVE_FRAMING`

**Split.** `af_rather_instead` became `af_rather_than` and
`af_instead_of`. Spans and subtypes are unchanged. By the rule,
`af_rather_than` runs at `med` and `af_instead_of` keeps the
construction's `low`.

| pattern | abstracts n | abstract ratio (95% CI) | bodies n | body ratio, all sections (95% CI) | confidence |
|---|---|---|---|---|---|
| `af_rather_than` | 164 | 3.84 (2.29 to 8.06) | 691 | 4.44 (3.27 to 6.10) | `med` |
| `af_instead_of` | 88 | 1.07 (0.68 to 1.90) | 373 | 1.02 (0.77 to 1.36) | `low` |

The `body` section type alone gives 4.60 (3.22 to 6.70) and 0.98
(0.72 to 1.34), with the same verdicts.

The first pattern of a construction has no confidence slot in the
registry, so `af_rather_than` returns `med` per finding.

**Rename map.** `RENAMED_PATTERNS` in `ticfinder.py` maps each new
pattern name to the old one. `legacy_fingerprints()` returns every
old-style id a finding may carry: the pre-TF-001 sentence cut, the old
pattern name, and both. A normal run counts these as old-style ids.
`--migrate-waivers` rekeys them. When an entry's `pattern` field held
the old name, it now holds the new one.

**Fingerprints.** The id of every finding from the two new patterns
changed. Affected waivers:

| directory | `rather than` | `instead of` | total |
|---|---|---|---|
| this repo, `waivers/` | 11 | 4 | 15 |
| `$PACINO/waivers` | 12 | 7 | 19 |

The task file counted 20 and 9. It missed the 5 in
`BLOG_bpu_13_contradiction_detection.waivers.json`, whose entries
have an empty `pattern` field. One of those 5 also carried a
pre-TF-001 id and became held after migration (bpu_13: 11 waived and
3 stale before, 12 and 2 after). `save_waivers()` sorts entries by
line, so the bpu_13 file was reordered; its contents changed only in
the 5 ids.

**Harvest.** Totals 141 accepted, 54 rewritten, 302 deleted, as
before. `ALTERNATIVE_FRAMING` rows:

| run | pattern | subtype | rewr | del | acc | open | prec* |
|---|---|---|---|---|---|---|---|
| before | `af_rather_instead` | rather than | 14 | 77 | 12 | 0 | 0.54 |
| before | `af_rather_instead` | instead of | 1 | 3 | 7 | 0 | 0.12 |
| after, no migration | `af_rather_than` | rather than | 14 | 77 | 0 | 12 | 1.00 |
| after, no migration | `af_instead_of` | instead of | 1 | 3 | 0 | 7 | 1.00 |
| after, migrated copy | `af_rather_than` | rather than | 14 | 77 | 12 | 0 | 0.54 |
| after, migrated copy | `af_instead_of` | instead of | 1 | 3 | 7 | 0 | 0.12 |

The migrated run equals the baseline row for row once the pattern is
renamed. The only other change in `labels.jsonl` is the confidence of
the 103 `rather than` rows. The committed `labels.jsonl` comes from
the migrated copy, so it matches `$PACINO` once its waivers are
migrated.

**arXiv recheck.** `arxiv_recheck.py ALTERNATIVE_FRAMING` against the
committed code: every reproduced finding is kept (108 and 395 in
abstracts, 853 and 908 in bodies), and none is new.

**Verdict.** The hypothesis holds. The two patterns differ in blog
precision and in their arXiv change. The split moves no finding, and
the migration keeps every waiver.

### Phase 2: `PARTICIPIAL_TAIL`

**Lemma table.** Every lemma with at least 20 findings in either
corpus. Bodies are all sections. An abstract cell without a ratio has
fewer than 20 findings, so the TF-004 report does not list it; its
count comes from the private findings.

Rose in both (22):

| lemma | abstracts n | abstract ratio (95% CI), verdict | bodies n | body ratio (95% CI), verdict |
|---|---|---|---|---|
| `achieve` | 188 | 4.45 (2.80 to 8.96) rose | 129 | 9.84 (5.89 to 19.25) rose |
| `cause` | 28 | 4.66 (1.56 to inf) rose | 78 | 2.95 (1.48 to 6.70) rose |
| `create` | 25 | inf (inf to inf) rose | 42 | 8.36 (3.64 to 43.04) rose |
| `deliver` | 36 | 6.09 (2.13 to inf) rose | 24 | 6.97 (2.32 to 36.76) rose |
| `demonstrate` | 118 | 8.10 (3.95 to 37.68) rose | 85 | 9.38 (4.85 to 25.49) rose |
| `eliminate` | 48 | 8.24 (2.97 to inf) rose | 45 | 6.45 (3.03 to 18.93) rose |
| `enable` | 251 | 6.56 (4.15 to 13.89) rose | 363 | 7.04 (4.92 to 10.77) rose |
| `ensure` | 43 | 4.78 (1.90 to inf) rose | 150 | 24.74 (12.51 to 77.37) rose |
| `highlight` | 45 | inf (inf to inf) rose | 50 | 68.30 (19.83 to inf) rose |
| `improve` | 43 | 2.21 (1.05 to 7.09) rose | 49 | 2.40 (1.32 to 4.90) rose |
| `lead` | 102 | 2.96 (1.72 to 6.81) rose | 200 | 2.37 (1.56 to 3.76) rose |
| `leave` | 48 | inf (inf to inf) rose | 74 | 5.48 (3.16 to 10.98) rose |
| `leverage` | 32 | 5.37 (1.82 to inf) rose | 31 | 7.25 (2.59 to inf) rose |
| `limit` | 62 | 4.08 (2.06 to 19.75) rose | 48 | 4.69 (2.30 to 11.54) rose |
| `make` | 208 | 2.40 (1.65 to 3.85) rose | 320 | 7.18 (5.18 to 10.43) rose |
| `offer` | 61 | 6.93 (3.01 to inf) rose | 62 | 6.46 (3.12 to 18.04) rose |
| `provide` | 73 | 1.82 (1.08 to 3.79) rose | 149 | 3.33 (2.20 to 5.40) rose |
| `reduce` | 113 | 3.01 (1.80 to 6.55) rose | 137 | 3.15 (2.09 to 4.85) rose |
| `require` | 43 | 4.78 (1.97 to inf) rose | 81 | 3.98 (2.39 to 7.54) rose |
| `show` | 54 | 2.87 (1.40 to 9.22) rose | 58 | 2.65 (1.49 to 5.19) rose |
| `support` | 21 | 3.40 (1.08 to inf) rose | 34 | 5.38 (2.26 to 19.67) rose |
| `yield` | 24 | 8.24 (2.16 to inf) rose | 76 | 7.43 (3.85 to 19.81) rose |

Flat in both (1):

| lemma | abstracts n | abstract ratio (95% CI), verdict | bodies n | body ratio (95% CI), verdict |
|---|---|---|---|---|
| `use` | 73 | 1.09 (0.67 to 2.00) flat | 245 | 1.30 (0.93 to 1.84) flat |

Mixed or too few (39):

| lemma | abstracts n | abstract ratio (95% CI), verdict | bodies n | body ratio (95% CI), verdict |
|---|---|---|---|---|
| `account` | 4 | too few | 23 | 9.29 (3.40 to inf) rose |
| `add` | 3 | too few | 30 | 2.41 (0.93 to 13.87) flat |
| `address` | 15 | too few | 24 | 15.33 (4.82 to inf) rose |
| `allow` | 72 | 1.48 (0.87 to 3.12) flat | 259 | 4.72 (3.48 to 6.76) rose |
| `assume` | 0 | too few | 27 | 0.82 (0.32 to 2.03) flat |
| `avoid` | 15 | too few | 41 | 3.37 (1.58 to 9.62) rose |
| `combine` | 20 | 3.22 (1.06 to inf) rose | 14 | 5.11 (1.48 to inf) too few |
| `compare` | 6 | too few | 21 | 2.79 (1.11 to 11.07) rose |
| `confirm` | 11 | too few | 39 | inf (inf to inf) rose |
| `consider` | 7 | too few | 31 | 1.31 (0.56 to 2.75) flat |
| `correspond` | 9 | too few | 39 | 3.55 (1.78 to 10.52) rose |
| `cover` | 14 | too few | 22 | 13.94 (4.71 to inf) rose |
| `enhance` | 7 | too few | 26 | inf (inf to inf) rose |
| `focus` | 21 | 3.40 (1.11 to inf) rose | 24 | 2.32 (0.99 to 6.62) flat |
| `form` | 5 | too few | 25 | 7.32 (2.78 to 37.88) rose |
| `generate` | 14 | too few | 29 | 2.28 (0.96 to 6.16) flat |
| `give` | 5 | too few | 39 | 3.14 (1.49 to 9.21) rose |
| `increase` | 16 | too few | 45 | 1.59 (0.84 to 3.09) flat |
| `incur` | 15 | too few | 20 | 4.18 (1.60 to 20.63) rose |
| `indicate` | 9 | too few | 106 | 5.32 (3.35 to 10.43) rose |
| `introduce` | 19 | too few | 29 | 5.34 (2.13 to 23.75) rose |
| `maintain` | 3 | too few | 20 | 26.48 (6.40 to inf) rose |
| `match` | 7 | too few | 21 | 13.24 (4.05 to inf) rose |
| `mean` | 4 | too few | 54 | 1.12 (0.54 to 2.43) flat |
| `minimize` | 13 | too few | 23 | 3.95 (1.59 to 18.65) rose |
| `motivate` | 14 | too few | 26 | 10.69 (3.75 to inf) rose |
| `optimize` | 10 | too few | 21 | 8.36 (2.46 to inf) rose |
| `outperform` | 31 | 10.75 (2.88 to inf) rose | 13 | 7.67 (2.05 to inf) too few |
| `prevent` | 4 | too few | 36 | 4.18 (2.08 to 11.17) rose |
| `produce` | 14 | too few | 47 | 9.52 (3.94 to 47.51) rose |
| `range` | 6 | too few | 24 | 2.32 (0.98 to 5.99) flat |
| `reach` | 14 | too few | 28 | 6.41 (2.51 to 41.83) rose |
| `reflect` | 1 | too few | 49 | 32.75 (11.61 to inf) rose |
| `represent` | 3 | too few | 30 | 3.25 (1.42 to 9.52) rose |
| `result` | 82 | 0.92 (0.57 to 1.63) flat | 219 | 2.97 (2.05 to 4.60) rose |
| `start` | 0 | too few | 27 | 1.50 (0.66 to 3.34) flat |
| `suggest` | 6 | too few | 39 | 12.20 (4.64 to 68.05) rose |
| `target` | 16 | too few | 26 | 3.14 (1.24 to 10.34) rose |
| `validate` | 8 | too few | 22 | 8.83 (2.95 to inf) rose |

**Lemma list: a null result.** `use` is the only lemma flat in both
corpora. Of the 26 lemmas with at least 20 findings in both corpora,
22 rose in both. `allow` and `result` were flat in abstracts and rose
in bodies, and `focus` rose in abstracts and was flat in bodies. A list
of risers would hold
nearly every frequent verb, so it does not separate risers from flat
verbs. The construction is already `high`, so the interim rule has no
level to raise a lemma to either. No list was added.

**Reading `, using ...` tails.** `arxiv_recheck.py` gained
`--subtype`, which keeps stored findings whose subtype matches (the
harvest rule). With `--sources body --subtype use --show 20 --seed
tf007` it samples 20 of the reproduced body findings per window. 239
of the 245 stored `use` findings reproduce on the isolated sentence.

| window | instrumental | restating | other |
|---|---|---|---|
| pre | 19 | 0 | 1 |
| post | 17 | 0 | 3 |

An instrumental tail names the method, data, tool or setting (`, using
a 4-bit counter`, `, using the ImageNet dataset`). None of the 40
restates the main clause. The four others are parse errors: two list
items after `e.g.` or inside a parenthesis, one gerund subject, and
one member of a list of techniques.

**Change.** `participial_tail()` returns per-finding confidence from
`PT_LEMMA_CONFIDENCE`, which holds `use: med`, one level below the
construction. The interim rule only raises, so this level comes from
the reading. It is the only lemma whose level was set that way. Spans,
subtypes and the pattern name are unchanged, so no fingerprint
changed. The lemma cannot tell a restating `, using ...` tail from an
instrumental one, so both report at `med`; rows record that.

**Harvest.** The blogs hold no `use` tail. Summary and `labels.jsonl`
are byte-identical before and after.

**Verdict.** The lemma list is a null result. The narrower claim holds:
`, using ...` tails are almost all instrumental, and `use` now runs at
`med`.

### Phase 3: per-phrase confidence

**Phrase table.** Every `LLM_DICTION` and `CONSULTANT_REGISTER`
matched text, lowercased, with at least 20 findings in either corpus.
Both constructions match by lemma, so one entry gives several rows
(`leverage`, `leverages`, `leveraging`, `leveraged`). Abstract
values come from the TF-004 report, which lists rows with at least 20
findings; smaller counts come from the private findings. Body values
cover all sections, with the TF-005 bootstrap (2,000 draws over papers,
seed 5005). Summed over phrases, the body counts equal the per-paper
construction counts (4,091 and 2,274).

| construction | matched text | abstracts n | abstract ratio (95% CI) | verdict | bodies n | body ratio, all sections (95% CI) | verdict | interim |
| `CONSULTANT_REGISTER` | `leverages` | 185 | 3.54 (2.25 to 6.84) | rose | 178 | 2.81 (1.76 to 4.56) | rose | `med` |
| `CONSULTANT_REGISTER` | `leveraging` | 219 | 1.88 (1.32 to 2.88) | rose | 258 | 2.00 (1.36 to 3.03) | rose | `med` |
| `CONSULTANT_REGISTER` | `optimizing` | 139 | 1.81 (1.19 to 2.98) | rose | 237 | 1.53 (1.05 to 2.30) | rose | `med` |
| `CONSULTANT_REGISTER` | `at scale` | 12 | - | too few | 28 | 6.41 (2.45 to 42.94) | rose | `low` |
| `CONSULTANT_REGISTER` | `holistic` | 33 | 0.96 (0.45 to 2.30) | flat | 44 | 1.53 (0.55 to 5.41) | flat | `low` |
| `CONSULTANT_REGISTER` | `leverage` | 86 | 0.83 (0.53 to 1.34) | flat | 311 | 0.97 (0.69 to 1.38) | flat | `low` |
| `CONSULTANT_REGISTER` | `leveraged` | 18 | - | too few | 58 | 0.63 (0.30 to 1.31) | flat | `low` |
| `CONSULTANT_REGISTER` | `optimize` | 201 | 1.24 (0.89 to 1.82) | flat | 345 | 0.96 (0.64 to 1.48) | flat | `low` |
| `CONSULTANT_REGISTER` | `optimized` | 388 | 1.19 (0.92 to 1.59) | flat | 634 | 1.37 (1.03 to 1.83) | rose | `low` |
| `CONSULTANT_REGISTER` | `optimizes` | 96 | 1.36 (0.85 to 2.51) | flat | 89 | 1.56 (0.94 to 2.64) | flat | `low` |
| `LLM_DICTION` | `comprehensive` | 206 | 1.64 (1.16 to 2.50) | rose | 278 | 3.51 (1.83 to 6.38) | rose | `med` |
| `LLM_DICTION` | `essential` | 176 | 1.89 (1.33 to 3.00) | rose | 250 | 2.16 (1.45 to 3.41) | rose | `med` |
| `LLM_DICTION` | `landscape` | 28 | 4.66 (1.62 to inf) | rose | 39 | 6.37 (2.20 to 45.74) | rose | `med` |
| `LLM_DICTION` | `crucial` | 133 | 1.18 (0.82 to 1.86) | flat | 159 | 2.71 (1.86 to 3.93) | rose | `low` |
| `LLM_DICTION` | `dynamic` | 520 | 1.01 (0.79 to 1.30) | flat | 1106 | 1.11 (0.77 to 1.59) | flat | `low` |
| `LLM_DICTION` | `dynamics` | 52 | 1.50 (0.58 to 8.03) | flat | 86 | 2.35 (1.05 to 5.86) | rose | `low` |
| `LLM_DICTION` | `harness` | 24 | 0.87 (0.34 to 5.05) | flat | 42 | 8.36 (1.39 to 47.29) | rose | `low` |
| `LLM_DICTION` | `innovative` | 33 | 2.01 (0.88 to 8.97) | flat | 33 | 3.21 (1.33 to 9.57) | rose | `low` |
| `LLM_DICTION` | `orchestrate` | 8 | - | too few | 22 | 0.96 (0.33 to 2.51) | flat | `low` |
| `LLM_DICTION` | `paradigm` | 191 | 0.82 (0.57 to 1.29) | flat | 196 | 1.51 (0.78 to 2.90) | flat | `low` |
| `LLM_DICTION` | `paradigms` | 42 | 1.15 (0.57 to 2.89) | flat | 48 | 1.79 (0.75 to 3.93) | flat | `low` |
| `LLM_DICTION` | `robust` | 121 | 1.45 (0.96 to 2.42) | flat | 169 | 2.18 (1.28 to 3.93) | rose | `low` |
| `LLM_DICTION` | `seamless` | 24 | 2.51 (0.95 to inf) | flat | 51 | 6.50 (2.55 to 22.43) | rose | `low` |
| `LLM_DICTION` | `significant` | 622 | 1.22 (1.01 to 1.49) | rose | 1320 | 0.80 (0.64 to 1.01) | flat | `low` |
| `LLM_DICTION` | `versatile` | 32 | 1.55 (0.69 to 5.62) | flat | 40 | 1.26 (0.41 to 4.63) | flat | `low` |
| `LLM_DICTION` | `vital` | 25 | 0.76 (0.35 to 2.16) | flat | 18 | 0.89 (0.15 to 2.93) | too few | `low` |

**Agreement.** 22 rows have at least 20 findings in both corpora. The
verdicts agree for 14, and the body ratio lies inside the abstract
interval for 17. Of the 8 rows whose verdicts differ, 7 rose in bodies
and were flat in abstracts (`crucial`, `robust`, `seamless`,
`innovative`, `harness`, `dynamics`, `optimized`). Bodies hold
several times the words, so they detect smaller changes. The eighth,
`significant`, rose slightly in abstracts, 1.22 (1.01 to 1.49), and
was flat in bodies, 0.80 (0.64 to 1.01). No row fell in either corpus,
so no phrase is listed as a candidate for removal.

Of the words TF-004 named, `leverages`, `landscape`, `essential`
and `comprehensive` rose in both corpora. `increasingly` belongs to
`VAGUE_QUANTIFIER`, which this task did not cover. Of the flat words,
`dynamic`, `paradigm` and `optimize` stayed flat in bodies, and
`robust` (2.18) and `crucial` (2.71) rose there.

**Lemma entries.** `leverage` and `optimize` hold forms with
different verdicts. The task stopped there and the user chose a
per-form override. That keeps one lemma entry, which fires on exactly
the tokens it did before, and leaves the phrase list unchanged.

**Format.** An entry in `phrases` is a string or an object
`{"phrase": ..., "confidence": ..., "forms": {...}}`. `confidence`
sets the phrase's level. `forms` maps a matched text, lowercased, to
a level. A string keeps the construction's level. `load_phrase_file()`
rejects an unknown key, an empty phrase, a bad level and a `forms`
value that is not a mapping. `analyse()` still adds one Matcher key
per construction and finds the phrase again from the span's token
values. The matched text, the empty pattern name and the fingerprint
are unchanged; a `waivers` test checks the fingerprint. The shorthand
forms still load.

**Applied.** By the rule, six forms run at `med`, all through
`forms`, because the rule's unit is the matched text: `comprehensive`,
`essential` and `landscape` in `LLM_DICTION`, and `leverages`,
`leveraging` and `optimizing` in `CONSULTANT_REGISTER`. Rarer forms
of the same entries (`landscapes`, 5 findings; `essentials`, 2) keep
`low`. No phrase is raised by its entry `confidence`.

**Harvest.** The blogs hold 9 findings from these lists (`harness`,
`significant`, `dynamic`, `delve`, `values added`), and none is a
raised form. Summary and `labels.jsonl` are byte-identical.
Confidence counts on the harvest blogs, before and after:

| findings | high | med | low |
|---|---|---|---|
| final version | 29 | 26 | 89 |
| removed in editing | 53 | 133 | 170 |

On the arXiv findings the change is visible. The share of findings at
`med` rises from pre to post:

| source | construction | pre | post |
|---|---|---|---|
| TF-004 abstracts | `LLM_DICTION` | 0.13 | 0.18 |
| TF-004 abstracts | `CONSULTANT_REGISTER` | 0.25 | 0.40 |
| TF-005 bodies, all sections | `LLM_DICTION` | 0.09 | 0.19 |
| TF-005 bodies, all sections | `CONSULTANT_REGISTER` | 0.25 | 0.34 |

**Verdict.** The hypothesis holds. Body and abstract ratios agree for
most phrases with enough findings, and the lists hold both risers and
flat words. Per-phrase levels separate them where one level per list
could not.

## 15. TF-008 results (2026-11-19)

Step 14: the full arXiv body run, with JSON summaries for step 8 first.

### Phase 1: preliminaries

**Preconditions.** `tools/ticfinder.py`, `tools/ticfinder-phrases.json`
and `eval/` had no uncommitted changes. ticfinder is at 651302d (sha256
81ade1e30516; phrase file a21c541dbaf6). `$PACINO/waivers` was not
migrated: harvest there gave 122 accepted, 54 rewritten, 302 deleted and
22 open, and its `labels.jsonl` differed from the committed one in the
19 `ALTERNATIVE_FRAMING` rows that TF-007 rekeyed (12 `af_rather_than`
and 7 `af_instead_of`, `open` against `accepted`). This task may not
write to `$PACINO`, so, as in TF-007, the waivers were copied outside the
repo and the copy was migrated (`--migrate-waivers` moved 19). Harvest
against the copy gives 141, 54, 302 and 3, and its `labels.jsonl` and
`--by-subtype` summary are byte-identical to the committed ones. The
check now reads "matches once migrated".

**Snapshot.** `private/arxiv/bodies/` was copied to
`private/arxiv/bodies-tf005/` before anything wrote to it. All six
files match by size and sha256. The full run reads and writes
`private/arxiv/bodies/` only.

**Pinned rebuild.** `analyse --report-only --table-sha SHA` in both
arXiv scripts reads a table written by an earlier ticfinder. The report
names the commit whose `tools/ticfinder.py` has that sha256 prefix,
found in git history (c1c7d5943a28 is 69e1743). `arxiv_bodies.py` also
takes `--table-dir DIR`, which reads the sample, records and tables from
a snapshot. Both rebuilds equal the committed reports byte for byte
apart from the `Generated` date line:

```bash
python3 eval/arxiv_rates.py analyse --report-only --table-sha c1c7d5943a28 \
    --report OUT.md --json eval/arxiv-rates-2026-11-18.json
python3 eval/arxiv_bodies.py analyse --report-only --table-sha c1c7d5943a28 \
    --table-dir private/arxiv/bodies-tf005 --report OUT.md \
    --json eval/arxiv-bodies-2026-11-18.json
python3 eval/harvest.py --summary-only eval/labels.jsonl --by-subtype \
    --json eval/harvest-summary.json
```

`--table-sha` and `--table-dir` need `--report-only`, so a pinned run
cannot write a table. The text output of `arxiv_rates.py` and
`harvest.py` is unchanged with and without `--json`.

**JSON schema.** Schema version 1. Every file is one object:

| field | meaning |
|---|---|
| `schema` | 1 |
| `kind` | `arxiv-rates`, `arxiv-bodies` or `harvest-summary` |
| `tf_commit`, `tf_sha256` | ticfinder the table was written with (for harvest, the working tree; `labels_sha256` names the labels file) |
| `generated` | date written |
| `bootstrap` | arXiv only: `draws`, `seed`, interval method |
| `min_n` | arXiv only: findings below which the verdict is `too few` |
| `sanity`, `sample` | arXiv only: the setup and masking tables as numbers |
| `rows` | arXiv only: one object per table row the report prints |
| `totals`, `patterns`, `subtypes` | harvest only: label totals, and rows at pattern and at subtype level whatever `--by-subtype` says |

An arXiv rate row has `table` (the report heading it sits under),
`level` (`construction`, `pattern`, `subtype` or `phrase`), `key` (the
report key with `|` separators) and the key split into `construction`,
`pattern`, `subtype` or `phrase`. It also has `text_type`, `pre` and
`post`, each with `n`, `papers`, `rate`, `rate_lo`, `rate_hi` (bodies
add `mean`, `mean_lo`, `mean_hi`), then `ratio`, `ratio_lo`,
`ratio_hi`, `n` and `verdict`. A comparison row has `text_type` and
`text_type_b`, `n_a` and `n_b`, `ratio_a`, `ratio_b` and
`ratio_of_ratios` (each `value`, `lo`, `hi`) and `inside`. A TF-004
check row has `tf004`, `sample_ratio` and the two `inside` flags. A
harvest row has `construction`, `pattern`, optionally `subtype`, the
four label counts and `prec`. Counts are integers and rates are floats
at full precision, except in `arxiv_bodies.py` JSON written after
TF-008 phase 3. That rounds every float to 4 significant digits, with
more digits where 4 would change the value's 1- or 2-decimal form in
the report. An undefined value (`prec*` with no rewritten or
accepted label, a nan rate) is `null`, and an infinite one is the
string `"inf"`. Ratios are post rate over pre rate across two periods.
They are not likelihood ratios.

**Check.** Each JSON's rows, rendered in the report's cell format,
equal the report's table rows as a multiset: 122 rows for TF-004, 383
for TF-005, and 18 pattern and 49 subtype rows for harvest. The words
and sanity tables match as well.

**Cleanups.** The section 7 "Done:" line now lists step 11. The README
describes phrase-entry objects and `--migrate-waivers` for renamed
patterns.

### Phase 2: the full fetch

**Fetch.** `fetch --want all --sample-name full` walks every pre id,
then the post shuffle until it keeps as many papers as pre kept. It
writes `sample-full.json` and `papers-full.jsonl` and leaves the pilot's
`sample.json` and `papers.jsonl` as they were. The run took 7,200 s at
3.5 s spacing and fetched 1,352 archives. The papers the pilot walked
came from the cache. The cache now holds 1,821 archives, 4.4 GB.

| measure | pre | post |
|---|---|---|
| ids in the window | 955 | 2,627 |
| walked / kept | 955 / 778 | 866 / 778 |
| PDF only | 158 (16.5%; pilot 16.7%) | 62 (7.2%; pilot 5.8%) |
| no main file found | 0 | 24 (2.8%; pilot 3.6%) |
| too little text | 16 (1.7%; pilot 1.6%) | 2 (0.2%; pilot 0.9%) |
| placeholder text | 2 (0.2%; pilot 0.4%) | 0 |
| no source | 1 (0.1%; pilot 0) | 0 |

Skip rates by reason are close to the pilot's.

**Prefix check.** In each window the pilot's kept papers are the first
200 kept in the full sample, in the same order. The 246 pre and 223
post papers the pilot walked have the same status in both runs.

**Masking checks.** `selftest` passes. The median masked share inside
the kept body is 30.4% pre and 33.2% post (pilot 29.9% and 33.8%). 134
and 203 papers exceed 40%, which is 17% and 26% of the sample (pilot 20%
and 28%). One paper per window has a float with no `\end`, so the
masker blanks from its `\begin` to the end of the paper: from 47% of the
way through in the pre paper and 59% in the post one. Neither is in the
pilot subset. The task allowed a masker change only for residue, so
both stay as they are.

The spot-check of 40 random masked sentences per window found LaTeX
residue in 1 pre and 1 post, under the pilot limit of 2. The pre
sentence holds an unmasked table body run into the next sentence, with
a TeX opening quote; the post one holds a TeX opening quote. Two more
pre sentences show escaped underscores with a blank where the backslash
was (`smac _ann`). The underscores are the paper's own characters, so
they were not counted.

### Phase 3: analysis

**Run.** `analyse --sample-name full --seed 8008 --json` ran at
651302d (sha256 81ade1e30516) with no uncommitted changes. It wrote
`eval/arxiv-bodies-full-2026-11-19.md` and
`eval/arxiv-bodies-full-2026-11-19.json`. 1,556 papers took 6,561 s. The
JSON's 1,003 rows render to the report's table rows exactly. A pinned
rebuild then rewrote the JSON with the rounding above, which took it
from 858 KB to 685 KB. Its rows still render to the report's rows
exactly, no nonzero value became zero, and 186 of the 14,162 floats
needed a fifth digit or more. The committed pilot JSON keeps full
precision, so a pinned rebuild of it now differs in the digits. The new
per-paper tables replaced the pilot's in `private/arxiv/bodies/`; the
pilot's are in `private/arxiv/bodies-tf005/`. For the full layout the
default report name is `arxiv-bodies-full-<date>.md`, and the script
refuses to overwrite the pilot report unless the rebuild is pinned.

**Report additions.** Besides the pilot report's tables, the full
report has subtype rows for all sections (260 rows), per-phrase rows
keyed by matched text for all sections (96) and for the `body` section
type (76), and an `ALTERNATIVE_FRAMING` table with `af_rather_than`,
`af_instead_of` and `af_less_than` apart per text type (18). Every row
has at least 20 findings. The per-paper tables gained a `phrase` level.

**Check against TF-004.** The report lists 15 of 17 rows inside. One
of the two outside, `af_rather_instead`, is an artifact: TF-007 renamed
the pattern, so the check finds no sample findings under the old name.
Summing `af_rather_than` and `af_instead_of` gives a sample abstract
ratio of 1.74 (1.14 to 2.77) against TF-004's 2.15 (1.56 to 3.29), and
each lies inside the other's interval. The other row,
`DISGUISE_METAPHOR`, differs because TF-004 measured the detector
before TF-006 fixed it. The check table's code was out of scope here.
Mapping old names through `RENAMED_PATTERNS` would fix it.

**Code effect against sample effect.** The pilot subset, rebuilt from
the full tables with the pilot's bootstrap (seed 5005, pilot layout),
was compared with the committed pilot JSON row by row. These rows
differ:

| construction | rows | cause |
|---|---|---|
| `DISGUISE_METAPHOR` | 9 (5 changed, 4 now under 20 findings) | TF-006 phase 1 |
| `HOLLOW_BOOSTER` | 10 | TF-006 phase 2 |
| `ALTERNATIVE_FRAMING` patterns | 26 (`af_rather_instead` rows replaced by `af_rather_than` and `af_instead_of` rows, and the TF-004 check row) | TF-007 phase 1 |

No other row differs in any value. This is the expected set, so every
other difference between the pilot and the full run is a sample effect.
The TF-007 `use` change set a confidence level, which the tables do not
record.

**H1 and H2.** The table lists the constructions and patterns that have
at least 20 findings in both runs, counted over all sections. The pilot
column is the pilot subset at the
current code (seed 5005), which equals the committed pilot report except
in the rows above. Width ratio is the full interval's width over the
pilot's, both on the log scale. Fifteen single-pattern rows repeat
their construction's row and are left out; `TRICOLON / tricolon`
differs from its construction by 1 and 5 findings and has the same
ratio and interval.

| key | pilot n | pilot ratio (95% CI) | full n | full ratio (95% CI) | inside | width ratio |
|---|---|---|---|---|---|---|
| `ABSTRACT_ADVERB` | 1,569 | 1.57 (1.31 to 1.89) | 5,787 | 1.53 (1.39 to 1.68) | yes | 0.52 |
| `ALTERNATIVE_FRAMING` | 2,306 | 1.23 (1.08 to 1.40) | 9,206 | 1.13 (1.05 to 1.23) | yes | 0.61 |
| `ALTERNATIVE_FRAMING / af_instead_of` | 373 | 1.02 (0.77 to 1.36) | 1,618 | 0.85 (0.74 to 0.98) | yes | 0.50 |
| `ALTERNATIVE_FRAMING / af_less_than` | 1,242 | 0.66 (0.55 to 0.79) | 5,034 | 0.60 (0.54 to 0.66) | yes | 0.53 |
| `ALTERNATIVE_FRAMING / af_rather_than` | 691 | 4.44 (3.27 to 6.10) | 2,554 | 5.22 (4.37 to 6.23) | yes | 0.57 |
| `BORROWED_RIGOUR` | 580 | 1.13 (0.86 to 1.47) | 2,399 | 1.16 (0.99 to 1.35) | yes | 0.58 |
| `CLOSER` | 162 | 1.06 (0.70 to 1.60) | 653 | 1.15 (0.94 to 1.39) | yes | 0.47 |
| `CONSULTANT_REGISTER` | 2,274 | 1.45 (1.20 to 1.76) | 9,070 | 1.46 (1.31 to 1.65) | yes | 0.62 |
| `CORRECTIVE_CONTRAST` | 803 | 1.35 (1.05 to 1.74) | 2,984 | 1.45 (1.28 to 1.65) | yes | 0.51 |
| `CORRECTIVE_CONTRAST / cc_cleft` | 85 | 0.52 (0.27 to 0.93) | 243 | 0.49 (0.34 to 0.70) | yes | 0.58 |
| `CORRECTIVE_CONTRAST / cc_coordinated` | 586 | 1.25 (0.99 to 1.59) | 2,243 | 1.33 (1.18 to 1.49) | yes | 0.50 |
| `CORRECTIVE_CONTRAST / cc_negated_apposition` | 100 | 4.94 (2.53 to 10.76) | 378 | 5.00 (3.45 to 7.07) | yes | 0.50 |
| `CORRECTIVE_CONTRAST / cc_parallel_sibling` | 32 | 1.58 (0.73 to 3.30) | 120 | 2.24 (1.44 to 3.49) | yes | 0.59 |
| `EMPHATIC_REFLEXIVE` | 283 | 1.07 (0.75 to 1.58) | 1,132 | 1.19 (0.99 to 1.42) | yes | 0.48 |
| `EMPTY_FRAME` | 186 | 0.65 (0.42 to 0.99) | 644 | 0.62 (0.50 to 0.77) | yes | 0.51 |
| `EM_DASH` | 1,214 | 4.94 (2.77 to 9.81) | 4,522 | 6.32 (4.61 to 8.96) | yes | 0.53 |
| `FRAME_MARKER` | 145 | 0.73 (0.46 to 1.15) | 507 | 0.67 (0.53 to 0.84) | yes | 0.51 |
| `GAPPED_ANTITHESIS` | 44 | 1.53 (0.79 to 2.93) | 152 | 1.14 (0.80 to 1.55) | yes | 0.50 |
| `HEDGE_STACK` | 34 | 0.50 (0.17 to 1.26) | 85 | 0.48 (0.27 to 0.84) | yes | 0.56 |
| `HOLLOW_BOOSTER` | 205 | 3.62 (2.44 to 5.42) | 838 | 3.24 (2.69 to 3.96) | yes | 0.49 |
| `LLM_DICTION` | 4,091 | 1.39 (1.17 to 1.67) | 14,967 | 1.37 (1.25 to 1.50) | yes | 0.51 |
| `PARTICIPIAL_TAIL` | 6,064 | 4.03 (3.49 to 4.62) | 23,294 | 3.51 (3.25 to 3.82) | yes | 0.59 |
| `TRICOLON` | 8,534 | 1.47 (1.32 to 1.63) | 33,688 | 1.42 (1.34 to 1.50) | yes | 0.54 |
| `VAGUE_QUANTIFIER` | 570 | 1.24 (0.98 to 1.54) | 2,228 | 1.11 (0.98 to 1.25) | yes | 0.54 |

H1 holds: all 39 full ratios lie inside the pilot intervals. The
`body` section type alone gives the same, 39 of 39. H2 holds: the
median width ratio is 0.52 (range 0.47 to 0.62; `body` alone 0.52,
range 0.44 to 0.62). With 3.9 times the papers, sampling alone predicts
0.51. Seven verdicts changed, all from `flat`: `FRAME_MARKER`,
`HEDGE_STACK` and `af_instead_of` now fall, and `cc_coordinated` and
`cc_parallel_sibling` now rise (the other two are the single-pattern
rows of `FRAME_MARKER` and `HEDGE_STACK`).

**H3 and H4.** The TF-007 items, all sections. TF-004 values are the
abstract rows (for `rather than` and `instead of`, the subtypes of the
old `af_rather_instead`; for `use`, the TF-007 phase 2 table). Pilot
values are the pilot subset and equal the TF-007 tables. The rule
column applies the interim rule with the full body values; no level was
changed.

| item | TF-004 abstracts | pilot bodies | full bodies | level | rule |
|---|---|---|---|---|---|
| `rather than` | 3.84 (2.29 to 8.06) rose | 4.44 (3.27 to 6.10) rose | 5.22 (4.37 to 6.23) rose | `med` | `med` |
| `instead of` | 1.07 (0.68 to 1.90) flat | 1.02 (0.77 to 1.36) flat | 0.85 (0.74 to 0.98) fell | `low` | `low` |
| lemma `use` | 1.09 (0.67 to 2.00) flat | 1.30 (0.93 to 1.84) flat | 1.20 (1.02 to 1.42) rose | `med` | no raise (construction `high`) |
| `leverages` | 3.54 (2.25 to 6.84) rose | 2.81 (1.76 to 4.56) rose | 2.15 (1.70 to 2.76) rose | `med` | `med` |
| `leveraging` | 1.88 (1.32 to 2.88) rose | 2.00 (1.36 to 3.03) rose | 1.88 (1.43 to 2.50) rose | `med` | `med` |
| `optimizing` | 1.81 (1.19 to 2.98) rose | 1.53 (1.05 to 2.30) rose | 1.81 (1.47 to 2.26) rose | `med` | `med` |
| `at scale` | too few (12) | 6.41 (2.45 to 42.94) rose | 3.27 (1.79 to 7.49) rose | `low` | `low` |
| `holistic` | 0.96 (0.45 to 2.30) flat | 1.53 (0.55 to 5.41) flat | 1.64 (0.99 to 2.76) flat | `low` | `low` |
| `leverage` | 0.83 (0.53 to 1.34) flat | 0.97 (0.69 to 1.38) flat | 0.95 (0.77 to 1.17) flat | `low` | `low` |
| `leveraged` | too few (18) | 0.63 (0.30 to 1.31) flat | 0.62 (0.40 to 0.94) fell | `low` | `low` |
| `optimize` | 1.24 (0.89 to 1.82) flat | 0.96 (0.64 to 1.48) flat | 1.26 (1.05 to 1.53) rose | `low` | `low` |
| `optimized` | 1.19 (0.92 to 1.59) flat | 1.37 (1.03 to 1.83) rose | 1.28 (1.09 to 1.50) rose | `low` | `low` |
| `optimizes` | 1.36 (0.85 to 2.51) flat | 1.56 (0.94 to 2.64) flat | 1.87 (1.42 to 2.50) rose | `low` | `low` |
| `comprehensive` | 1.64 (1.16 to 2.50) rose | 3.51 (1.83 to 6.38) rose | 2.63 (2.01 to 3.45) rose | `med` | `med` |
| `essential` | 1.89 (1.33 to 3.00) rose | 2.16 (1.45 to 3.41) rose | 2.12 (1.70 to 2.69) rose | `med` | `med` |
| `landscape` | 4.66 (1.62 to inf) rose | 6.37 (2.20 to 45.74) rose | 5.58 (3.36 to 10.12) rose | `med` | `med` |
| `crucial` | 1.18 (0.82 to 1.86) flat | 2.71 (1.86 to 3.93) rose | 1.95 (1.53 to 2.52) rose | `low` | `low` |
| `dynamic` | 1.01 (0.79 to 1.30) flat | 1.11 (0.77 to 1.59) flat | 1.12 (0.93 to 1.34) flat | `low` | `low` |
| `dynamics` | 1.50 (0.58 to 8.03) flat | 2.35 (1.05 to 5.86) rose | 2.33 (1.43 to 4.01) rose | `low` | `low` |
| `harness` | 0.87 (0.34 to 5.05) flat | 8.36 (1.39 to 47.29) rose | 3.28 (1.28 to 10.89) rose | `low` | `low` |
| `innovative` | 2.01 (0.88 to 8.97) flat | 3.21 (1.33 to 9.57) rose | 2.72 (1.67 to 4.89) rose | `low` | `low` |
| `orchestrate` | too few (8) | 0.96 (0.33 to 2.51) flat | 1.02 (0.60 to 1.68) flat | `low` | `low` |
| `paradigm` | 0.82 (0.57 to 1.29) flat | 1.51 (0.78 to 2.90) flat | 1.24 (0.80 to 2.02) flat | `low` | `low` |
| `paradigms` | 1.15 (0.57 to 2.89) flat | 1.79 (0.75 to 3.93) flat | 1.37 (0.77 to 2.53) flat | `low` | `low` |
| `robust` | 1.45 (0.96 to 2.42) flat | 2.18 (1.28 to 3.93) rose | 2.08 (1.53 to 2.88) rose | `low` | `low` |
| `seamless` | 2.51 (0.95 to inf) flat | 6.50 (2.55 to 22.43) rose | 5.07 (3.15 to 8.99) rose | `low` | `low` |
| `significant` | 1.22 (1.01 to 1.49) rose | 0.80 (0.64 to 1.01) flat | 0.89 (0.79 to 0.99) fell | `low` | `low` |
| `versatile` | 1.55 (0.69 to 5.62) flat | 1.26 (0.41 to 4.63) flat | 1.90 (1.04 to 3.78) rose | `low` | `low` |
| `vital` | 0.76 (0.35 to 2.16) flat | too few (18) | 0.78 (0.44 to 1.25) flat | `low` | `low` |
| `increasingly` | 1.99 (1.49 to 2.73) rose | 3.59 (2.39 to 5.72) rose | 2.47 (1.99 to 3.11) rose | `low` | `med` |

Full body counts run from 82 (`orchestrate`) to 4,842 (`significant`).

H3 holds in part. `rather than` and the six raised forms still rise,
with intervals well above 1, so no raised item has to come down.
`instead of` and `use` did not stay flat. `instead of` now falls, 0.85
(0.74 to 0.98), and `use` now rises, 1.20 (1.02 to 1.42). Both
intervals end within 0.02 of 1. The rule only raises, so `instead of`
keeps `low`. `use` sits at `med` from the TF-007 reading, below its
construction, and the rule does not apply to it.

H4 holds. `crucial`, `robust`, `seamless`, `innovative`, `harness`,
`dynamics` and `optimized` all still rise in bodies, and each interval
narrowed. Each was flat in TF-004 abstracts, so the rule keeps them at
`low`.

**Candidates for step 8.** One level would change by the rule:
`increasingly` (`VAGUE_QUANTIFIER`, `low`) rose in TF-004 abstracts and
in both body runs, so the rule gives `med`. It already qualified with
the pilot values; TF-007 did not cover `VAGUE_QUANTIFIER`. Three more
are worth a look, though the rule changes none of them:

- `significant`: up in abstracts, down in bodies.
- `use`: up in bodies, after TF-007 set it below its construction.
- `optimize` and `optimizes`: up in bodies, while `leverage` is flat.

**Sanity reading.** 20 random full-run findings per window in the
`body` section type for the three constructions with the largest change
in body ratio between pilot and full run, `GAPPED_ANTITHESIS` (1.67 to
1.14), `HEDGE_STACK` (0.25 to 0.34) and `CLOSER` (0.92 to 1.19), and for
`NEG_ESCALATION`, the one construction newly measurable (12 body
findings in the pilot, 28 in the full run). Counts only.

| construction | pre: real / read | post: real / read |
|---|---|---|
| `GAPPED_ANTITHESIS` | 9 / 20 | 4 / 20 |
| `HEDGE_STACK` | 20 / 20 | 13 / 13 |
| `CLOSER` | 18 / 20 | 20 / 20 |
| `NEG_ESCALATION` | 0 / 18 | 0 / 10 |

- `GAPPED_ANTITHESIS` misses are mostly the `[before/after]` subtype
  firing on procedure sequences (`is first X and then Y`), whose
  predicates are not opposed. Real instances are opposed pairs
  (`set ... and cleared`, `increased or decreased`,
  `wins ... but loses`). Post has more procedure sequences, so the ratio of real
  instances is below the reported 1.14; these counts put it near 0.5.
- `HEDGE_STACK` findings are all `is not necessarily` or
  `may or may not`, as the patterns intend.
- `CLOSER` misses are `in short` inside another phrase
  (`short read alignment`, `short intervals`).
- `NEG_ESCALATION` has no real instance. Every finding is two
  coordinated negated clauses, each with its own predicate; none has a
  gapped second conjunct that raises the modality. Its 0.73 ratio
  measures parse noise. A test row should come before any fix.

**Verdict.** The full run confirms the pilot. Every ratio lies inside
its pilot interval and the intervals narrowed by about half, as
sampling predicts. The TF-007 levels stand. Step 8 can use the full
body ratios as its prior, with `increasingly` as the one new candidate
for `med` and `GAPPED_ANTITHESIS` and `NEG_ESCALATION` as precision
problems that show up in papers.


## 16. TF-009 results (2026-11-22)

TF-009 built the public pre-2022 design and spec baseline (step 7) in
`eval/spec_baseline.py`. Reports: `eval/spec-baseline-2026-11-22.md`
and its JSON (155 rows). Document text, titles, file names and
document numbers stay in `private/specs/`. Ratios in this section
compare two corpora; they are not likelihood ratios.

### Phase 1: preconditions, the TF-004 check fix and the fetch

**TF-004 check fix.** The check table in `arxiv_bodies.py` now maps old
pattern names through `RENAMED_PATTERNS`, so a renamed row sums its
successors. A selftest row covers it. The pinned rebuild of the full
report gives `af_rather_instead` 1.74 (1.14 to 2.77), inside TF-004's
interval both ways, and the summary now reads 16 of 17. The pilot
rebuild is byte-identical apart from the `Generated` line.

**Harvest.** 141 accepted, 54 rewritten, 302 deleted and 3 open, with
`labels.jsonl` byte-identical to the committed file. TF-009's task file
listed the first three counts in the wrong order.

**Survey.** Every source was taken as of its last commit, or index
entry, before 2022-01-01, and kept when dated 2018 to 2021.

| source | origin | dated by | documents at cutoff | in window | raw words in window | sampled | sampled raw words |
|---|---|---|---|---|---|---|---|
| PEPs | git | `Created` header | 576 | 123 | 360,029 | 123 | 360,029 |
| IETF RFCs | RFC Editor rsync | publication date | 837 | 837 | 6,420,145 | 177 | 1,511,288 |
| Rust RFCs | git | first-parent commit adding the file | 512 | 153 | 352,699 | 153 | 352,699 |
| RISC-V manuals | git | last commit changing the file | 47 | 44 | 141,171 | 44 | 141,171 |
| OpenTitan hw docs | git (sparse) | commit adding the file | 105 | 105 | 232,486 | 105 | 232,486 |

The RFC Editor tarball URLs return 404, so the RFCs came from the
official rsync module. IETF is capped at 1.5M raw words by a seeded
shuffle (`20261121-ietf`). RISC-V chapters are dated by their last
change, on the user's decision: most chapters were added before 2018
and edited later. Licenses allow counting; the corpora are not
committed.

### Phase 2: exclusions and masking

Each source has its own exclusion masker, which blanks in place. The
`selftest` subcommand holds 58 rows, a positive and a negative per
rule, and checks that lengths and offsets are unchanged. ticfinder's
own masking runs after it, as `.md` for Rust and OpenTitan and `.txt`
for the rest.

- RFCs: front matter, the status, copyright and contents sections,
  references, acknowledgements, contributors, authors' addresses and
  the index, page furniture, ASCII figures and tables, `<CODE BEGINS>`
  blocks, captions, headings, the BCP 14 key-words paragraph and
  bar-quoted blocks. A page break inside a paragraph is blanked with its
  newlines, so the sentence reads on.
- PEPs: the header block, references, footnotes, copyright and
  acknowledgements, headings, literal blocks, directives, comments,
  targets and tables. Role and literal markup is blanked and its text
  kept. Admonition bodies are kept.
- Rust: the metadata header and link definitions.
- RISC-V: `mask_tex` from `arxiv_bodies.py`, `verbbox` code and TeX
  quotes. A file that is over 80% table, figure or verbatim environments
  is blanked whole (7 files).
- OpenTitan: front matter, Hugo shortcodes (register and instruction
  references keep their name), `wavejson` blocks and generated regions.
- Markdown: headings, tables without outer pipes and link markup.

| source | documents | raw words | kept words | median masked | over 40% | under 100 kept words | residue in 40 |
|---|---|---|---|---|---|---|---|
| PEPs | 123 | 360,029 | 297,722 | 28.4% | 28 | 1 | 1 |
| IETF RFCs | 177 | 1,511,288 | 1,081,754 | 33.4% | 59 | 0 | 1 |
| Rust RFCs | 153 | 352,699 | 264,662 | 31.8% | 37 | 0 | 1 |
| RISC-V | 44 | 141,171 | 100,612 | 31.7% | 14 | 11 | 1 |
| OpenTitan | 105 | 232,486 | 177,472 | 31.5% | 32 | 16 | 0 |

Kept words here are runs of ASCII letters. The rate tables use
ticfinder's count (alphabetic spaCy tokens), which is 3 to 8% lower.
The RISC-V and OpenTitan documents under 100 words are table files and
generated register pages, which have little prose to keep.

The first spot-check failed for OpenTitan (about 18 of 40) and Rust
(11 of 40), from markdown headings and link brackets. PEPs had 2.
IETF reached 2 of 40 on the second draw, from quoted blocks. Each fix
came with a test row first. The final draws hold at most 1 of 40 per
source. **H1 holds.**

Inline-code text, list bullets and emphasis are kept, as ticfinder
keeps them; they are not counted as residue. The 15 most word-like
RFC blocks blanked as figures were all YANG trees, XML schema or
tables, so no prose was found lost there. The user kept the
exclusions beyond the task's list: acknowledgements and contributors,
the key-words paragraph, and markdown headings. Step 8 should blank
headings on the `pacino` side too, so both sides are masked alike.

### Phase 3: analysis

**Run.** `analyse` ran at 651302d (sha256 81ade1e30516) at nice 19 on
one process: 602 documents in 1,145 s, then the author's 36 files. The
JSON's 155 rows render to the report's rows exactly. A pinned rebuild
(`--report-only --table-sha 81ade1e30516`) gives the same report and
JSON. Bootstrap: 2,000 draws over documents, seed 9009, one index
matrix per source, for the arXiv papers and for the author's files.

**Words.** PEPs 285,161, IETF 1,017,707, Rust 253,255, RISC-V 97,174 and
OpenTitan 163,521, so 1,816,818 in the pool. The arXiv pre-window bodies
(TF-008 tables, read only) have 4,975,688. The author's specs have
80,788 by ticfinder's count, or 89,371 by the TF-003 measure, which
matches TF-003.

**Which pool.** IETF holds 56% of the pool's words, so the rate pooled
by words mostly measures the RFCs. Requirements 13 to 15 use the
equal-weight pool, the mean of the five source rates. The intervals
resample documents within each source, so they do not cover the choice
of sources.

**Rates.** The report lists 18 construction rows, 23 pattern rows, 51
subtype rows and 22 phrase rows with at least 20 findings in the pool.
The highest equal-weight rates per 1,000 words are `TRICOLON` 2.83,
`ALTERNATIVE_FRAMING` 1.11, `CORRECTIVE_CONTRAST` 0.79,
`PARTICIPIAL_TAIL` 0.71, `ABSTRACT_ADVERB` 0.63 and `LLM_DICTION` 0.62.
`EM_DASH` is 0 in IETF and OpenTitan, whose files are ASCII.

**H2, pool against arXiv.** 21 of 26 construction and pattern rows have
an interval excluding 1, 12 above and 9 below. **H2 holds**, so the
arXiv bodies are no stand-in for the spec register.

- Above 1: `NEG_ESCALATION` 5.63, `HEDGE_STACK` 3.69,
  `CORRECTIVE_CONTRAST` 2.78 (its `cc_negated_apposition`, `cc_cleft`,
  `cc_parallel_sibling` and `cc_coordinated` patterns),
  `EMPHATIC_REFLEXIVE` 2.66, `ABSTRACT_ADVERB` 1.18 and
  `ALTERNATIVE_FRAMING` 1.12 (`af_rather_than` 3.17, `af_instead_of`
  1.63).
- Below 1: `CONSULTANT_REGISTER` 0.18, `VAGUE_QUANTIFIER` 0.25,
  `LLM_DICTION` 0.42, `CLOSER` 0.45, `PARTICIPIAL_TAIL` 0.56,
  `BORROWED_RIGOUR` 0.67, `af_less_than` 0.68 and `TRICOLON` 0.87 (with
  its `tricolon` pattern).
- Inside: `GAPPED_ANTITHESIS`, `EMPTY_FRAME`, `FRAME_MARKER`, `EM_DASH`
  and `HOLLOW_BOOSTER`.

**H3, the author's specs against the pool.** 9 construction and pattern
rows reach 20 findings in the author's specs, and all 9 reach 20 in the
pool. 5 of 9 intervals contain 1 (`TRICOLON` and its pattern,
`PARTICIPIAL_TAIL`, `LLM_DICTION`, `cc_coordinated`). **H3 fails**
(three quarters needed). `EM_DASH` is 12.9 times the pool, because the
author's files use Unicode dashes and two of the five sources have
none. `CORRECTIVE_CONTRAST` (0.66), `ABSTRACT_ADVERB` (0.65) and
`ALTERNATIVE_FRAMING` (0.43) are lower in the author's specs. All 36
files come from one writer, so their intervals are wide.

**H4, sources against the pool.** Six constructions reach 20 findings
in every source. Five have at least one source outside the pooled
rate: `ALTERNATIVE_FRAMING` and `CORRECTIVE_CONTRAST` four sources each,
`ABSTRACT_ADVERB` and `TRICOLON` three, `PARTICIPIAL_TAIL` one (IETF).
`LLM_DICTION` has none. **H4 holds.** PEPs and Rust RFCs, which argue
for a design, run high on the two contrast constructions; IETF and
OpenTitan, which specify behaviour, run low. RISC-V is high on
`TRICOLON` (4.20).

**Sanity reading.** 20 random findings per source (all of them when
fewer) for the three constructions with the highest pooled rate, and
for `NEG_ESCALATION`, the row with the largest pool over arXiv ratio.
Counts only.

| construction | PEPs | IETF | Rust | RISC-V | OpenTitan |
|---|---|---|---|---|---|
| `TRICOLON` | 16 / 20 | 15 / 20 | 13 / 20 | 15 / 20 | 14 / 20 |
| `ALTERNATIVE_FRAMING` | 17 / 20 | 12 / 20 | 16 / 20 | 15 / 20 | 4 / 20 |
| `CORRECTIVE_CONTRAST` | 8 / 20 | 4 / 20 | 2 / 20 | 6 / 20 | 5 / 20 |
| `NEG_ESCALATION` | 1 / 9 | 0 / 20 | 1 / 11 | 0 / 7 | 0 / 1 |

- `TRICOLON` misses are two-part coordinations around a third clause
  joined by `but`, spans across sentences, and parenthetical asides.
  One OpenTitan miss is a citation line the masker left in.
- `ALTERNATIVE_FRAMING` misses are nearly all the `af_less_than`
  pattern on comparisons of counts, sizes and privilege levels.
  OpenTitan's register text is mostly these. Findings of
  `af_rather_than` and `af_instead_of` are real in every source.
- `CORRECTIVE_CONTRAST` real instances reject one reading and assert
  another in its place. The misses are restrictive pairs common in
  normative text, where a negated second predicate limits the first,
  additive pairs with `not only`, and concessive clauses.
- `NEG_ESCALATION` has 2 real gapped escalations in 68 read. The rest
  are paired normative negatives, such as two `MUST NOT` clauses, each
  with its own predicate.

**Verdict.** H1, H2 and H4 hold; H3 fails. The spec register differs
from arXiv bodies on most rows, and the five sources differ from each
other, so step 8 must choose its pooling with care. The equal-weight
pool is the better default. Part of the register gap is detector
precision: `CORRECTIVE_CONTRAST`, `NEG_ESCALATION` and `af_less_than`
fire on normative spec phrasing, and their pool rates overstate real
use, so step 8 should fix those detectors (test rows first) before
using their LRs. No confidence level changed.

**Step 8 needs next** the `pacino` LLM spec side, masked with these
exclusions (headings included) and measured with this ticfinder
version and document-level bootstrap. Its LRs then compare the LLM specs against
this pool, with the author's specs as a check and the arXiv change as a
prior.

## 17. TF-010 results (2026-11-25)

Step 16: precision fixes for the four detectors that the TF-009 sanity
reading found firing on normative spec text. ticfinder moved from
651302d (sha256 81ade1e30516) to 494e4dd (sha256 f0fc55a44f37). Every
sentence read in this task stays in `private/`; test rows are synthetic.
Confidence levels did not change.

### Phase 1: baselines and test rows

**Preconditions.** `make regress` passed. Harvest on a migrated copy of
`$PACINO/waivers` gave 141 accepted, 54 rewritten, 302 deleted and 3
open, with `labels.jsonl` byte-identical. The pinned rebuild of the
TF-009 report differed only in its `Generated` line.

**Snapshots.** The TF-009 spec tables and findings are in
`private/specs-tf009/` and the TF-008 full tables in
`private/arxiv/bodies-tf008/`, each with a checksum file.
`spec_baseline.py analyse --report-only` gained `--table-dir`,
`--arxiv-table-dir` and `--arxiv-sha`. Both older reports rebuild from
the snapshots, identical apart from the date.

**Failure kinds.** 40 random TF-009 pool findings per pattern were read.

| pattern | pool | real | failure kinds (count) |
|---|---|---|---|
| `cc_coordinated` | 904 | 8 | negation in the second conjunct (23); concessive pair, first conjunct negated and the second with its own predicate (6); additive `not only ... but also` (2); negation in a clause after `but` (1) |
| `cc_cleft` | 227 | 3 | second copula starts a new statement (22); second copula in a relative or subordinate clause (10); concessive or causal link (5) |
| `af_less_than` | 890 | 0 | comparison with a number or count (18); with a value or limit (10); comparative of degree (9); `more` or `less` with a noun (3) |
| `neg_escalation` | 68 | 3 | descriptive paired negatives, each with its own verb (21); paired normative negatives, each with its own verb (15); gapped disjunction of modals (1) |

`af_less_than` is read in its docstring's narrow sense: one description
framed against another. TF-009 counted comparisons of two options as
real.

**Test rows.** `PATTERN_ROWS` in `tests.py` tests one pattern at a
time, so a sibling pattern cannot hide a failure. Phase 1 added 70
rows. 41 failed at 651302d and went into `PENDING`, which prints them
as `xfail` so `make regress` passed before the commit. A pending row
that passes fails the suite, so the fix had to empty the set. Nine new
negative rows already passed.

### Phase 2: detector changes

**Changes.**

- `cc_coordinated`: the negation must sit in the first conjunct, before
  `but`. A second conjunct with `still` or its own modal concedes and
  is dropped. The additive form moved to a new pattern, `cc_additive`:
  `only` or `just` after the negation, or `also`, `as well` or `too` in
  the second conjunct. `not merely X but Y` stays corrective.
  `RENAMED_PATTERNS` maps `cc_additive` to `cc_coordinated`.
- `cc_cleft`: both copulas head main clauses. A modal appears on both
  or neither. The second copula has a predicate, and an extraposed
  `it is ADJ to ...` or `it is uncertain whether ...` is out unless
  the first copula has a parallel `to` clause. Across a sentence break the
  second subject is `it`, and only `instead` or `rather` may come before
  it.
- `af_less_than`: `less` or `more` is followed by `about`, by `a`, `an`
  or `of a`, or by a preposition that `than` repeats. `than` is in the
  same sentence, and `more about X than it would` is out.
- `neg_escalation`: the second conjunct is gapped. It repeats the verb
  with at most a pronoun object, or it is a bare `have`, `be`, `do`,
  `go` or modal, or the first conjunct is a bare auxiliary that shares
  its verb (`cannot, and should not, run`). Disjunctions with `or`,
  `nor` or `either` are out.

Phase 2 added 18 rows while reading the recheck, each before its fix.
`PENDING` is empty.

**Harvest per step** (migrated copy; rewritten / deleted / accepted,
prec*).

| step | pattern | before | after | totals after (acc / rew / del / open) |
|---|---|---|---|---|
| 1 | `cc_coordinated` | 0/3/5, 0.00 | 0/0/1, 0.00 | 137 / 54 / 299 / 3 |
| 2 | `cc_cleft` | 0/4/1, 0.00 | 0/4/1, 0.00 | 137 / 54 / 299 / 3 |
| 3 | `af_less_than` | 2/7/5, 0.29 | 0/1/0, - | 132 / 52 / 293 / 3 |
| 4 | `neg_escalation` | 0/1/0, - | 0/0/0, - | 132 / 52 / 292 / 3 |

No other row changed. The one `cc_coordinated` label left is the real
`not in the planning document but in execution`. The two rewritten
`af_less_than` labels were spurious, a match across a sentence break
and a quoted mention, and the user agreed to drop them. No blog
finding for a changed pattern is `cc_additive`, so `--migrate-waivers`
would move no waiver. Stale waivers rose from 2 to 6 in `waivers/` and
from 1 to 10 in the migrated copy; the 9 new ones in the copy belong to
the 9 accepted findings the fixes removed.

**Recheck.** `eval/arxiv_recheck.py` gained `--pattern`, the `spec`
source (the TF-009 snapshot) and the `full` source (the TF-008
snapshot), and `--save`, which writes per-finding outcomes under
`private/` only. A stored sentence is the one a span starts in, so
`--cross` parses the span text when the span runs past it. That raised
`cc_cleft` reproduction from about 35% to 94%, and `af_less_than` in
the bodies from about 58% to 95%.

| pattern | corpus | reproduced | kept | moved | dropped | real, dropped | real, kept |
|---|---|---|---|---|---|---|---|
| `cc_coordinated` | spec | 742 | 183 | 54 | 505 | 0 / 20 | 12 / 20 |
| `cc_coordinated` | arXiv | 2,072 | 506 | 678 | 888 | 0 / 20 | 14 / 20 |
| `cc_cleft` | spec | 208 | 22 | - | 186 | 0 / 20 | 11 / 20 |
| `cc_cleft` | arXiv | 230 | 27 | - | 203 | 1 / 20 | 14 / 20 |
| `af_less_than` | spec | 806 | 4 | - | 802 | 0 / 20 | 3 / 4 |
| `af_less_than` | arXiv | 4,789 | 14 | - | 4,775 | 0 / 20 | 13 / 14 |
| `neg_escalation` | spec | 57 | 5 | - | 52 | 1 / 20 | 4 / 5 |
| `neg_escalation` | arXiv | 48 | 1 | - | 47 | 0 / 20 | 1 / 1 |

Moved means the new code reports the span under `cc_additive`; 19 of 20
moved findings read were additive. The additive form is a third of the
reproduced `cc_coordinated` findings in the arXiv bodies and 7% in the
specs. The real `cc_cleft` drop in the bodies is a `not X but Y`
sentence, which `cc_coordinated` covers. The real `neg_escalation`
drop came from the draw before the last fix and is now kept.

**H2.** The TF-009 reading recorded counts only. Its seeded sample was
regenerated from the snapshot and matched TF-009's counts per source;
re-reading it found 22 real `CORRECTIVE_CONTRAST` findings against
TF-009's 25, and the same 2 for `NEG_ESCALATION`. Of the 15 real
findings for the changed patterns that the old code reproduces, the new
code keeps 14 (93%). The lost one is a cleft whose second clause has a
lexical verb, which the old code matched only through a copula in a
relative clause. Counting the 4 borderline items as real gives 17 of
19 (89%). Every positive row passes. **H2 holds**, except for the blog
clause: the two rewritten `af_less_than` labels are gone, as agreed.

**Spans.** No pattern emits an empty, inverted or zero-width span. No
kept finding's span changed, so no kept fingerprint changed. Five
`cc_coordinated` findings counted as kept are narrow spans inside a
wider corrective span that both versions report.

### Phase 3: reruns at the new version

**Runs.** Both ran at 494e4dd (sha256 f0fc55a44f37) at nice 19 on one
process. `spec_baseline.py analyse` took 1,380 s for the 602 documents
(TF-009: 1,145 s), then read the author's 36 files. The arXiv full run
(`analyse --sample-name full --seed 8008 --json`) took 8,811 s for
1,556 papers (TF-008: 6,561 s); unrelated jobs at normal priority held
most cores for its second half. Reports: `eval/spec-baseline-2026-11-25.md`
(144 rows) and `eval/arxiv-bodies-full-2026-11-25.md` (964 rows), each
with its JSON, and `jsoncheck.py` gives MATCH for both. Rows fell from
155 and 1,003 because the narrowed patterns drop below 20 findings.
`ARXIV_PIN` in `spec_baseline.py` now names the new tables. Rebuilt
from the snapshots, the TF-009 and TF-008 reports are identical apart
from the date, and every snapshot checksum still holds.

**arXiv change, all sections** (post over pre, 95% interval, pre and post
findings).

| row | TF-008 at 651302d | TF-010 at 494e4dd |
|---|---|---|
| `CORRECTIVE_CONTRAST` | 1.45 (1.28 to 1.65), 1,408 / 1,576 | 1.81 (1.54 to 2.10), 749 / 1,042 |
| `cc_coordinated` | 1.33 (1.18 to 1.49), 1,110 / 1,133 | 1.46 (1.19 to 1.80), 256 / 287 |
| `cc_additive` | - | 1.28 (1.04 to 1.55), 363 / 357 |
| `cc_cleft` | 0.49 (0.34 to 0.70), 176 / 67 | 3.25 (1.27 to 10.4), 8 / 20 |
| `ALTERNATIVE_FRAMING` | 1.13 (1.05 to 1.23), 4,929 / 4,277 | 2.35 (2.11 to 2.64), 1,491 / 2,697 |
| `af_less_than` | 0.60 (0.54 to 0.66), 3,444 / 1,590 | too few, 6 / 10 |
| `NEG_ESCALATION` | 0.61 (0.30 to 1.13), 34 / 16 | too few, 1 / 0 |

The noise these fixes removed did not rise, so the rows that keep their
real instances rise more than before. `cc_cleft` turns from falling to
rising on few findings. The TF-004 check went from 16 to 14 of 17
inside: the TF-004 abstracts were counted with the old `af_less_than`,
so `ALTERNATIVE_FRAMING` and `af_less_than` differ for code reasons.

**H1, a fresh reading of the spec pool.** 20 random findings per source,
all when fewer. Counts only.

| group | PEPs | IETF | Rust | RISC-V | OpenTitan | total |
|---|---|---|---|---|---|---|
| `cc_coordinated` and `cc_cleft` | 13 / 20 | 7 / 20 | 8 / 20 | 5 / 10 | 7 / 12 | 40 / 82 (49%) |
| `af_less_than` | 2 / 2 | 1 / 2 | 1 / 2 | - | - | 4 / 6 (67%) |
| `NEG_ESCALATION` | 1 / 1 | 2 / 3 | 1 / 1 | - | - | 4 / 5 |

The pool now holds 243 `cc_coordinated` and `cc_cleft` findings (1,131
in TF-009), 6 `af_less_than` findings (890) and 5 `NEG_ESCALATION`
findings (68). Most `cc_coordinated` misses are concessive pairs whose
second conjunct has its own predicate, often with `does`:
`does not attempt to X, but does intend to Y`,
`is not fully general, but covers`. The phase 2 rule catches only the
forms with `still` or a modal. The `af_less_than` misses are a
quantity (`infer a lot more about X from A than from B`) and a degree
(`less of a disruption than`). **H1 fails
for `CORRECTIVE_CONTRAST`** (49% against 60%) and holds for
`af_less_than` (67%, on 6 findings) and `NEG_ESCALATION` (4 of 5, and
under 20 findings).

**H3, pool over arXiv pre-window bodies** (equal-weight pool).

| row | TF-009 | TF-010 |
|---|---|---|
| `CORRECTIVE_CONTRAST` | 2.78 (2.47 to 3.11) | 1.93 (1.65 to 2.25) |
| `cc_coordinated` | 2.43 (2.15 to 2.75) | 2.60 (2.08 to 3.24) |
| `cc_additive` | - | 0.52 (0.32 to 0.74) |
| `cc_cleft` | 3.90 (2.95 to 5.14) | 23 / 8 findings, no row |
| `cc_negated_apposition` | 4.94 (3.57 to 7.06) | unchanged |
| `cc_parallel_sibling` | 3.35 (1.89 to 5.40) | unchanged |
| `NEG_ESCALATION` | 5.63 (2.82 to 10.93) | 5 / 1 findings, no row |

**H3 holds.** The `CORRECTIVE_CONTRAST` ratio is lower, and
`NEG_ESCALATION` no longer reaches 20 findings on either side. The
corrective patterns that remain still run two to five times higher in
the specs than in papers, and the additive form runs at half the paper
rate.

**TF-009's hypotheses at the new version.**

- H2 (pool against arXiv): 21 of 26 rows excluded 1, now 19 of 24, 10
  above and 9 below. `NEG_ESCALATION`, `cc_cleft` and `af_less_than`
  left the table; `cc_additive` joined it below 1.
  `ALTERNATIVE_FRAMING` went from 1.12 to 2.16. Still holds.
- H3 (the author's specs against the pool): 5 of 9 rows contained 1,
  now 4 of 7. `CORRECTIVE_CONTRAST` and `cc_coordinated` fall under 20
  findings in the author's specs. Still fails.
- H4 (sources against the pool): 5 of 6 constructions, now 4 of 5.
  `CORRECTIVE_CONTRAST` no longer reaches 20 findings in every source.
  Still holds.

**Verdict.** H1 holds for `af_less_than` and `NEG_ESCALATION` and fails
for `CORRECTIVE_CONTRAST`. H2 holds at 93%, except that the two spurious
rewritten `af_less_than` labels are gone. H3 holds. Step 8 can read the
spec baseline and the arXiv full run at one ticfinder version. The
follow-up for `cc_coordinated` is the concessive pair with its own
predicate, rows first; it is the largest failure kind left. No
confidence level changed.

## 18. TF-011 results (2026-11-25)

Step 17: cues for the concessive pairs that TF-010 left in
`cc_coordinated`. No cue was merged. ticfinder stays at 494e4dd (sha256
f0fc55a44f37), and no confidence level, pattern name or fingerprint
changed. Every sentence read in this task stays in `private/`; test rows
are synthetic.

### Phase 1: baselines and test rows

**Preconditions.** `make regress` passed. Harvest on a migrated copy of
`$PACINO/waivers` gave 132 accepted, 52 rewritten, 292 deleted and 3
open, with `cc_coordinated` at 0 rewritten and 1 accepted. Harvest wrote
its labels to the scratchpad, so `eval/labels.jsonl` is unchanged. The
pinned rebuild of `eval/spec-baseline-2026-11-25.md` was identical.

**Snapshots.** The TF-010 spec tables and findings are in
`private/specs-tf010/` and the TF-010 full tables in
`private/arxiv/bodies-tf010/`, each with a checksum file. The spec report
rebuilds from them unchanged.

**Failure kinds.** The development set is the 42 findings the TF-010 H1
reading found not real, plus a new reading of 40 random pool findings
outside it (22 real). Its 60 not-real findings fall into these kinds:

| failure kind | count | cue |
|---|---|---|
| the second conjunct has its own negation (`not`, `never`, `no`) | 11 | C4 |
| a different verb in the second conjunct and no corrective marker | 11 | C2 |
| the second conjunct is a clause whose subject the subject test misses (`there`, a clause, inversion) | 9 | C5 |
| a negated predicate adjective or participle, then a lexical or passive verb | 8 | C3 |
| the negation sits in another clause or disjunct | 4 | none |
| the second conjunct opens with `if`, `since` or `when` | 3 | none |
| `cc_cleft`, out of scope | 3 | none |
| emphatic `do` in the second conjunct | 2 | C1 |
| the coordination sits inside the negated scope (`after X but before Y`) | 2 | none |
| temporal concession (`not yet`) | 2 | none |
| other single cases (`but will`, `also` outside the conjunct, `but see`, two more) | 5 | none |

C4 and C5 were named from this reading. The named cues cover 41 of the
60.

**Held-out set.** 60 `cc_coordinated` findings, 30 from the spec pool
and 30 from the arXiv bodies, outside the development set, drawn with a
fixed seed and labelled before any cue was written: 37 real (13 of 30
spec, 24 of 30 arXiv).

**Test rows.** 15 negative rows, three per cue, all fail at 494e4dd and
went into `PENDING`. 12 positive rows cover the corrective forms a cue
could hit: a repeated verb (with and without `does`), a different verb
without a marker, a passive second conjunct, constituent negation, and a
negated adjective or noun followed by a lexical verb. All 12 pass.

### Phase 2: the cues

Scores count only findings that 494e4dd reproduces on the isolated
sentence, about 85% of each set. C3 to C5 were measured on top of C2b,
so their rows give the increment.

| cue | dev, not real dropped | dev, real kept | held-out, not real dropped | held-out, real kept | result |
|---|---|---|---|---|---|
| C1 emphatic `do`, verb differs from the first | 2 / 50 | 48 / 48 | 0 / 17 | 33 / 33 | null |
| C2 different verb, no marker | 28 / 50 | 40 / 48 | 8 / 17 | 27 / 33 (82%) | fails |
| C2b as C2, a passive or participial second conjunct stays | 21 / 50 | 43 / 48 | 6 / 17 | 31 / 33 (94%) | passes; reverted (H3) |
| C3 adjective or participle, then a passive verb (on C2b) | +4 / 29 | 41 / 43 | +2 / 11 | 27 / 31 | fails |
| C4 negated second conjunct (on C2b) | +7 / 29 | 43 / 43 | 0 / 11 | 31 / 31 | null |
| C5 `there` or clausal subject (on C2b) | +2 / 29 | 43 / 43 | 0 / 11 | 31 / 31 | null |

C2b was designed after C2's held-out result was read, so its held-out
score is not blind. Its development losses were mostly passive second
conjuncts, which is the case it adds. Harvest was identical for every
cue: `cc_coordinated` stayed at 0 rewritten and 1 accepted, and the
totals at 132 / 52 / 292 / 3. C2b also failed four positive rows: an
active corrective with a new verb and no marker, such as
`should not rewrite the fields, but pass them along` and
`does not copy the image but maps it`, and a negated adjective or noun
followed by a lexical verb.

**Recheck of C2b.** `eval/arxiv_recheck.py` gained the `spec10` and
`full10` sources, which read the TF-010 snapshots. C2b against 494e4dd,
`--pattern cc_coordinated --cross`:

| corpus | reproduced | kept | moved | dropped | real, dropped | real, kept |
|---|---|---|---|---|---|---|
| spec | 181 | 131 | 0 | 50 | 5 / 20 | 12 / 20 |
| arXiv | 503 | 407 | 0 | 96 | 8 / 20 | 15 / 20 |

The real findings C2b dropped are mostly active correctives with a new
verb and no marker, such as `do not enter X but go directly to Y` and
`does not result in X but leads to Y`. The rest have a marker in the
first conjunct, as in `does not simply X, but Y`, or are misparses. The kept spec findings read real as
often as TF-010's (12 of 20). No pattern emitted an empty, inverted or
zero-width span, and no kept span changed. Three stored findings counted
as "new only" are spans both versions report as `cc_additive` on the
isolated parse.

**Decision.** The user chose to revert C2b. The concessive rows stay in
`PENDING`, and the 12 positive rows stay as guards.

### Phase 3: records only

With no cue merged, the detector code is the TF-010 code, so the spec
baseline and arXiv full reruns (requirements 11 and 12) would reproduce
the TF-010 reports. At the user's direction they were skipped, along
with the fresh H2 reading and the ratios (13 and 14). The TF-010
reports, `ARXIV_PIN` and its ratios stand for step 8.

**Verdict.** H1 fails: no cue set reaches 70% of the not-real findings
dropped with 90% of the real ones kept; the best, C2b, dropped 6 of 17.
H2 was not tested, since no cue was merged; TF-010's 49% stands. H3
fails for C2b: 15 of 20 kept arXiv findings are real, and 8 of 20
dropped ones are real against a limit of 2. Concessive and corrective
pairs with a verb in each conjunct share their syntax, and the
difference lies in whether the second predicate fills the negated
slot. A parse-level cue does not see that. Two leads remain untested: a
corrective marker in the first conjunct (`not simply`, `not merely`),
and parse agreement with `en_core_web_trf` (5.6) for the misparses.

## 19. TF-012 results (2026-11-26)

Step 8, part 1: per-pattern LRs for the design and spec register, the
pacino LLM specs over the TF-010 equal-weight pool. ticfinder stays at
494e4dd (sha256 f0fc55a44f37), and no detector, phrase list, level,
pattern name or fingerprint changed. Every sentence read stays in
`private/` and on the console. Report: `eval/llm-lr-2026-11-26.md`
with its JSON (`jsoncheck.py` gives MATCH, 47 rows).

### Phase 1: the corpus

**Preconditions.** `make regress` passed, ticfinder matched its pin,
and both TF-010 snapshots matched their checksum files. The corpus pin
is pacino f88a61b. Its working tree had uncommitted edits, so every file
is read from git at the pin.

**Kept list.** 157 `.md` and `.adoc` files under `docs/` and
`planning/`; the user approved 70 (234,602 raw words): the files under
`planning/arch/`, `interfaces/`, `observ/`, `perf/`, `showcase/`,
`testbenches/` and `verification/`, and three prose pages under
`docs/`. Left out: the status and debt logs, an archived session log,
prompts and prompt rules, the blog-process file, the task browser, the
landing page, 79 generated placeholder pages, and, by the user's ruling,
`PROJECT_CORE.md`, the RISC-V profile copy and the cgen-generated cache
document.

**Script.** `eval/llm_specs.py` has `survey`, `selftest`, `mask-report`
and `analyse`. It writes only under `private/llm-specs/`. On top of the
pool's markdown exclusions it adds multi-line HTML tags and `style`
blocks, mkdocs admonition markers, and declaration lines (`name : input
logic ...`, `name = value`). Its 15 selftest rows pass. At the user's
request `make regress` now runs this selftest and `spec_baseline.py
selftest` (58 rows); together they take under half a second.

**Masking.** Analysed as `.md`, as the Rust and OpenTitan sources were,
the median masked share was 49.8%. The planning files are decision
registries whose entries continue on indented lines, and ticfinder's
markdown-only indented-code rule blanked that prose as code. About 7
of 40 spot-checked sentences were left garbled. The user chose to analyse
the kept text as `.txt`, as the PEPs, RFCs and RISC-V sources were;
ticfinder still masks fenced code, tables, inline code and HTML. Then
the median masked share is 27.4% (4.4% to 89.6%), 26 files are over
40%, and 173,973 words are kept by the ASCII measure (140,849 by
ticfinder's count). Of 40 spot-checked sentences, 1 holds residue (a
two-column directory listing) and 1 is borderline (an attribute list).
**H1 holds.**

### Phase 2: the measurement

**Run.** 70 files in 101 s at nice 19 on one process, about 1,400 words
a second; words per file 63 to 10,280, median 1,323. The pool and arXiv
bootstraps rebuilt from the snapshots equal the TF-010 JSON on every
row (39 of 39 pool rows, 42 of 42 arXiv rows).

**LRs** (LLM rate over the equal-weight pool rate, 95% interval;
findings LLM / pool).

| row | LR | findings | arXiv post over pre | LR against author |
|---|---|---|---|---|
| `cc_negated_apposition` | 19.52 (14.65 to 26.17) | 213 / 132 | 5.01 | - |
| `cc_parallel_sibling` | 9.81 (5.76 to 17.01) | 41 / 37 | 2.27 | - |
| `CORRECTIVE_CONTRAST` | 6.58 (5.24 to 8.20) | 270 / 473 | 1.81 | - |
| `BORROWED_RIGOUR` | 2.32 (1.16 to 4.03) | 56 / 244 | 1.16 | - |
| `af_rather_than` | 2.25 (1.51 to 3.04) | 103 / 477 | 5.22 | - |
| `TRICOLON` and `tricolon` | 2.02 (1.83 to 2.25) | 806 / 4,575 | 1.42 | 1.70 |
| `ALTERNATIVE_FRAMING` | 1.20 (0.83 to 1.56) | 109 / 934 | 2.35 | 3.13 |
| `EMPHATIC_REFLEXIVE` | 0.87 (0.60 to 1.18) | 39 / 576 | 1.19 | - |
| `PARTICIPIAL_TAIL` | 0.54 (0.36 to 0.74) | 54 / 1,182 | 3.51 | 0.48 |
| `ABSTRACT_ADVERB` | 0.45 (0.25 to 0.71) | 40 / 947 | 1.53 | 0.70 |
| `LLM_DICTION` | 0.37 (0.07 to 0.94) | 32 / 1,058 | 1.37 | 0.51 |

Rows with 20 findings in the pool and fewer in the LLM corpus get no
LR: `EM_DASH` (0), `CONSULTANT_REGISTER` (1), `HOLLOW_BOOSTER`,
`HEDGE_STACK`, `VAGUE_QUANTIFIER`, `CLOSER`, `EMPTY_FRAME`,
`FRAME_MARKER`, `GAPPED_ANTITHESIS`, `af_instead_of` (6),
`cc_coordinated` (6), `cc_cleft` (10) and `cc_additive` (0). The LLM
writes the corrective contrast as an apposition (`cc_negated_apposition`,
213 findings); the coordinated form has 6.

**Prior.** The method-of-moments prior variance is 1.11 on the log
scale, a prior spread of a factor of 2.9, with a mean log offset of
-0.06. The arXiv change predicts the in-register LR poorly, so the
weights on the raw LR run from 0.67 to 1.00. The 4 rows under 50
findings on either side move by a median factor of 1.08, at most 1.54
(`LLM_DICTION`, 0.37 to 0.56). The user chose the raw LRs for banding.

**Hypotheses.**

- H2 holds, at the threshold: 7 of 10 rows whose arXiv interval lies
  above 1 have an LR above 1. The misses are `PARTICIPIAL_TAIL`,
  `ABSTRACT_ADVERB` and `LLM_DICTION`.
- H3 holds: all 6 rows with an LR against the author's specs fall on
  the same side of 1 as against the pool.
- H4 fails: of 12 LR rows, 7 lie above 1 and 3 below, and only 2
  intervals contain 1, where 3 were needed.

**Sanity reading.** 20 random LLM-corpus findings per row, counts only.

| row | real | row | real |
|---|---|---|---|
| `cc_negated_apposition` | 18 / 20 | `ALTERNATIVE_FRAMING` | 20 / 20 |
| `cc_parallel_sibling` | 20 / 20 | `EMPHATIC_REFLEXIVE` | 14 / 20 |
| `CORRECTIVE_CONTRAST` | 19 / 20 | `PARTICIPIAL_TAIL` | 19 / 20 |
| `BORROWED_RIGOUR` | 4 / 20 | `ABSTRACT_ADVERB` | 2 / 20 |
| `af_rather_than` | 20 / 20 | `LLM_DICTION` | 0 / 20 |

- `CORRECTIVE_CONTRAST` reads 19 of 20 real here against 49% in the
  pool, so its LR is biased low; on real findings alone it would be
  about twice as high.
- `BORROWED_RIGOUR` findings are 9 literal RISC-V terms (`idempotent`,
  `canonical` address), 7 structural uses of `by construction` and 4
  figurative ones. `LLM_DICTION` findings are all literal domain terms
  (`harness` 14, `dynamic` 5, `significant` 1), and 15 of the 20
  `ABSTRACT_ADVERB` findings are `mutually exclusive`. These three rows
  measure vocabulary and are flagged.
- 3 `EMPHATIC_REFLEXIVE` findings are reciprocal or object reflexives.
  3 more have a span that starts at the previous sentence's punctuation
  and a context sentence without the match. The pool has the same span
  artifact at a similar rate (22 of 11,014 findings), so the bug is in
  ticfinder; it is left for a later task.

**The corpus is steered.** pacino's prompts and its CLAUDE.md ban em
dashes and decorative phrasing, and the LLM corpus has no `EM_DASH` and
one `CONSULTANT_REGISTER` finding. The LRs measure this author's steered
model output. The low `PARTICIPIAL_TAIL` LR, against its 3.5 rise in
arXiv, is likely an effect of steering. It does not show that LLMs avoid
the construction.

### Phase 3: report and bands

**Proposed bands**, over the raw LR. Below the med cut is low.

| set | med from | high from |
|---|---|---|
| A | LR 1.5 | LR 3 |
| B | LR 1.25 | LR 2 |
| C | lower bound above 1 | lower bound 3 |

Sets A and C give the same band to every row. Of the 6 unflagged
rows, A and C change 4: `TRICOLON` and `tricolon` low to med,
`EMPHATIC_REFLEXIVE` med to low, `PARTICIPIAL_TAIL` high to low. B also
moves `af_rather_than` from med to high, and takes `TRICOLON` to high,
so 5 change. `ALTERNATIVE_FRAMING` stays low in every set. The flagged
`CORRECTIVE_CONTRAST` rows are high in every set, as they are now; the
vocabulary rows would be med or high (`BORROWED_RIGOUR`) and low
(`ABSTRACT_ADVERB`, `LLM_DICTION`). No level changed. Lowering
`PARTICIPIAL_TAIL` on a steered corpus would undo a level the arXiv rise
set, so it needs the user's judgement more than the others.

**Verdict.** H1, H2 and H3 hold; H4 fails. The LLM specs differ from
the human pool on 10 of 12 rows, in both directions. For the corrective
contrast, `rather than` and the tricolon the LR agrees with the arXiv
rise. For the participial tail, abstract adverbs and LLM diction it
does not, through steering and domain vocabulary. Part 2 of step 8 is
the user's choice of cut points, then the level changes with test rows
and harvest measured before and after.

## 20. TF-013 results (2026-11-26)

Step 8, part 2: the levels of set C, which the user chose after TF-012.
ticfinder started at 494e4dd (sha256 f0fc55a44f37) and is now at 28642ea
(sha256 5dc04c31b06b). Only confidence levels and their comments changed:
no detector logic, phrase list entry, pattern name or fingerprint. The
TF-012 LR tables stand and the LR report was not rerun.

### Phase 1: measure first

**Preconditions.** `make regress` passed and ticfinder matched its pin.
Harvest on a migrated copy of `$PACINO/waivers` in the scratchpad (19
waivers rekeyed) gave 132 accepted, 52 rewritten, 292 deleted and 3
open, the TF-010 totals. The committed `eval/labels.jsonl` and
`eval/harvest-summary.json` still hold the earlier totals (141, 54, 302)
and were left unchanged.

**LR by label.** `eval/llm_specs.py analyse --labels` computes the
`TRICOLON` LR for each label of the `tricolon` pattern from the stored
subtype counts, with the TF-012 joint bootstrap (LLM seed 12012, pool
seed 9009, arXiv seed 8008, 2,000 draws). It prints to the console and
writes nothing. The label counts sum to the pattern counts, and the
pattern row equals the TF-012 JSON.

| row | findings LLM / pool | LR (95% interval) | set C | arXiv post over pre, all sections |
|---|---|---|---|---|
| `tricolon` | 805 / 4,569 | 2.02 (1.83 to 2.24) | med | 1.42 (1.34 to 1.50) |
| `enumeration` | 214 / 1,366 | 1.98 (1.62 to 2.37) | med | 1.48 (1.37 to 1.60) |
| `list-like` | 478 / 2,722 | 1.93 (1.72 to 2.16) | med | 1.43 (1.35 to 1.51) |
| `figure` | 113 / 481 | 2.63 (1.91 to 3.54) | med | 1.22 (1.10 to 1.35) |

**H1 holds.** Every label's interval has its lower end above 1, so set
C gives each label med. `figure` has the highest LR, but its lower end
is under 3, so it does not reach high. In the abstract section of the
same arXiv tables, `enumeration` and `list-like` rose (1.58 and 1.54)
and `figure` was flat (0.94, 0.71 to 1.25), as in TF-004.

The LR against the author's specs has no label rows. The TF-010 author
table stores construction and pattern counts only. The user chose to
record the gap and not rerun; the pattern LR against the author (1.70)
stands.

**The choice.** Options (a), every label at med, and (c), the set C
band of each label, give the same levels. Option (b) would have put
`figure` at high and lowered harvest prec* at high from 0.29 to 0.24,
because blog `figure` findings are 1 rewritten against 9 accepted. The
user chose med for all three labels and kept `tricolon_parataxis` at
med. That pattern has 1 finding in the LLM corpus and 6 in the pool, so
it has no LR. Its override now equals the construction's level.

### Phase 2: the change

**Test rows.** Four `PATTERN_CASES` rows fix the level of one
`tricolon` finding per label (med) and one `EMPHATIC_REFLEXIVE` finding
(low). Three failed before the change, on the level alone; the `figure`
row already passed, since `figure` was med. The `PARTICIPIAL_TAIL` rows
at high and for `use` at med stay as guards.

**Levels.** `TRICOLON` went from low to med, with its `enumeration` and
`list-like` labels; `figure` and `tricolon_parataxis` stay at med.
`EMPHATIC_REFLEXIVE` went from med to low. `make regress` passed.

**H2 holds.** ticfinder ran before and after with `--json` and waived
findings shown.

| input | files | findings | other than confidence | `TRICOLON` low to med | `EMPHATIC_REFLEXIVE` med to low |
|---|---|---|---|---|---|
| `README.md` | 1 | 22 | 0 differ | 11 | 1 |
| `notes/*.md` | 4 | 43 | 0 differ | 24 | 3 |
| pacino blogs | 33 | 1,135 | 0 differ | 515 | 34 |

Spans, fingerprints, labels and stats are identical. The waived,
disabled and stale counts are the same, and `waivers/` is byte for
byte unchanged.

**H3 holds.** Harvest after gives the same labels, totals and pattern
and subtype rows; 221 `TRICOLON` rows moved to med and 12
`EMPHATIC_REFLEXIVE` rows to low.

| prec* | before | after |
|---|---|---|
| at high | 0.290 (9 / 22, 74 findings) | 0.290 (9 / 22, 74) |
| at med | 0.469 (23 / 26, 159) | 0.283 (39 / 99, 368) |
| at low | 0.192 (20 / 84, 246) | 0.267 (4 / 11, 37) |
| at med or above | 0.400 (32 / 48, 233) | 0.284 (48 / 121, 442) |

Prec* at med or above falls by 0.116, and the findings reported at med
or above nearly double. In the blogs the labels have prec* of 0.12
(`enumeration`), 0.22 (`list-like`) and 0.10 (`figure`).

### What the disagreement means

Section 5.3 asks for two measurements before a confident finding: an
LR, and whether the construction intrudes, from the editor's labels.
For `TRICOLON` they disagree. In the spec register the LLM writes about
twice as many series of three or more as human authors do. In the blog
register the editor kept most of them. The med level follows the LR, as
set C prescribes. The blog labels say that a `TRICOLON` finding at med
is usually one the editor keeps. Two readings remain open: the blog
labels may reflect a register where lists are expected, or an editor
who tolerates them. Step 12's fresh labels for the clause and noun
split can test the first.

### The `PARTICIPIAL_TAIL` exception

Set C would take `PARTICIPIAL_TAIL` from high to low (LR 0.54, 0.36 to
0.74). The user kept it at high, and its `use` lemma at med. The LLM
corpus is steered: pacino's instructions discourage decorative
phrasing, and the tail runs low there. In arXiv bodies the tail rose
3.5 times after LLMs, and 19 of 20 LLM-corpus findings read real
(section 19). A low LR from a corpus written to avoid the construction
does not show that LLMs avoid it. The exception is recorded here and
not in code.

### Phase 3: README and records

The README now says all three labels report at medium, and its
per-finding confidence example uses the `PARTICIPIAL_TAIL` `use` lemma,
since `TRICOLON` no longer reports `figure` above `enumeration`. `make`
shows the same 22 README findings as before, with the same
fingerprints. The glossary gained set C, label LR and recorded
exception.

## 21. TF-014 results (2026-11-26)

Step 15, items 1 to 3, after a fix for the span bug that TF-012's
sanity reading found (section 19). ticfinder started at a2d0a89
(sha256 5dc04c31b06b). Every sentence read stays in `private/` and on
the console.

### Phase 1: the span fix and the harvest files

**Preconditions.** `make regress` passed and ticfinder matched its pin.
Harvest ran on a copy of `$PACINO/waivers` in the scratchpad, migrated
with `--migrate-waivers` (19 waivers rekeyed). `$PACINO/waivers` itself
was not migrated and still holds 19 old-style ids. The copy gave 132
accepted, 52 rewritten, 292 deleted and 3 open, the TF-010 totals.

**The bug, measured.** A finding takes its context from the sentence
that holds the span's first token. Findings whose matched text is not
in their context, and, for the before set, spans whose first and last
tokens lie in different sentences:

| findings | `emphatic_reflexive` | `af_less_than` | `cc_cleft` across sentences |
|---|---|---|---|
| TF-010 pool (11,014) | 23 of 576 | 3 of 6 | 11 of 23 |
| TF-010 arXiv full run (110,962) | 69 of 1,155 | 8 of 17 | 9 of 28 |
| TF-012 LLM corpus (1,411) | 5 of 39 | 0 | 4 of 10 |
| before set: README, notes, blogs (1,200) | 1 of 38 | 0 | 4 of 8 |

No other pattern has a mismatch, `TRICOLON` included. Section 19's
count of 22 was rough; it is 23 `EMPHATIC_REFLEXIVE` findings in the
pool and none for `TRICOLON`. Every `cc_cleft` mismatch is the
"across sentences" form, which spans two sentences on purpose. A
reading of the cases on the console found two causes:

- `emphatic_reflexive` takes the reflexive and the three tokens before
  it. When the reflexive is one of the first three words of its
  sentence, the span starts in the previous sentence: at its full
  stop, its last words, or the blank line between paragraphs. The
  context is then the previous sentence. This is the bug H1 describes.
- `af_less_than` takes six tokens past `than`, which can run into the
  next sentence. The start and the context are right, but the text
  ends in the next sentence. The task asked only about spans that start
  early; the user chose to fix this one too.

**Test rows.** Six `SPAN_CASES` rows in `tests.py` check, through
`analyse()`, the span's first word and whether the text lies in its
context. Three `EMPHATIC_REFLEXIVE` rows (full stop, last words,
paragraph break) and the `af_less_than` row failed before the fix. A
reflexive far from its sentence start, and a cross-sentence `cc_cleft`
row kept as a guard, passed before and after.

**The fix.** `emphatic_reflexive` starts its span no earlier than the
reflexive's sentence, and `af_less_than` ends its span no later than
the sentence holding `than`. What either pattern matches is unchanged.
`make regress` passed.

**H1 holds.** ticfinder ran before and after with `--json` and waived
findings shown. README (22 findings) and `notes/*.md` (43) are
identical. In the 33 blogs, 1 of 1,135 findings changed: an
`EMPHATIC_REFLEXIVE` span that started at the previous sentence's last
word, whose fingerprint changed from 7e53fb to 3e8fcd. Every other
finding has the same span, fingerprint, label, confidence and context.
No finding that stayed inside one sentence changed. After the fix the
only spans that cross a sentence boundary are the 4 cross-sentence
clefts.

**Waivers.** No waiver in `waivers/` or in the migrated copy goes
stale. The changed finding was not waived. The 3 stale entries in
`waivers/` and the 10 in the migrated copy are the same ids before and
after the fix.

**Harvest.** The labels after the fix equal the labels before, row for
row and fingerprint for fingerprint (479 rows), since the changed
finding is in a blog outside the seven harvested ones: 132 accepted,
52 rewritten, 292 deleted, 3 open. The per-pattern and per-subtype
rows are equal, and so is prec* at each level: high 0.290 (9
rewritten / 22 accepted, 74 findings), med 0.283 (39 / 99, 368), low
0.267 (4 / 11, 37), med or above 0.284 (48 / 121, 442).

**Harvest files regenerated.** `eval/labels.jsonl` and
`eval/harvest-summary.json` were written from this harvest, on the
migrated copy of `$PACINO/waivers`; `$PACINO/waivers` was not
migrated. They held the totals from before TF-010 (141, 54, 302) and
now hold 132, 52, 292 and 3. The summary records ticfinder sha256
9a03a6bfeeb4, the phase 1 version, with `tf_commit` 28642ea "with
uncommitted changes", since it was written before the phase 1 commit.

### Phase 2: the new constructions

ticfinder started at c762d76 (sha256 9a03a6bfeeb4), the phase 1
commit. The user chose to land rewrite suggestions with `lemminflect`
(0.2.3, which the user installed).

**The rebuild.** The patch's `ticfinder.py` hunks applied to c762d76
with line offsets only. Its `tests.py` hunks did not apply and were
rebuilt by hand. Where the code differs from the patch:

- `TRAILING_LIGHT_VERB` is at low; the patch had med.
- `OBJECT_RELATIVE` reports every load at low; the patch had med for a
  load of 2 or more. The label still carries the load (`[load 2]`).
  Collocates such as "the decision the team made" still return low,
  which now equals the construction's level, so a later level change
  keeps them apart.
- `analyse()` copies a span's suggestion only for `OBJECT_RELATIVE`
  (the new `SUGGESTS` set). spaCy keys a span extension by the span's
  character bounds, so another construction's span with the same
  bounds would otherwise carry the suggestion.
- The patch's `PATTERN_CASES` rows asked for med on a load 3 finding;
  they now ask for low, and two `TRAILING_LIGHT_VERB` rows fix its
  level, one of them a collocate. The suggestion rows run before the
  span rows instead of before the `TRICOLON` count rows.
- The README rows and install note wait for phase 3.

What either construction matches, its guards, and the patch's 40
`CASES` rows and 5 suggestion rows are unchanged.

**Tests.** `make regress` passed. All 40 of the patch's rows pass in
the full suite, so none went into `PENDING`. With the 5 suggestion rows
and the 5 level rows, 50 new checks run. `eval/jsoncheck.py` gives
MATCH on all 7 committed report pairs. It reads report summaries, not
ticfinder's `--json`, so the `suggestion` field does not reach it; in
`--json` the field is a string on every finding, empty for every
existing construction.

**H2 holds.** ticfinder ran on the phase 1 after set with `--json` and
waived findings shown. Every finding of an existing construction is
identical in span, fingerprint, label, confidence and context (README
22, notes 43, blogs 1,135). The waived, disabled and stale counts are
unchanged, and the only spans that cross a sentence boundary are still
the 4 cross-sentence clefts. New findings, all at low:

| input | words | `zero_object_relative` by load 0 / 1 / 2 / 3 | `that_object_relative` 0 / 1 / 2 | `TRAILING_LIGHT_VERB` |
|---|---|---|---|---|
| `README.md` | 2,807 | 0 / 0 / 0 / 0 | 0 | 0 |
| `notes/*.md` | 3,624 | 1 / 1 / 0 / 0 | 0 | 4 (`make`) |
| pacino blogs | 97,075 | 5 / 12 / 9 / 2 | 2 / 1 / 2 | 2 (`make`) |

Of the 28 blog `zero_object_relative` findings, 18 carry a suggestion,
and so do all 5 `that_object_relative` findings.

**Speed.** On the 33 blogs, the phase 1 and phase 2 versions were run
in turn, twice, at nice 19. The first pair (100.0 s and 71.1 s)
includes a cold start under a load average near 24. The second pair
took 68.13 s and 68.07 s, about 1,425 words a second for both. The two
constructions cost nothing that this machine can measure.

### Phase 3: blog measurement and records

ticfinder is at 67a2ce3 (sha256 c435667005e1), the phase 2 commit.

**Harvest.** On the migrated copy, with `--by-subtype`, harvest gives
132 accepted, 54 rewritten, 302 deleted and 9 open. Every row of an
existing construction equals the phase 1 harvest: the same 479 labels
and fingerprints, and the same pattern and subtype rows. The new rows
add 2 rewritten, 10 deleted and 6 open. No waiver names a new
construction, so none is accepted and there is no prec*. The rewritten
share is rewritten over rewritten plus open. Open findings stand in
for findings left in place by the editor.

| pattern | label | rewritten | deleted | open | rewritten share |
|---|---|---|---|---|---|
| `zero_object_relative` | load 0 | 0 | 1 | 1 | 0.00 (0 / 1) |
| `zero_object_relative` | load 1 | 2 | 5 | 3 | 0.40 (2 / 5) |
| `zero_object_relative` | load 2 | 0 | 3 | 2 | 0.00 (0 / 2) |
| `zero_object_relative` | load 3 | 0 | 0 | 0 | - |
| `that_object_relative` | any | 0 | 0 | 0 | - |
| `TRAILING_LIGHT_VERB` | `make` | 0 | 1 | 0 | - |

**H3: too few findings to tell.** At load 2 or more the rewritten
share is 0 of 2; below it, 2 of 6 (0.33). The direction is the
reverse of H3. Only 8 findings have a rewritten or open label, too few
to separate the two groups. The deleted
findings, 4 at load 2 or more and 6 below, give no evidence either
way. Only 7 of the 33 blogs have waiver files and an edit history that
harvest reads. A test of H3 needs blogs edited after this step, with
waivers that mark which findings were kept.

**Reading.** On the console, 20 random blog findings of
`zero_object_relative` (seed 14014, of 28) and all 5
`that_object_relative` and all 2 `TRAILING_LIGHT_VERB` findings. Counts
only.

| pattern | real | not real |
|---|---|---|
| `zero_object_relative` | 16 / 20 | an embedded question (1), a fronted phrase before a main clause (2), a broken span (1) |
| `that_object_relative` | 2 / 5 | complement clauses after a noun (3) |
| `TRAILING_LIGHT_VERB` | 2 / 2 | |

Both `TRAILING_LIGHT_VERB` findings have a pronoun subject and one is a
collocate (`decision`). Of the 20 suggestions in the reading, 13 read
as a fair rewrite. The 7 that do not are on findings that are not real
object relatives, or on a `whose` head ("a block whose end placed by
the FTB"). `zero_object_relative` has 28 findings in the blogs (0.29 per 1,000
words), 2 in `notes/` and none in the README.

**README.** The construction table has both rows, a passage says what
they report and at what level, and the install section documents the
suggestions and the optional `lemminflect`. `make` reports the same 22
findings as before and 2 new ones, both kept: `TRICOLON` on the list
of the four load points, and `CORRECTIVE_CONTRAST` on "Use `md`, not
`sm`", an older sentence that now parses as one because of the new
paragraph above it, and which names a real choice. A participial tail
in the new passage was rewritten. The example in it is now in
backticks, which stops the new detector firing on it.

**Verdict.** H1 holds; the `af_less_than` overrun was a second cause
outside it, fixed at the user's choice. H2 holds. H3 cannot be tested
on the current blogs. The new detectors read about 4 in 5 real for
the zero form and 2 in 5 for the `that` form in this LLM text, and
both stay at `low` until step 15 item 4 measures their LRs.

## 22. TF-015 results (2026-11-27)

Step 15, items 4 to 6, and the two guards TF-014 found were needed.
Three phases, each committed: 22cf4fa (the detector work), c6014f0
(the corpus runs) and the phase 3 records.

### Phase 1: guards and gaps

ticfinder was at c435667005e1 (TF-014) before the change and is at
0aa23656bb24 after it. Harvest on a migrated copy of `$PACINO/waivers`
gave 132 accepted, 54 rewritten, 302 deleted and 9 open before, as in
TF-014 phase 3.

**Test rows first.** 37 pattern rows, 2 level rows and 1 suggestion
row. 20 checks failed before the change: the 2 new registry entries, 2
of the 3 complement-clause rows, the 10 positive `aux_object_relative`
rows, the 3 positive `as_parenthetical` rows, the 2 level rows and the
`whose` row. The third complement-clause row passed already, because
`md` tags its verb as a participle before `by`.

**Change.**
- `that_object_relative` drops a match when a verb comes before the
  head noun and the matched verb is followed, in its own clause, by a
  finite verb or a participle. This is the shape of "the rule that a
  defect found is fixed". A head that opens the sentence, or follows
  `that`, is kept. The rule reads the shape of the sentence and has
  no list of head nouns.
- A head that starts with `whose` gets no suggestion. Extending this
  to `which` and `what` changed a second suggestion, so it stays at
  `whose`.
- `aux_object_relative`: the clause verb follows `do`, `does`, `did`,
  `can`, `could`, `will` or `would`, with or without `not`. Its label
  gives the form and the load (`zero, load 2`). It gives no
  suggestion.
- `as_parenthetical`: `as`, a noun phrase, then a verb from a list of
  verbs that need an object, with no object after it. Verbs that allow
  the gap (`know`, `say`, `describe` and others) are never reported,
  and comparisons (`the same names as`, `as many as`) are skipped. A
  list of allowed verbs is used because most verbs can also run
  without an object ("as the cache grows").

**Measure.** `make regress` passes.
- H2, phase 1 part, holds. Every finding of every other construction
  is identical in README (24), `notes/` (47) and the blogs (1,137).
  All 28 blog `zero_object_relative` findings keep their span,
  fingerprint, label, confidence and context; one loses its
  suggestion, the `whose` case.
- H1, blog part, holds. The 3 complement clauses are gone and the 2
  real `that` findings kept.
- New: 14 `aux_object_relative` findings in the blogs (about 12 real
  on a console look; the misses are fronted phrases) and 2
  `as_parenthetical` findings in `notes/ticfinder-orc-context.md`,
  where the note quotes its own example.
- Harvest after: 132, 54, 303, 9. Every row of an existing pattern is
  unchanged; the one new row is a deleted `aux_object_relative`
  finding (zero form, load 1).

### Phase 2: the corpus pass

**Runs.** At 22cf4fa, nice 19, one process. Before each run the
TF-010 and TF-012 tables were checked against their checksum files
and snapshotted to `private/specs-tf015/`,
`private/arxiv/bodies-tf015/` and `private/llm-specs-tf015/`.

| run | load average before | time |
|---|---|---|
| `spec_baseline.py analyse` | 0.73 | 1,344 s |
| `arxiv_bodies.py analyse --sample-name full --seed 8008` | 2.48 | 7,683 s |
| `llm_specs.py analyse` | 25 (other jobs) | 231 s |

The arXiv process had loaded its script before the report code was
patched, so its report was rebuilt from the new tables with
`--report-only`. All 1,006 rows of the run's JSON are unchanged in the
rebuild. The spec report was rebuilt after its arXiv pin moved to
0aa23656bb24; all 144 rows of `spec-baseline-2026-11-25.json` are
unchanged in it.

**H2, corpus part: holds.** Per document, every construction and
pattern count of a construction in the old tables is equal, and no
word count changed: 11,014 pool and 608 author findings, 110,962 arXiv
findings over 1,556 papers, and 1,411 LLM-corpus findings over 70
documents. The LLM run's pin checks give 43 of 43 pool rows and 48 of
48 arXiv rows equal to the new JSON.

**New rows.** The three scripts report the rows of the first table
below. They also report a zero to `that` ratio: the zero form's rate
over the `that` form's rate, from the same bootstrap draw. A ratio of ratios divides two
corpora's ratio draws of the same index. `eval/jsoncheck.py` renders
both row types and gives MATCH on the three new reports (168, 1,028
and 67 rows) and on the 2026-11-25 and 2026-11-26 reports.
Reports: `eval/spec-baseline-2026-11-27.md`,
`eval/arxiv-bodies-full-2026-11-27.md` and `eval/llm-lr-2026-11-27.md`,
each with its JSON.

Rates per 1,000 words, and the LR over the equal-weight pool. The
arXiv column is post over pre, all sections.

| row | pool n | pool rate | arXiv ratio | LLM n | LR (95% CI) | set C |
|---|---|---|---|---|---|---|
| `OBJECT_RELATIVE` | 125 | 0.07 | 0.94, flat | 54 | 5.74 (3.69 to 8.31) | high |
| `zero_object_relative` | 57 | 0.03 | 1.08, flat | 41 | 8.70 (5.06 to 14.01) | high |
| zero form, load 0 to 1 | 33 | 0.02 | 1.20, flat | 30 | 12.49 (6.94 to 22.69) | high |
| zero form, load 2 or more | 24 | 0.02 | 0.98, flat | 11 | too few | low |
| `that_object_relative` | 42 | 0.02 | 0.68 (0.47 to 0.94), fell | 1 | too few | low |
| `aux_object_relative` | 23 | 0.01 | 0.80, flat | 12 | too few | low |
| `as_parenthetical` | 3 | 0.00 | too few | 0 | too few | low |
| `TRAILING_LIGHT_VERB` | 5 | 0.00 | too few | 0 | too few | low |

Zero to `that` ratio:

| corpus | zero n | that n | ratio (95% CI) |
|---|---|---|---|
| pool, equal-weight | 57 | 42 | 1.87 (1.16 to 3.20) |
| IETF RFCs | 27 | 26 | 1.04 (0.58 to 1.83) |
| arXiv pre, all | 411 | 142 | 2.89 (2.36 to 3.59) |
| arXiv post, all | 340 | 74 | 4.59 (3.49 to 6.19) |
| LLM corpus | 41 | 1 | too few |

The other four sources and the author's specs have too few. The
arXiv post over pre ratio of ratios is 1.59 (1.12 to 2.27) over all
sections. The LLM over pool ratio of ratios is too few.

**H3: holds for arXiv, too few for the LLM corpus.** The arXiv rise
comes from the `that` form, which fell (0.68), while the zero form
was flat (1.08). The LLM corpus has 41 zero findings and 1 `that`
finding, which leans the predicted way but is under the 20-finding
minimum.

**H4: fails as stated.** The zero form's interval lies above 1, as
predicted. Its lower end, 5.06, is past 3, so set C gives `high`, one
level above the predicted `med`. The load 0 to 1 group also gives `high`; load 2 or more is
too few. `TRAILING_LIGHT_VERB` has no LLM findings, so it gives
`low`.

**Reading.** On the console, 20 random findings per pattern (all if
fewer), seed `15015-{corpus}-{pattern}`. Counts only.

| pattern | pool | LLM corpus |
|---|---|---|
| `zero_object_relative` | 9 / 20 | 17 / 20 |
| `that_object_relative` | 14 / 20 | 1 / 1 |
| `aux_object_relative` | 13 / 20 | 10 / 12 |
| `as_parenthetical` | 0 / 3 | none |
| `TRAILING_LIGHT_VERB` | 2 / 5 | none |

H1, pool part, holds at 14 of 20; the misses are `that` clauses after
nouns of possibility or expectation and after verbs such as `note` and
`show`. The zero form's pool misses are a verb tagged as a noun after
a pronoun, with a participle after it; subordinate clauses with no
comma; and `There are no X defined`. The aux form's misses are
embedded questions with `what` or `which` and a fronted phrase. The 3
pool `as_parenthetical` findings are intransitive or particle uses. No
light-verb closure turned up in the LLM reading.

The zero form reads 17 of 20 real in the LLM corpus and 9 of 20 in the
pool. The pool rate holds more false positives, so the measured LR
likely understates the LR for real object relatives.

### Phase 3: parse agreement and records

**H5: holds.** Every `OBJECT_RELATIVE` and `TRAILING_LIGHT_VERB` row of
`tests.py` (77 rows, 75 distinct sentences) was parsed with `md` and
with `en_core_web_trf` 3.8.0 on the CPU. The two models tokenise every
row the same way. For a positive row, `md`'s match gives the clause
verb and the head noun's range, and a model gets the arc when the verb
is a `relcl` whose head is a noun in that range.

| positive rows | rows | `md` | `trf` |
|---|---|---|---|
| `zero_object_relative` | 8 | 4 | 8 |
| `that_object_relative` | 6 | 4 | 6 |
| `aux_object_relative` | 10 | 8 | 10 |
| `TRAILING_LIGHT_VERB` | 6 | 3 | 5 |
| `as_parenthetical` | 3 | 0 | 0 |
| all | 33 | 19 (58%) | 29 (88%) |
| all but `as_parenthetical` | 30 | 19 (63%) | 29 (97%) |

An as-parenthetical has no head noun, so neither model gives it a
`relcl` arc; it would need its own path. `trf`'s one other miss parses
the imperative `Undo` as a preposition.

On negative rows, a `relcl` arc anywhere in the sentence comes from
`md` on 13 of 44 and from `trf` on 12. Most of these are correct arcs:
the negatives include subject relatives, short pronoun-subject
clauses and heavy-verb relatives that the detectors exclude by
design. On the 3 complement-clause rows `md` gives a `relcl` arc on 2
and `trf` on none; `trf` labels those clauses `acl`, which is the
distinction the phase 1 guard draws by sentence shape.

`trf` parsed the 77 rows with both models in 22 s on one thread. A
dependency path on `relcl` is worth a later task. It needs a speed
check on the blogs, where `trf` is much slower than `md`, and
precision measured against the phase 2 readings. With
`spacy-curated-transformers` installed, every ticfinder run prints a
`torch.jit.script` deprecation warning on stderr; the findings are
unchanged.

**Proposed levels.** No level was changed. Set C from the phase 2
LRs, next to the readings and the blog harvest (TF-014 phase 3 and
TF-015 phase 1; rewritten, deleted, open):

| row | set C | pool reading | LLM reading | blog reading | blog harvest |
|---|---|---|---|---|---|
| `zero_object_relative`, load 0 to 1 | high | | | | 2, 6, 4 |
| `zero_object_relative`, load 2 or more | low (too few) | | | | 0, 3, 2 |
| `zero_object_relative`, all | high | 9 / 20 | 17 / 20 | 16 / 20 | 2, 9, 6 |
| `that_object_relative` | low (too few) | 14 / 20 | 1 / 1 | 2 / 5 before the guard, 2 / 2 after | none |
| `aux_object_relative` | low (too few) | 13 / 20 | 10 / 12 | about 12 / 14 | 0, 1, 0 |
| `as_parenthetical` | low (too few) | 0 / 3 | none | none | none |
| `TRAILING_LIGHT_VERB` | low (too few) | 2 / 5 | none | 2 / 2 | 0, 1, 0 |

The zero form is the one row set C would raise. Its LR rests on 41
LLM findings from one steered corpus. Its pool precision is 9 of 20,
so the precision fix may come before a level change. The user
chooses in a later task.

**README.** The `OBJECT_RELATIVE` passage now describes the guard and
the two new patterns. Its examples are in backticks. It ends with the
corpus result.
`make` reports the same 24 findings as before.

**Verdict.** H1 holds (blogs and pool). H2 holds for the
documents and for all three corpora. H3 holds for arXiv and has too few
findings for the LLM corpus. H4 fails as stated: the zero form would
be `high`, and `TRAILING_LIGHT_VERB` has too few findings. H5 holds:
`trf` gives the arc on 88% of positive rows against 58% for `md`.

## 23. TF-016 results (2026-11-28)

Step 18: a precision fix for `zero_object_relative` in human text, a
fix or null result for `as_parenthetical`, and part (1) of technical
debt item 4, a `trf` parse of real findings. Three phases, each
committed: the measurement (no code change), 4b6204e (the guards) and
the corpus runs with these records. Every sentence read stays in
`private/tf016/`; test rows are synthetic.

### Phase 1: labelled sets and the `trf` parse

**Preconditions.** `make regress` passed and ticfinder was at
0aa23656bb24. The current tables rebuild the three TF-015 reports with
every JSON row and every markdown line unchanged (168, 1,028 and 67
rows). `en_core_web_trf` 3.8.0 loads on the CPU; there is no CUDA.

**Labelled sets.** 218 findings, labelled `real` or `not real` with a
failure kind, in `private/tf016/labels.jsonl`. The development set was
used to design the guards. The held-out set was labelled before any
guard was written and was used only to score them.

| set | corpus | n | real |
|---|---|---|---|
| development | pool (TF-015 draw) | 20 | 8 |
| development | blogs (seed 14014) | 20 | 16 |
| development | arXiv pre | 40 | 3 |
| held-out | pool (the other 37) | 37 | 19 |
| held-out | arXiv pre | 40 | 2 |
| held-out | LLM corpus | 41 | 36 |
| aux form | arXiv pre | 20 | 13 |

The pool development reading gives 8 of 20 against TF-015's 9; the
difference is one finding whose span ends on a noun read as the verb,
counted here as a broken span. The blog draw reproduces TF-014's 16
of 20. In arXiv pre-window bodies almost every zero-form finding is a
false hit, so the arXiv held-out set has only 2 real findings and the
90% keep bar is read on pool and arXiv together.

Failure kinds of the zero form over all sets:

| failure kind | n | in the development set |
|---|---|---|
| a main verb read as the head, then a participle (`we use the cache model based on the trace`) | 67 | 33 |
| a noun or modifier tagged as the clause verb (`we group the accuracy results by tool`) | 15 | 7 |
| a main verb read as the head, then a complement clause (`we assume the input activations reside in the cache`) | 10 | 4 |
| an embedded question (`say which pointers a branch saves`) | 8 | 2 |
| a fronted phrase before the main clause, with no comma | 7 | 2 |
| `There are no X defined` | 4 | 2 |
| a subordinate clause with no comma | 3 | 2 |
| a broken span | 2 | 1 |
| a reduced passive participle read as the clause verb | 2 | 0 |

In the aux set the misses are complement clauses after a noun or a verb
(4), embedded questions (2) and a subject relative before the main
verb (1).

**The `trf` parse (H2, debt item 4 part 1).** Each labelled sentence
was parsed alone with `md` and with `trf` at nice 19 on one thread. A
model keeps a finding when it gives a `relcl` arc from a noun in the
span before the matched verb to that verb. The two models tokenise all
218 sentences the same way.

| held-out | real kept, `md` | real kept, `trf` | not real dropped, `md` | not real dropped, `trf` |
|---|---|---|---|---|
| human (pool and arXiv pre) | 16 / 21 | 20 / 21 (95%) | 54 / 56 | 55 / 56 (98%) |
| LLM corpus | 22 / 36 | 29 / 36 (81%) | 5 / 5 | 5 / 5 |

On the aux set `trf` keeps 12 of 13 real findings and drops all 7 not
real. `md` took 0.031 s a sentence (1.1 ms a word) and `trf` 0.63 s
(23.4 ms a word), about 20 times slower, with the machine's load
average near 30 from other jobs.

### Phase 2: the guards

**Preconditions.** The before set (README 24, `notes/` 51 and blogs
1,182 findings) was written to the scratchpad. Harvest on a migrated
copy of `$PACINO/waivers` gave 132 accepted, 54 rewritten, 303 deleted
and 9 open, as in TF-015 phase 1.

**Test rows first.** 18 negative zero-form rows, one or more for each
failure kind the development set shows at least twice; 9 positive rows
near each guard's edge; 1 negative aux row; 5 negative and 1 positive
`as_parenthetical` rows. All 24 negative rows failed before the change
and the 10 positive rows passed.

**Guards.** Six guards in `_zero_guard()`, applied to the zero and aux
forms and never to `that_object_relative`:
- `pronoun_verb_head`: a verb-tagged head after `we`, `they`, `which`
  or `that` is that pronoun's main verb.
- `noun_verb_head`: a verb-tagged head after a noun, with a participle
  after it that takes its own phrase, such as `called` and a name.
- `copula_head`: a form of `be` read as the head (`There are no X
  defined`).
- `wh_question`: `which` or `what` opens the match.
- `fronted_phrase`: the sentence opens with a preposition, no verb
  comes before the match, and another verb follows the matched one with
  no punctuation between.
- `subordinate_no_comma`: a subordinate word before the match, no comma
  between it and the verb, and no verb after.

Scored on each labelled sentence parsed alone with `md` (not real
dropped, real kept):

| guard | development | held-out human | held-out LLM | aux set |
|---|---|---|---|---|
| `pronoun_verb_head` | 35 / 53, 27 / 27 | 31 / 56, 21 / 21 | 0 / 5, 36 / 36 | 3 / 7, 12 / 13 |
| `noun_verb_head` | 4 / 53, 27 / 27 | 3 / 56, 21 / 21 | 0 / 5, 36 / 36 | 0 / 7, 13 / 13 |
| `copula_head` | 2 / 53, 27 / 27 | 2 / 56, 21 / 21 | 0 / 5, 36 / 36 | 0 / 7, 13 / 13 |
| `wh_question` | 4 / 53, 27 / 27 | 6 / 56, 21 / 21 | 1 / 5, 36 / 36 | 2 / 7, 13 / 13 |
| `fronted_phrase` | 5 / 53, 27 / 27 | 5 / 56, 21 / 21 | 1 / 5, 36 / 36 | 0 / 7, 13 / 13 |
| `subordinate_no_comma` | 2 / 53, 26 / 27 | 2 / 56, 20 / 21 | 0 / 5, 35 / 36 | 0 / 7, 12 / 13 |
| all six | 46 / 53, 26 / 27 | 40 / 56, 20 / 21 (95%) | 2 / 5, 35 / 36 (97%) | 4 / 7, 11 / 13 |
| `trf` `relcl` arc | | 55 / 56, 20 / 21 | 5 / 5, 29 / 36 | 7 / 7, 12 / 13 |

Every guard keeps at least 90% of the real held-out findings in each
corpus, so none was reverted. Ten held-out human findings were not
found again when their sentence was parsed alone; they count as kept.

**H1: holds in human text, fails in the LLM corpus.** Together the
guards drop 40 of 56 held-out human findings labelled not real (71%)
and keep 20 of 21 real ones (95%). In the LLM corpus they keep 35 of 36
real findings but drop only 2 of the 5 not real, under half.

**H2: holds in human text, fails in the LLM corpus.** `trf` drops 55 of
56 and keeps 20 of 21 in human text, but keeps only 29 of 36 real LLM
findings (81%). On the 56 human findings labelled not real, the guards
and `trf` both drop 39; the guards alone drop 1 and `trf` alone 16.
Each drops one real human finding, and not the same one. In the LLM
corpus the guards drop one real finding and `trf` seven, none in
common.

**`subordinate_no_comma`, a variant left out.** The guard drops as many
real findings as false ones: a relative at the end of a mid-sentence
`because` or `where` clause (`because it reads the value the loop
wrote`). Its false hits open the sentence (`If this raises an error the
error propagates up`). A variant that needs the subordinate word to
open the sentence would keep those real findings. It was designed after
the held-out result was read, so under the TF-011 rule it is recorded
here and left out of the code.

**`as_parenthetical` (H5): null result.** On the console, 20 arXiv
findings (seed `16016-as-arxiv`, of 27) and the 3 pool findings. None is
a real as-parenthetical. The `as` is causal or temporal and its verb
goes on, after an adverb or an object (`as the table has only four
ways`), a particle (`takes up`, `carries out`) or an `-ing`
complement, or the `as` is a preposition (`as a whole`). The
pattern now needs its verb to end the clause, followed by punctuation
or a conjunction. This removes all 30 stored corpus findings. Whether
to remove the pattern is the user's decision.

**Measure.** `make regress` passes; ticfinder is at 4e1a292ac4ea.
- H3, phase 2 part, holds. Every finding outside the changed patterns
  is identical in README (24), `notes/` (47) and the blogs (1,139),
  every `that_object_relative` finding among them. Gone: 6 blog
  `zero_object_relative` findings (load 1: 2, load 2: 4), 1 blog
  `aux_object_relative` finding (zero, load 1) and 1 `as_parenthetical`
  finding in `notes/`. None added. Four of the 6 zero-form findings are
  in the blog reading: 3 not real and 1 real, the case
  `subordinate_no_comma` drops.
- Harvest after: 132 accepted, 54 rewritten, 300 deleted and 8 open.
  Only `zero_object_relative` moved (deleted 9 to 6, open 6 to 5,
  rewritten 2); every other pattern and subtype row is unchanged.

### Phase 3: the corpus pass

**Runs.** The TF-015 tables were copied with checksum files to
`private/specs-tf016/`, `private/arxiv/bodies-tf016/` and
`private/llm-specs-tf016/`. `spec_baseline.py` and `llm_specs.py`
now pin 4e1a292ac4ea and read the 2026-11-28 tables;
`arxiv_bodies.py` takes its output names on the command line and
needed no change. Each run went at nice 19 on one thread at
4b6204e:

| run | load average at start | time |
|---|---|---|
| arXiv full (`--seed 8008`) | 1.97 | 6,459 s |
| spec baseline | 1.29 | 1,241 s |
| LLM corpus | 1.09 | 111 s |

**H3, corpus part: holds.** In every document of the pool (602), the
author's files (36), the arXiv bodies (1,556) and the LLM corpus (70),
every construction and pattern row outside the changed patterns has
the TF-015 count and word count. `eval/jsoncheck.py` gives MATCH on
the three reports (165, 1,017 and 66 rows). They have 3, 11 and 1
fewer rows than the TF-015 reports; every row gone is a changed
pattern that fell under a 20-finding cut. Findings of the changed
patterns:

| corpus | `zero_object_relative` | `aux_object_relative` | `as_parenthetical` |
|---|---|---|---|
| pool | 57 to 32 | 23 to 19 | 3 to 0 |
| author's files | 4 to 1 | unchanged | none |
| arXiv bodies, all sections | 777 to 159 | 95 to 68 | 27 to 0 |
| LLM corpus | 41 to 37 | 12 to 10 | none |

**H4: holds.** The zero form before (TF-015) and after:

| row | TF-015 | TF-016 |
|---|---|---|
| pool findings, rate | 57, 0.03 | 32, 0.02 (0.01 to 0.03) |
| LLM findings, rate | 41, 0.29 | 37, 0.26 (0.15 to 0.37) |
| LR over the pool | 8.70 (5.06 to 14.01) | 14.28 (7.41 to 27.86) |
| arXiv post over pre, all sections | 1.08 (0.90 to 1.29) | 2.52 (1.51 to 4.10) |
| load 0 to 1: LLM, pool | 30, 33 | 27, 25 |
| load 0 to 1: LR | 12.49 (6.94 to 22.69) | 16.52 (8.66 to 34.49) |
| load 0 to 1: arXiv ratio | 1.20 (0.90 to 1.61) | 3.16 (1.75 to 5.90) |
| load 2 or more: LLM, pool | 11, 24 | 10, 7 (too few) |
| load 2 or more: arXiv ratio | 0.98 (0.79 to 1.22) | 1.65 (0.85 to 3.14) |

Zero to `that` ratios:

| corpus | TF-015 | TF-016 |
|---|---|---|
| pool, equal-weight | 1.87 (1.16 to 3.20) | 1.03 (0.56 to 1.77) |
| arXiv pre, all sections | 2.89 (2.36 to 3.59) | 0.37 (0.25 to 0.50) |
| arXiv post, all sections | 4.59 (3.49 to 6.19) | 1.36 (0.89 to 1.95) |
| arXiv post over pre | 1.59 (1.12 to 2.27) | 3.73 (2.19 to 6.16) |
| LLM corpus | too few (1 `that`) | too few (1 `that`) |

The guards removed most of the arXiv pre-window zero findings (411 to
52) and fewer of the post-window ones (340 to 101), so the arXiv ratio
now rises clearly where in TF-015 it was flat. The phase 1 reading
found only 5 of 80 arXiv pre findings real, so the TF-015 ratio was
mostly false hits in both windows. In human text the zero form is now
about as common as the `that` form; in TF-015 it seemed almost twice
as common.

A fresh pool reading (seed `16016-pool-after`, 20 of 32) finds 15
real, against 9 of 20 in TF-015. The 5 not real: two fronted phrases
with no comma (as in `In the early sessions the user contributed`), a reduced
passive participle with no subject of its own, a broken span across
an indirect object, and a span that ends on a noun before the clause's verb, read as a broken span. A
fresh LLM reading (seed `16016-llm-after`, 20 of 37) finds 18 real,
against 17 of 20 in TF-015: one match runs across a sentence break,
and one is a main verb with a participle after it. The LR's lower end,
7.41, is above 3.

**Proposed levels.** No level was changed. Set C from the TF-016 LRs,
next to the readings and the blog harvest after phase 2 (rewritten,
deleted, open):

| row | set C | pool reading | LLM reading | blog reading | blog harvest |
|---|---|---|---|---|---|
| `zero_object_relative`, load 0 to 1 | high | | | | 2, 3, 4 |
| `zero_object_relative`, load 2 or more | low (too few) | | | | 0, 3, 1 |
| `zero_object_relative`, all | high | 15 / 20 | 18 / 20 | 16 / 20 before, 3 of the 4 dropped were not real | 2, 6, 5 |
| `that_object_relative` | low (too few) | 14 / 20 (TF-015) | 1 / 1 | 2 / 2 | none |
| `aux_object_relative` | low (too few) | 13 / 20 before the guards | 10 / 12 before | about 12 / 14 | 0, 1, 0 before, none after |
| `as_parenthetical` | none to band | 0 / 3 | none | none | none |
| `TRAILING_LIGHT_VERB` | low (too few) | 2 / 5 | none | 2 / 2 | 0, 1, 0 |

The zero form is still the one row set C would raise, now with pool
precision near the LLM reading's. Its LR rests on 37 findings from one
steered corpus. The load 2 or more group has too few pool findings
for an LR. `as_parenthetical` has no findings left in any corpus;
keeping it as a pattern that finds nothing, or removing it, is the
user's decision.

**README.** The `OBJECT_RELATIVE` passage says what the zero form now
skips, gives the new pool reading and LR, and says `as_parenthetical`
found no real case. `make` reports the same 20 findings as before the
edit.

**Verdict.** H1 holds in human text and fails in the LLM corpus,
where only 5 findings were not real and the guards dropped 2. H2 holds
in human text and fails in the LLM corpus: `trf` keeps 81% of the real
LLM findings. Together the guards and `trf` drop 39 of the same 56
false human findings; `trf` drops 16 more, at 20 times the parse time.
H3 holds for the test documents, the blogs and every corpus. H4
holds: 15 of 20 pool findings are real and the LR's lower end is 7.41.
H5 is a null result. Debt item 4 part (1) is done; parts (2), a
`trf` check in ticfinder, and (3), a GPU option, are left open.

## 24. TF-017 results (2026-11-28)

Step 19: the levels for the object relatives, under set C, and the
removal of `as_parenthetical`. ticfinder started at b08b78d (sha256
4e1a292ac4ea) and is now at ed4fa5c (sha256 9f3bdb45ad91). No other
detector logic, phrase list entry, pattern name or fingerprint changed.
No corpus was rerun, so the TF-016 reports stand.

### Phase 1: the change

**Preconditions.** `make regress` passed and ticfinder matched its pin.
No waiver in `waivers/` or `$PACINO/waivers` names `as_parenthetical`.
The before set was written to the scratchpad: README 24, `notes/` 50
and the blogs 1,175 findings, waived findings shown. Harvest on a
migrated copy of `$PACINO/waivers` in the scratchpad (19 waivers
rekeyed) gave 132 accepted, 54 rewritten, 300 deleted and 8 open, the
TF-016 phase 2 totals.

**Test rows first.** The two `zero_object_relative` level rows (load 3
and load 0) now expect `high`, and a new row at load 2 does too. All
three failed before the change, on the level alone. The
`that_object_relative` and `aux_object_relative` level rows expect
`low` and passed before and after. The old comment called the load 0
row load 1; it was corrected.

**Levels.** `_object_relatives()` now gives `high`, and only
`zero_object_relative()` passes it through. The other two patterns
give `low` in their own code. `OBJECT_RELATIVE` keeps `low` as its declared level,
so a pattern added later starts there. The load stays in the label.

**Removal.** `as_parenthetical`, `_AS_NEEDS_OBJECT` and `_AS_GAP_OK`
were deleted from `ticfinder.py`, with the pattern's 22 detector rows,
its level row and its registry entry in `tests.py`. `eval/llm_specs.py`
drops it from `CURRENT` and gives the zero form `high`;
`eval/arxiv_bodies.py` drops it from `ORC_ROWS`. No selftest row named
it.

**Measure.** `make regress` passed, with the `spec_baseline.py` (58 of
58) and `llm_specs.py` (15 of 15) selftests. `eval/jsoncheck.py` gives
MATCH on the three TF-016 reports, which were not regenerated.

**H1 holds.** Before and after, finding by finding:

| input | files | findings before / after | other than confidence | zero form low to high |
|---|---|---|---|---|
| `README.md` | 1 | 24 / 24 | 0 differ | 0 |
| `notes/*.md` | 4 | 50 / 49 | 1 gone (H2) | 2 |
| pacino blogs | 33 | 1,175 / 1,175 | 0 differ | 22 |

Construction, pattern, span, subtype and fingerprint are identical for
every other finding, and no other confidence moved. The waived,
disabled and stale counts are the same, and `waivers/` is unchanged.

**H2 fails on one finding.** `notes/ticfinder-orc-context.md` had one
`as_parenthetical` finding, unwaived: the note quotes the construction
as its own example (`"as the planning documents use"`). It goes with
the pattern, and that file's count falls from 21 to 20 (13.7 to 13.1
per 1,000 words). The blogs and README had none. No waiver names the
pattern, so none goes stale. The user accepted the change and asked
for it to be recorded here.

**H3 holds.** Harvest after gives the same labels, totals, and pattern
and subtype rows. 13 `zero_object_relative` rows moved from `low` to
`high`: 2 rewritten, 6 deleted and 5 open, none accepted.

| prec* (rewritten / accepted, findings) | before | after |
|---|---|---|
| at high | 0.290 (9 / 22, 74) | 0.333 (11 / 22, 87) |
| at med | 0.283 (39 / 99, 368) | 0.283 (39 / 99, 368) |
| at low | 0.353 (6 / 11, 52) | 0.267 (4 / 11, 39) |
| at med or above | 0.284 (48 / 121, 442) | 0.292 (50 / 121, 455) |

Prec* at `high` rises by 0.043 and at `med` or above by 0.008. The
rise rests on 2 rewritten blog findings; the blogs give the zero form
no accepted label, so harvest cannot yet say how often an editor keeps
one.

### Phase 2: records

The README's `OBJECT_RELATIVE` passage gives the zero form at high and
the other patterns at low, and says the `as` clause pattern was removed
after no real case turned up. `make` reports the same 20 findings as
before the edit. The glossary marks the as-parenthetical and
clause-end guard rows removed in TF-017; no new term was needed.

**Verdict.** H1 and H3 hold. H2 fails on one quoted example in
`notes/`, which the removal takes with it. The zero form's level now
follows its LR. Two limits from TF-016 stand: the LR rests on 37 LLM
findings from one steered corpus, and the load 2 or more group has too
few pool findings for its own LR, so it takes the pattern's level.

## 25. TF-018 results (2026-11-29)

Step 20: debt rows 1 to 3 (code masking, the isocolon citation,
`harvest.py --no-code-mask`), the `subordinate_no_comma` variant and
the corpus reruns. ticfinder started at 592feb7 (sha256 9f3bdb45ad91)
and is now at 5c20e24 (sha256 572d579f6330). Only the masker changed.
No detector, phrase list entry, pattern name, level or fingerprint
changed. All sentences read stay under `private/tf018/` and the
scratchpad; test rows are synthetic.

### Phase 1: the harvest flag and the citation

**Preconditions.** `make regress` passed and ticfinder matched its pin.
The before set, waived findings shown: README 24, `notes/` 49 and the
blogs 1,175. Harvest on a migrated copy of `$PACINO/waivers` (19
waivers rekeyed) gave 132 accepted, 54 rewritten, 300 deleted and 8
open.

**H1 holds.** `harvest.py --no-code-mask` sets `ticfinder.CODE_MASK`
off for its own run, and its final-sentence masking now follows that
flag. Without the flag the summary and `labels.jsonl` are
byte-identical. With it, the totals and every row are the same on the
blogs. A new `cli` test runs harvest on a temporary git repo whose
document has a prose tricolon and one on a code line: 1 `TRICOLON` by
default, 2 with the flag.

**H5 holds.** No published source gives a 55% POS-match threshold.
Al-Khatib, Morari and Stein (ArgMining 2020) define isocolon as
similarly structured elements of the same length, with no figure. A
2024 survey reports a 75% figure from Java (2015), not validated. The
comment in `tricolon()` and the README now call the threshold
ticfinder's own. No code changed.

### Phase 2: the masker

**Test rows first.** 15 positive masking rows (whole-line `//`, `#`,
`;` and `--` comments, rule lines, `/* */` blocks, preprocessor lines,
assembly, bit-encoding rows, pseudocode, and a comment line after a
label) and 13 negative rows that the code masker must leave alone
(markdown and plain-text headings, a colon sentence, numbered steps,
one inline identifier, horizontal rules, `#.` lists, issue numbers, a
dash aside, prose conditions with `=`, a wrapped line starting
`#ifdef`, and prose naming registers). All were written by hand.

**The change.** `code_shape()` reads each line's kind of code, and
`mask_code_lines()` treats a shaped line as code-like. `//`, `/*`,
assembly and bit-encoding lines are blanked anywhere; the other shapes
follow the position rule. A comment or pseudocode line is not kept
for running on into prose. In plain text a `#` line is a comment
unless it is in heading form; that guard was added after the masker
blanked headings in `samples/sample1.txt`, with a test row first.

**Newly blanked lines.**

| corpus | lines | comment | bits | asm | assign | pseudo | next to code |
|---|---|---|---|---|---|---|---|
| author's specs | 590 | 368 | 154 | 20 | 8 | 7 | 33 |
| spec pool | 1,649 | 612 | 5 | 0 | 848 | 35 | 149 |

The pool's lines are mostly IETF (1,526) and PEPs (118).

**H2 holds.** Spot-checks of 40, seed 20261128:

| sample | code | lone identifiers | layout | prose |
|---|---|---|---|---|
| author, newly blanked | 39 | - | - | 1 |
| pool, newly blanked | 40 | - | - | 0 |
| author, kept with a code signal, before | 17 | 5 | 1 | 17 |
| author, kept with a code signal, after | 8 | 11 | 2 | 19 |
| pool, kept with a code signal, before | 16 | 1 | 2 | 21 |
| pool, kept with a code signal, after | 12 | 2 | 2 | 24 |

The one prose line newly blanked is an all-caps note written as `#`
comments. Kept words fell from 89,740 to 87,704 in the author's specs
(2.3%) and from 1,946,578 to 1,940,237 in the pool (0.3%). The median
per-file code-masked share in the author's specs rose from 0.8% to
2.5%. One author file is narrative prose written as `//` lines, about
150 words, and is now fully masked; no guard was added for it after
seeing the data. What the masker still keeps: lines of one identifier
(the largest kind left), and XML, JSON, YANG, hex dump and base64
lines in the pool.

In README, `notes/`, the blogs and `samples/`, the masked text is
unchanged in all 40 files, the findings are identical, no waiver goes
stale, and harvest is byte-identical.

### Phase 3: the `subordinate_no_comma` variant

The variant would drop a match only when the subordinate word opens
the sentence. A wrapper turned that guard alone off and collected the
findings it drops: 15 in all (pool 3, arXiv bodies 7, LLM corpus 2,
blogs 3). 7 were already in the TF-016 sets, which left 8 fresh ones,
labelled before any code: 4 real (arXiv 1, LLM 1, blogs 2) and 4 not
real (arXiv 4).

**H3: too few.** 4 real findings is under the 10 the TF-011 rule
needs, so the variant was not written, and the current guard stays.
Unscored observations: all 4 real findings sit after a mid-sentence
`because`, `where` or `unless` clause; 3 of the 4 not real open the
sentence with `until`, `when` or `while`; the fourth opens "Therefore,
when", which the variant as described would wrongly keep.

### Phase 4: the corpus reruns

**Runs.** The TF-016 tables were copied with checksum files to
`private/specs-tf018/`, `private/arxiv/bodies-tf018/` and
`private/llm-specs-tf018/`. `spec_baseline.py` and `llm_specs.py` pin
572d579f6330 and the 2026-11-29 reports, dated a day on because the
TF-016 reports hold 2026-11-28. Each ran at nice 19 on one thread at
5c20e24:

| run | load average at start | time |
|---|---|---|
| arXiv full (`--seed 8008`) | 0.89 | 7,671 s |
| spec baseline | 25.24 (other jobs) | 1,807 s |
| LLM corpus | 25.30 (other jobs) | 213 s |

The arXiv run ended before midnight, so its report says it was
generated on 2026-11-28. `eval/jsoncheck.py` gives MATCH on the three
reports (1,015, 164 and 65 rows); each lost only its
`as_parenthetical` rows, removed in TF-017. The LLM report's pin
checks give 42 of 42 and 47 of 47.

**H4 holds.** Each document was masked with the old and the new
masker; a changed count is put down to the masker when the masked
text differs.

| corpus | words before / after | documents masked differently | rows changed |
|---|---|---|---|
| pool (602) | 1,816,818 / 1,812,901 | 55 | `tricolon` 4,569 to 4,563 (4 documents), `af_rather_than` 477 to 476 (1) |
| author's files (36) | 80,788 / 79,702 | 17 | `abstract_adverb`, `cc_negated_apposition`, `tricolon` down 1, `participial_tail` up 1, one file |
| arXiv bodies (1,556) | 9,103,248 / 9,102,993 | 27 | `tricolon` 35,218 to 35,220 (2), `participial_tail` 24,421 to 24,420 (1) |
| LLM corpus (70) | 140,849 / 140,384 | 17 | none |

Every changed document is one the masker changed. The pool findings
lost are all inside code: ABNF `;` comments, an ASN.1 `--` comment, a
JavaScript comment and a figure legend. The ones gained come from
sentence breaks moved next to newly blanked lines. In the LLM corpus
the masker blanks 115 lines, mostly hardware code comments and
register assignments.

**The zero form** is unchanged in count:

| row | TF-016 | TF-018 |
|---|---|---|
| pool findings | 32 | 32 |
| LLM findings | 37 | 37 |
| LR over the pool | 14.28 (7.41 to 27.86) | 14.32 (7.43 to 27.90) |
| load 0 to 1: LR | 16.52 (8.66 to 34.49) | 16.55 (8.67 to 34.59) |
| load 0 to 1: arXiv ratio | 3.16 (1.75 to 5.90) | 3.16 (1.75 to 5.90) |
| load 2 or more: LLM, pool | 10, 7 (too few) | 10, 7 (too few) |
| load 2 or more: arXiv ratio | 1.65 (0.85 to 3.14) | 1.65 (0.85 to 3.14) |

The LR moved only with the LLM corpus's word count. The zero to
`that` ratios are identical: pool 1.03 (0.56 to 1.77), arXiv pre 0.37,
arXiv post 1.36, post over pre 3.73 (2.19 to 6.16), LLM too few.

**Proposed levels.** No level was changed. Set C gives every banded
row its TF-016 band. Two rows differ from their current level, as in
TF-016: `OBJECT_RELATIVE` (low, set C high) and `PARTICIPIAL_TAIL`
(high, set C low).

### Phase 5: records

The README's known limits give the code masker's line kinds, its
costs and `--no-code-mask`; `make` reports the same 20 findings as
before the edit. The `OBJECT_RELATIVE` passage was left as it is: the
guard did not change, and its "about 14 times" still holds at 14.32.
Debt rows 1 to 4 moved to `planning/CLOSED_TECH_DEBT.md`. The
glossary has five new terms.

**Verdict.** H1, H2, H4 and H5 hold. H3 could not be tested: the
fresh held-out set has 4 real findings. The masking change moved no
object relative count in any corpus, so the TF-017 levels stand on
the same evidence.

## 26. TF-019 results (2026-11-29)

Step 21: density with a null model (5.4). ticfinder started at 5c20e24
(sha256 572d579f6330); every measurement below was made there. Phase 3
added `--density` (ec8fbdc, sha256 b52f0200c5c9); no detector, phrase
list entry, pattern name, level or fingerprint changed. The report is
`eval/density-2026-11-29.md` and `.json` (`jsoncheck.py` MATCH, 162
rows). Paragraph tables are under `private/density/` with a checksum
file; label rows and sentences are under `private/tf019/`.

### The cut

Fixed before any label was read. A paragraph is a maximal run of lines
of the ticfinder-masked text that each hold a word character; words
are `is_alpha` tokens, as ticfinder counts them, and a finding belongs
to the paragraph holding its start offset. A paragraph of w words with
k findings of construction c is dense for c when k is 2 or more and
P(X >= k) <= 0.01 for X ~ Poisson(r * w / 1000), with r the pool's
equal-weight rate from `eval/spec-baseline-2026-11-29.json` (18
constructions). Secondary readings: the same at 0.05 (`p05`); windows
of 3 consecutive paragraphs sliding by one (`window3`); and all rated
constructions together with their rates summed (`all`). Two details
the task left open were settled before the labels were read: a
document with under 3 paragraphs is one window, and a paragraph counts
as dense under a reading when it holds a finding that is dense under
that reading.

Four findings start on a line with no word character and so belong to
no paragraph (pool 1 `TRICOLON`; author's specs 1 `EM_DASH`, 2
`TRICOLON`); they are left out, as the cut says. Constructions without
a pool rate: `DISGUISE_METAPHOR` (2 in the pool), `NEG_ESCALATION` (5,
and 1 in the LLM corpus) and `TRAILING_LIGHT_VERB` (5, and 1 labelled
blog finding).

### Phase 1: the script and the human null

**Preconditions.** `make regress` passed and ticfinder matched its pin.
The before set, waived findings shown: README 24, `notes/` 49, blogs
1,175. Harvest on a migrated copy of `$PACINO/waivers` (19 rekeyed):
132 accepted, 54 rewritten, 300 deleted, 8 open.

**Selftest.** 47 synthetic rows, written first; all 47 failed against
stubs, then passed. It runs in `make regress`.

**Runs.** At nice 19 on one thread, one after another:

| corpus | load at start | time | documents | paragraphs | words |
|---|---|---|---|---|---|
| spec pool | 25.82 (other jobs) | 1,793 s | 602 | 52,031 | 1,812,901 |
| author's specs | 6.31 | 64 s | 36 | 4,216 | 79,702 |
| LLM corpus | 3.75 | 115 s | 70 | 3,489 | 140,384 |

Words match TF-018, the paragraph words sum to ticfinder's count in
every document, and every document's construction counts match the
TF-018 per-document tables.

**H2 holds.** Paragraphs with a dense construction (%), bootstrap over
documents:

| corpus | primary | p05 | window3 | all |
|---|---|---|---|---|
| spec pool | 0.81 (0.69 to 0.95) | 1.18 | 2.71 | 0.37 |
| author's specs | 0.66 (0.18 to 1.58) | 0.88 | 2.37 | 0.43 |
| LLM corpus | 1.92 (1.31 to 2.61) | 3.50 | 7.71 | 1.09 |

Both human corpora are under 2%, and the LLM corpus is above 2 times
the pool (1.63%), though its interval reaches 1.31. RISC-V alone is at
2.74%, and the window reading is above 2% in every human corpus; both
are outside the decision. `TRICOLON` separates best (pool 0.20%, LLM
0.95% of paragraphs), then `CORRECTIVE_CONTRAST` (0.02%, 0.46%). Half
of human `EM_DASH` findings sit in a dense paragraph: dashes cluster in
human writing too.

### Phase 2: the blog test

Each harvested blog was analysed at its first commit (read with `git
show`) and at its current version. Removed findings were matched to
the draft by fingerprint; all 354 were found. Of the 132 accepted
findings, 107 are not in the draft, since their sentence changed after
it, and are left out with the 8 open ones. That leaves 379, of which 1
has no rate.

**H1 holds, on a thin base.** rewritten / deleted / accepted, measured
in the draft, bootstrap over draft paragraphs:

| reading | dense | prec* | not dense | prec* | difference |
|---|---|---|---|---|---|
| primary | 15 / 38 / 0 | 1.00 | 39 / 261 / 25 | 0.61 | 0.39 (0.25 to 0.53) |
| p05 | 19 / 69 / 5 | 0.79 | 35 / 230 / 20 | 0.64 | 0.16 (-0.11 to 0.39) |
| window3 | 21 / 87 / 5 | 0.81 | 33 / 212 / 20 | 0.62 | 0.19 (-0.05 to 0.41) |
| all | 14 / 19 / 1 | 0.93 | 40 / 280 / 24 | 0.62 | 0.31 (0.05 to 0.48) |

The removed share is 1.00 against 0.92 (difference 0.08, 0.05 to
0.11). `TRICOLON` and `ALTERNATIVE_FRAMING` are the two constructions
with 10 or more rewritten findings. Neither has 10 on the dense side,
so both are too few.
The dense side has no accepted finding, so its prec* sits at the top
of the scale.

A sensitivity check outside the cut placed each left-out accepted
finding at the draft finding of the same construction with the most
similar sentence, at 0.6 or more. 27 could be placed, 2 of them in a
dense paragraph; with them prec* is 0.88 dense and 0.44 not dense. The
other 80 have no similar draft finding and were most likely written in
editing. About 10 accepted findings on the dense side would remove the
difference.

**H3 holds.** 4.22% of draft paragraphs (24 of 569) have a dense
construction, against 0.74% of final ones (4 of 544); the share fell in
6 of 7 blogs, and `bpu_18` went from 0 to 1. The secondary readings
agree.

**Register mismatch.** Blog draft rates over the pool rate:
`OBJECT_RELATIVE` 6.67, `ALTERNATIVE_FRAMING` 5.64, `EM_DASH` 4.82,
`GAPPED_ANTITHESIS` 4.47, `BORROWED_RIGOUR` 2.53, `CORRECTIVE_CONTRAST`
2.36, `TRICOLON` 2.21; `ABSTRACT_ADVERB` and `LLM_DICTION` run below
it. A blog paragraph is then more often dense than the 1% level
suggests, and the test cannot tell register from LLM drafting.

### Phase 3: `--density`

`tools/ticfinder-density-rates.json` holds the 18 pool rates with their
source and date, written by `eval/density.py rates`; ticfinder reads it
only with the flag. With `--density`, a finding in a dense paragraph is
marked `dense`. Each file's report ends with a tic load section: the
number of dense paragraphs, then up to 5 paragraphs by findings over
expected. `--json` adds `density` fields and a `paragraphs` list. The
HTML report gains a heat strip and outlines the dense findings. Density counts waived
findings too. 13 `cli` rows were written first; 9 failed before the
code.

**H4 holds.** Without the flag, the JSON, text and HTML output on
README, `notes/` and the 33 blogs are byte-identical to the before set
(HTML compared with the committed ticfinder). With it, findings, order,
fingerprints, levels, stats and waiver states are the same once the
density fields and sections are removed; the only other change is a
marked line's text, cut 6 characters earlier to fit the width. Harvest
is byte-identical. On the 7 final blogs ticfinder and `density.py`
find the same dense paragraphs. With the flag, 194 of 1,175 blog
findings and 82 of 2,463 blog paragraphs are dense.

### Phase 4: records

The README has a Density section and a known-limits bullet for the
register; `make` reports the same 20 findings as before the edit. Two
debt rows were opened (5 and 6). The glossary has new terms.

**Verdict.** H1 to H4 hold. H1 rests on 25 accepted findings measured
in the draft and should be rechecked on fresh blog labels (debt row 5).

## 27. TF-020 results (2026-11-30)

Step 22: subtree mining (5.5). ticfinder stayed at ec8fbdc (sha256
b52f0200c5c9) throughout; no detector, phrase list entry, pattern
name, level or fingerprint changed. The report is
`eval/mine-2026-11-30.md` and `.json` (`jsoncheck.py` MATCH, 315
rows, new kind `mine`). Subtree tables, the frozen candidate list and
a checksum file are under `private/mine/`; the review list with
example sentences is `private/tf020/review.md`.

### The miner

Fixed in the task file before any rank was seen, and not changed
after. A node is `dep:POS`, and a closed-class word (determiner,
preposition, auxiliary, pronoun, conjunction, subordinator, particle,
punctuation) adds its lemma: `det:DET:every`. A subtree is 2 to 4
words of one sentence with one root and every other word's head
inside it. Each child is marked `<` or `>` for before or after its
head, and children are sorted, so one shape gives one string:
`ROOT:VERB(>dobj:PRON:it, >punct:PUNCT:.)`. The abstract reading drops
every lemma and is reported next to the primary one without deciding
anything.

Each corpus is split in two by a seeded hash of the document id (seed
20020; the pool within each source). A candidate needs 20 or more
occurrences in 8 or more LLM discovery documents and an LLM rate above
the pool's equal-weight rate on the discovery halves. Candidates are
ranked by G2 and walked from the top; one whose LLM occurrences share
their root word with a higher representative's in 80% or more of
cases is folded into it. The top 200 representatives per reading were
written to `private/mine/candidates.json` before any held-out or arXiv
number was computed.

Three details the task left open: a candidate can be folded only into a
representative ranked above it; a finding
"contains" an occurrence when every word of it is inside the finding
span; and a construction with no pattern name (`BORROWED_RIGOUR`,
`LLM_DICTION`) counts as its own pattern for recovery.

### Runs

Each ran at nice 19 on one thread, one after another.

| corpus | documents | words | load at start | time |
|---|---|---|---|---|
| spec pool | 602 | 1,812,901 | 3.39 | 1,154 s |
| author's specs | 36 | 79,702 | 1.11 | 46 s |
| LLM corpus | 70 | 140,384 | 1.83 | 204 s |
| arXiv bodies | 1,556 | 8,804,190 | 0.29 | 4,632 s |

Sizes match TF-018. The arXiv figure is bodies only; TF-018's
9,102,993 includes 298,803 abstract words, and the body words agree
paper by paper. In the LLM corpus ticfinder's word count equals the
miner's in every document, and its finding counts match the
2026-11-29 LR report (37 `zero_object_relative`). Of 2,851 subtrees
with enough LLM discovery support, 2,210 have a ratio above 1
(abstract reading: 2,932 of 4,020). Reaching 200 representatives took
the top 817 (1,370), with 617 (1,170) folded.

### Outcomes

| hypothesis | primary | abstract |
|---|---|---|
| H1: top 100 recovers `zero_object_relative` | fails (0) | fails (0) |
| H1 secondary: `cc_negated_apposition` | not found | not found |
| H1 secondary: `cc_parallel_sibling` | not found | found, rank 100 |
| H2: top 50 with held-out lower end above 1 | holds, 49 of 50 | 44 of 50 |
| H3: replicated top 50 that rose in arXiv | holds, 37 of 49 | 32 of 44 |
| H4: replicated top 50 not domain | holds, 37 of 49 | 29 of 44 |

**H1 fails, and the reason is structural.** The zero form's core
shape, a relative-clause verb with a noun subject before it
(`relcl:VERB(<nsubj:NOUN)`), has LLM support and a ratio of 2.40 but
ranks 648, and only 6% of its occurrences are zero-form findings: it
also matches every object relative introduced by `that` or `which`.
The zero form is defined by the missing relative word, and a subtree
lists only words that are present. That shape contains 38% of the
pattern's findings, but only 6% of its own occurrences meet one. The
subtrees containing more of the findings are generic, such as a subject
noun with a determiner (49% in the abstract reading), and almost none
of their occurrences meet a finding. Of the ten patterns with 20 or
more LLM findings, only `af_rather_than` (rank 153, primary) and
`cc_parallel_sibling` (rank 100, abstract) are recovered by any of
the 200 representatives. So the recovery check does fire. A likely
reason the others are missed, not measured here, is that they span more
than 4 words or depend on word order and meaning that a dependency
shape does not record.

**H2 to H4 hold.** The top of the ranking is mostly register and
layout: noun-headed fragments ending in a full stop, a semicolon before
the main verb, possessive `'s`, `per`, `at`, `every`, `no`, and
appositions set off by commas. None overlaps a current ticfinder
pattern by more than 10% of its occurrences. Of the 12 replicated
candidates that did not rise in arXiv, several are plain `X is Y`
sentences that fell there and that the author also uses often. Some
very common shapes pass H3 with small effects (a verb then a full
stop rose 1.04, 1.02 to 1.06, on 180,000 occurrences), so the size of
a rise matters as much as its interval.

### Review and the user's choice

`private/tf020/review.md` lists the 49 replicated top-50 candidates
with a plain reading, their ratios, the ticfinder pattern each
overlaps most, and 5 seeded example sentences from the LLM corpus. The
user chose four groups to name and take further:

- **Semicolon clause joins** (ranks 2, 23): two clauses joined by a
  semicolon with no linking word. Held-out 8.06 and 10.34; arXiv 2.58
  and 2.17.
- **`every` and `no` quantifiers** (ranks 11, 26, 27, 28) on a subject
  or object. Held-out 6.24 to 11.74; arXiv 1.31 to 1.93; the author's
  rate for `every` on a subject is 0.
- **A closing `verb it.`** (rank 25, held-out 16.82, arXiv 1.68) and
  **`its` on a subject noun** (rank 42, held-out 7.61, arXiv 2.13).
- **Stacked clauses** (ranks 3, 32, 39, 41, 50): a clause that the
  parser hangs as a complement of the next one, with no linking word,
  and a colon in mid-sentence before the full stop. Held-out 4.02 to
  6.15; arXiv 1.24 to 2.02.

No detector was written. The noun-headed fragments, timing
prepositions, appositions and number phrases were left as register or
domain.

**Verdict.** H1 fails; H2, H3 and H4 hold. The miner finds pieces of
grammar that the LLM corpus overuses and that rose in published
papers, but it cannot find a construction defined by an absent word.

## 28. TF-021 results (2026-11-30)

Step 23: three of the four TF-020 groups built as constructions.
ticfinder started at 0564ce9 (sha256 b52f0200c5c9). Phase 1 added the
detectors at `low` (b62f8c5, sha256 d35bdf75e9fe); phase 3 set the
levels (sha256 94304bee9367). The fingerprint function did not change,
so no waiver migrates. The corpus reports are
`eval/spec-baseline-2026-11-30`, `eval/llm-lr-2026-11-30` and
`eval/arxiv-bodies-full-2026-11-30`, each `.md` and `.json`. Reading
labels and scripts are under `private/tf021/`.

### The detectors

| construction | pattern | matches | mined shape (TF-020 rank) |
|---|---|---|---|
| `SEMICOLON_JOIN` | `semicolon_join` | a semicolon whose head is the main verb after it, with a subject on each side | 2, 23 |
| `ABSOLUTE_QUANTIFIER` | `every_subject` | `every` on a subject noun | 27 |
| | `every_object` | `every` on the object of a preposition | 11 |
| | `no_subject` | `no` on a subject noun | 28 |
| | `no_object` | `no` on a direct object | 26 |
| `PRONOUN_REFERENCE` | `closing_it` | a sentence that ends `verb it.`, with `it` the main verb's object | 25 |
| | `its_subject` | `its` on a subject noun | 42 |

Each pattern matches only the mined shape: `every` on a direct object,
`no` after a preposition and passive subjects are left out. Fixed
pairs (`every time`, `no longer`, `no matter`, `no one`, `no doubt`)
and `every other` are skipped. `semicolon_join` skips a second clause
that opens with a linking word or phrase (`so`, `but`, `however`,
`in fact`, `as a result` and others), holds a linking adverb before its
verb, or follows a fragment. Test rows came first: 46 positive and 50
negative pattern rows, 3 inline-code rows and the registry entries
failed 48 checks before the code was written. Each guard added in
phase 1 has its own rows (14 negative, 4 positive controls).

The blogs, README and `notes/` keep every existing finding unchanged
in every field, and the 494 harvest labels of existing constructions
are byte-identical.

### H1: the detectors find what was mined

Every LLM-corpus finding should contain a mined occurrence (every
word of it inside the finding span), at 80% or more per pattern.

| pattern | findings containing an occurrence | occurrences inside a finding |
|---|---|---|
| `semicolon_join` | 582 of 583 | 73% |
| `every_subject` | 93 of 93 | 88% |
| `every_object` | 170 of 170 | 96% |
| `no_subject` | 147 of 147 | 100% |
| `no_object` | 285 of 285 | 100% |
| `closing_it` | 48 of 48 | 32% |
| `its_subject` | 126 of 126 | 92% |

H1 holds for all seven. The second column is reported only. It is
low for `closing_it` because the mined shape also matches `verb it`
with more words after `it`, and for `semicolon_join` because its
guards drop semicolons after fragments and before linking words.

### H5: a finding has the shape its pattern names

Seed 21021, 20 findings per pattern from each side, read on the
console. Real findings out of 20 (all 20 pool `closing_it` findings
were read):

| pattern | pool | LLM |
|---|---|---|
| `semicolon_join` | 12 | 16 |
| `every_subject` | 20 | 17 |
| `every_object` | 18 | 20 |
| `no_subject` | 18 | 19 |
| `no_object` | 20 | 19 |
| `closing_it` | 19 | 20 |
| `its_subject` | 19 | 17 |

Four patterns hold as built. Three fell short and got guards. The
guards were scored on a fresh draw (seed 21022, the first draw left
out) against unguarded findings:

| pattern | guard | real kept | not real dropped |
|---|---|---|---|
| `semicolon_join` | left side must be a clause; no linking word or adverb in the second clause | 29 of 31 (pool 16 of 16, LLM 13 of 15) | 4 of 9 |
| `every_subject` | no noun inside an open quotation; no subject after its own verb | 38 of 38 | 0 of 2 |
| `its_subject` | no `its` right after a verb that usually takes an object; no `whatever its` | 38 of 38 | 1 of 2 |

All three keep 90% or more of the real findings over the whole draw,
so all three stay. `semicolon_join` keeps 13 of 15 (87%) on the LLM
side alone. After the guards its reading is about 16 of 18 real in the
pool and 13 of 16 in the LLM corpus, short of 18 of 20. What still
fails is a `though` inside a clause, numbered series written as
clauses, and lists in brackets.

### H4: the author rewrote these findings

| | rewritten | deleted | accepted | open | prec* |
|---|---|---|---|---|---|
| new constructions | 13 | 135 | 0 | 124 | 1.00 |
| existing constructions | 54 | 300 | 132 | 8 | 0.29 |

Per construction (rewritten, deleted, accepted, open):
`ABSOLUTE_QUANTIFIER` 11, 94, 0, 73; `PRONOUN_REFERENCE` 0, 18, 0, 22;
`SEMICOLON_JOIN` 2, 23, 0, 29.

H4 cannot be tested, and the user chose to record it so. A finding
counts as accepted when it is present and waived, and every waiver was
written before these constructions existed, so prec* is 1.00 by
construction. The editor also never saw these findings, so a rewrite
was not a response to one. Counting open findings as kept gives 0.09
for the new constructions against 0.28 for the existing ones, a
figure reported that decides nothing. The test needs blogs edited with the
new constructions reported, which is step 12's labelling.

### Runs

The TF-018 tables were copied with checksum files to
`private/specs-tf021/`, `private/arxiv/bodies-tf021/` and
`private/llm-specs-tf021/`. `spec_baseline.py` and `llm_specs.py` pin
d35bdf75e9fe and the 2026-11-30 reports. Each ran at nice 19 on one
thread at b62f8c5:

| run | load average at start | time | peak memory |
|---|---|---|---|
| arXiv full (`--seed 8008`) | 17.11 | 10,363 s | 3.0 GB |
| spec baseline | 24.91 | 2,110 s | 4.9 GB |
| LLM corpus | 25.25 | 150 s | 0.9 GB |

No word count and no existing construction's count changed in any
document of the four corpora. Every TF-018 row of the spec and arXiv
reports is present and unchanged (164 and 1,015). The added rows are
the new constructions' (30 and 90). In the LLM report the raw LRs are
unchanged, and the shrunk LR moved on 14 rows because the prior is
now fitted over 22 rows (tau2 1.381 to 1.748). `jsoncheck.py` gives
MATCH on the three reports (194, 1,105 and 93 rows); the pin checks
give 52 of 52 and 57 of 57.

### H2: the overuse holds on held-out documents

The LLM report has a new held-out table: the LLM held-out half (35
files) over the equal-weight rate of the five pool sources' held-out
halves (299 documents), split by `mine.split_of()` (seed 20020),
bootstrap over documents (seed 20020, 2,000 draws).

| row | LLM n | pool n | held-out LR (95% CI) | set C | whole-corpus LR |
|---|---|---|---|---|---|
| `SEMICOLON_JOIN` | 314 | 485 | 10.07 (8.15 to 12.68) | high | 10.03 |
| `ABSOLUTE_QUANTIFIER` | 360 | 641 | 7.75 (6.10 to 9.96) | high | 7.82 |
| `every_subject` | 39 | 47 | 11.31 (6.79 to 19.44) | high | 11.10 |
| `every_object` | 81 | 133 | 6.42 (4.28 to 8.85) | high | 7.72 |
| `no_subject` | 74 | 117 | 9.31 (6.20 to 14.86) | high | 9.50 |
| `no_object` | 166 | 344 | 7.41 (5.41 to 10.65) | high | 6.63 |
| `PRONOUN_REFERENCE` | 95 | 144 | 9.93 (6.19 to 15.68) | high | 9.63 |
| `closing_it` | 23 | 9 | too few | - | 43.68 |
| `its_subject` | 72 | 135 | 8.00 (4.68 to 13.10) | high | 7.42 |

H2 holds: all six patterns with 20 findings on both held-out sides
have a lower end above 1. `closing_it`'s whole-corpus LR rests on 20
pool findings. Against the author's specs, only rows with 20 or more
findings there have an LR: `ABSOLUTE_QUANTIFIER` 11.61 (7.68 to
30.24) and `no_object` 7.35 (4.71 to 16.45).

### H3: the patterns rose in arXiv

| pattern | pre n | post n | post over pre (95% CI) |
|---|---|---|---|
| `semicolon_join` | 1,127 | 2,646 | 3.05 (2.49 to 3.74) |
| `its_subject` | 832 | 1,397 | 2.18 (1.91 to 2.48) |
| `every_subject` | 305 | 451 | 1.92 (1.47 to 2.48) |
| `no_subject` | 343 | 437 | 1.66 (1.33 to 2.04) |
| `no_object` | 613 | 690 | 1.46 (1.23 to 1.73) |
| `every_object` | 982 | 992 | 1.31 (1.07 to 1.59) |
| `closing_it` | 10 | 22 | too few |

H3 holds: 6 of 6 qualifying patterns have a lower end above 1.

### Levels

Set C gives `high` to every row with a held-out LR. The user set
`SEMICOLON_JOIN`, `ABSOLUTE_QUANTIFIER` and `PRONOUN_REFERENCE` to
`high`, with every pattern at `high` except `closing_it`, which
reports at `low`. A `tests.py` row checks each pattern's level. The
change moves no finding and no label other than its confidence: the
harvest labels differ only in the confidence of 268 new-construction
labels. prec* at `high` goes from 0.333 (11 rewritten, 22 accepted) to
0.522 (24, 22), because the new findings have no accepted labels.
The 2026-11-30 tables were written at d35bdf75e9fe, so a rebuild of
those reports at the new sha256 needs the next rerun, as after TF-017.

### Docs

In README and `notes/`, nine semicolon joins with an unstated
contrast or pointer were rewritten. One rewrite made a new `TRICOLON`
and was changed to a full stop. "Three constructions have no pool
rate" became "Six". What is left is 16 findings in README and 21 in
`notes/`: literal quantifiers ("every finding", "no gap"), `its` with
a clear referent, quoted examples, the user's own words quoted in
`tf_002_summary.md`, and two semicolon joins that carry a linking word
or list two parallel facts. No waiver was added.

**Verdict.** H1, H2, H3 and H5 hold, H5 after guards and with
`semicolon_join` short on the LLM side. H4 cannot be tested until
the blogs are edited with these constructions reported. The mined
groups keep their signal as detectors: each overuse replicates on
documents the miner never ranked and rose in published papers.
Stacked clauses are left for a later task.

## 29. TF-022 results (2026-12-03)

Step 26: the C6 rows on the TF-021 held-out halves. No detector,
pattern, level, waiver or table changed, and nothing was rerun. The
report is `eval/llm-lr-2026-12-03`, `.md` and `.json`.

### Tables

`llm_specs.py analyse` reads the pool at the current ticfinder sha256
(94304bee9367). Every pinned table holds d35bdf75e9fe rows, so it
could not run. A pool rerun was out of scope. The user chose a
`--table-sha SHA` option for `llm_specs.py analyse`, as in
`spec_baseline.py`: with `--report-only` it reads the pool, the
author's specs, the arXiv bodies and the LLM corpus at that sha256.
The two versions differ only in levels, which move no count. The
report's setup table says its counts come from the d35bdf75e9fe tables.

The live TF-021 tables had no checksum files (the `*-tf021` files
cover the TF-018 snapshots, and all verify). They were checked through
the pin checks (52 of 52 pool rows, 57 of 57 arXiv rows) and the
sha256 field of each row. `private/tables-tf022.sha256sums.txt` now
covers them. `make regress` passed before any change.

**Whole-corpus check.** The nine whole-corpus rows of the three
patterns are byte-identical to `eval/llm-lr-2026-11-30.md`. The only
other changes in the report are the date, the setup row, the new
sections and the "current level" column of the band table, which now
shows the levels set in TF-021 phase 3. `jsoncheck.py` gives MATCH on
the new report (102 rows) and still on the 2026-11-30 report (93).

### H1 and H2

Held-out halves: 35 LLM files and 299 pool documents, bootstrap seed
20020, 2,000 draws, 20 findings on both sides for an LR.

| pattern | held-out n (LLM / pool) | held-out LR (95% CI) | whole-corpus n | whole-corpus LR (95% CI) |
|---|---|---|---|---|
| `cc_negated_apposition` | 107 / 71 | 16.58 (10.99 to 24.91) | 213 / 132 | 19.57 (14.68 to 26.18) |
| `zero_object_relative` | 24 / 21 | 14.22 (5.88 to 34.37) | 37 / 32 | 14.32 (7.43 to 27.90) |
| `cc_parallel_sibling` | 21 / 25 | 6.66 (3.39 to 13.94) | 41 / 37 | 9.84 (5.78 to 17.05) |

H1 holds: `cc_negated_apposition` has a lower end above 1 and its
held-out LR lies inside the whole-corpus interval. H2 holds for both
other patterns. The roadmap expected them to fall under the cut; the
split does not halve the findings evenly, and each cleared 20 by one
to five findings, so their intervals are wide. The two corrective
contrast rows carry the precision flag (pool findings read 49% real),
so their LRs are biased low. Both held-out LRs sit below the
whole-corpus ones. Context rows: `CORRECTIVE_CONTRAST` 5.80 (4.26 to
7.89), `OBJECT_RELATIVE` 8.08 (3.66 to 15.13), `TRICOLON` 1.89 (1.65
to 2.13). The new report section also lists the whole-corpus LR beside
each held-out LR.

### Development overlap

| set | patterns | in held-out documents | outside the split |
|---|---|---|---|
| TF-016 development (guard design) | `zero_object_relative` | pool 10 of 20 findings (9 of 19 documents: PEPs 5, IETF 3, Rust 2); LLM none in the set | arXiv 40, blogs 20 |
| TF-009 pool reading (precision) | `cc_negated_apposition`, `cc_parallel_sibling` | 3 of 8 and 1 of 2 | none |
| TF-018 variant draw (no code written) | `zero_object_relative` | pool 2 of 3 candidates; the 1 LLM candidate is in the discovery half | arXiv, blogs |

The TF-012 LLM sanity reading recorded counts only, with no document
ids. Half of the zero form's guard-design pool findings sit in
held-out documents, so its held-out pool side is not fully independent
of that design. The TF-016 guards raised its whole-corpus LR from 8.70
to 14.28 by removing more pool findings than LLM findings.

**Verdict.** H1 and H2 hold. The three headline overuse figures keep
their signal on the held-out halves, with the zero form's pool side
partly overlapping its guard-design documents.

## 30. TF-023 results (2026-12-03)

Step 27: figures for the article. ticfinder stayed at d0318ac
(sha256 94304bee9367); no detector, pattern, level, fingerprint,
waiver or report changed. matplotlib 3.10.7 is a new dependency of
`eval/figures.py` only. `make regress` passed before and after, and
now runs `python3 eval/figures.py selftest` (22 rows).

### The figures

Each figure is 3.5 inches wide and has no title. It is written to
`images/paper/` as `.svg`, `.png` (300 dpi) and `.pdf`, with a `.json`
of its plotted values and their sources. `images/paper/README.md`
holds the proposed captions.

| figure | shows | article | source |
|---|---|---|---|
| F1 | LR and interval of the 13 Table 1 rows, log scale, cuts at 1 and 3, flags by marker | 5.1 | `llm-lr-2026-12-03` |
| F2 | whole-corpus and held-out LRs of the 3 C6 patterns and the 6 mined patterns | 5.1, 8.3 | `llm-lr-2026-12-03` |
| F3 | arXiv ratios in abstracts and bodies, the 10 rows of "Abstract against body" | 5.2 | `arxiv-bodies-full-2026-11-30` |
| F4 | LR against arXiv change for the Table 1 rows, both log scales | 5.2 | `llm-lr-2026-12-03` |
| F5 | density heat strip of one blog, draft and published | 8.1 | two new ticfinder runs |
| F6 | held-out ratio and arXiv change of the top 50 mined subtrees, the four chosen groups marked | 8.2 | `mine-2026-11-30` |

F5 uses `BLOG_bpu_14_directed_validation.md`, whose dense paragraph
count fell most of the seven harvested blogs: 10 of 83 paragraphs in
the first commit (07b7d13) and 1 of 95 in the published version
(`pacino` HEAD 1c9f772). The runs (`--density --json --no-waivers`,
`en_core_web_md`) are under `private/tf023/` and give the same counts
as `eval/density-2026-11-29.json`. The draft's dense paragraphs are 4
for `ALTERNATIVE_FRAMING` and 6 for `EM_DASH`. The published version's
one dense paragraph is for `OBJECT_RELATIVE`. Cells are shaded by tic load, capped at 6.

Three source choices. `SEMICOLON_JOIN` has one pattern, so the report
leaves `semicolon_join` out of "LRs: pattern", and F2 takes its
whole-corpus LR from the construction row. The mine report has no
plain reading of each subtree (the readings are in the uncommitted
`private/tf020/review.md`), so F6 labels rows by subtree string. The
report prints arXiv ratios only for replicated candidates, so F6 has
no arXiv point for rank 36.

### H1: plotted values match their reports

Holds. `figures.py check` re-reads each value from its source row and
compares the two as the report prints them: 2 decimals, and counts,
flags and yes or no exactly. It also renders the source row as
`eval/jsoncheck.py` does and confirms it is a row of the markdown
report holding that value. All six figures give MATCH, 1,211 values
in all. F4's arXiv values are also compared with the all-section rows
of `arxiv-bodies-full-2026-11-30`, and F5's counts with the density
report. A plotted value edited by hand (3.91 for 3.89) was caught.

### H2: grayscale and single-column width

Holds after four fixes. The script measures every text at 7 pt or
more and every saved figure at 3.5 inches. The figures use black and
grays only. Marker shape, solid or dashed lines, bold with an
asterisk, outlines and gray bands carry every distinction. The
grayscale copies were read at full size and at print size. Fixed
before review: the `med` and `high` labels of F1 overlapped, the F2
legend sat on data, F4 labels collided at the left edge, and the F6
subtree strings took three quarters of the width in DejaVu Sans Mono.
F6 labels are set in a narrow face, and its axes were widened for a
held-out interval reaching 218.

### PDF output

Added at the user's request after the first review. The PDFs embed
TrueType fonts (`pdf.fonttype` 42) and carry no creation date, and two
draws give byte-identical files. On the first draw, F6 set its labels
in Latin Modern Mono Light Cond. That is a CFF font, and it was
embedded under a TrueType label that `pdffonts` reports as a mismatch.
No narrow monospaced TrueType font is installed: DejaVu Sans Mono,
Liberation Mono and Noto Sans Mono need 2.41 inches for the longest
subtree string. F6 labels moved to Liberation Sans Narrow (1.71
inches), which is TrueType and not monospaced. All six PDFs now embed
only TrueType fonts.

### Notes

ticfinder on `images/paper/README.md` reads the root README's waiver
file, which has the same base name, and lists its entries as stale.
No waiver file was written. The captions were checked with
`--no-waivers`. The 13 findings left there are literal lists, one
comparison of two measured ratios, and universal claims checked
against the data.

**Verdict.** H1 and H2 hold. The figures are ready to place. None is
in the article yet.

## 31. TF-024 results (2026-12-03)

Step 28: figure fixups. ticfinder stayed at sha256 94304bee9367; no
detector, pattern, level, fingerprint, waiver or report changed.
`eval/figures.py` went from sha256 360c94e717b7 to 5c9964b226d2.
`make regress` passed before and after, and `figures.py selftest` now
has 39 rows (22 before).

### The labelling rule

The rule is a short list at the top of `images/paper/README.md`,
written before any figure changed:

- Construction ids in upper case and pattern names in lower case, both
  in monospace and spelled as the report key.
- In a figure with both kinds of row, filled markers for constructions
  and open markers for patterns, with a legend entry for each. A
  pattern's label has a second line that names its construction by id:
  `in CORRECTIVE_CONTRAST`.
- Axis titles from the article's table headers: "LR (95% CI)",
  "Held-out LR (95% CI)" and "arXiv change (95% CI)".
- Legend entries in the article's words.
- The four group names exactly as the user fixed them.

The parent is named by id. A one-line label such as
`cc_negated_apposition (CORRECTIVE_CONTRAST)` needs about 2.5 inches at
7 pt in DejaVu Sans Mono and leaves too little room for the plot. The id
on its own line is about 1.3 inches, the same width as the longest
pattern name. The id also tells `TRICOLON` from `tricolon`, which a
plain name could not.

### The figures

| figure | change |
|---|---|
| F1 | fill for construction or pattern, shape for the flag; parent line on the 4 pattern rows; axis "LR (95% CI)"; taller (3.6 in) |
| F2 | parent line on all 9 rows; axis "LR (95% CI)"; legend on a white ground so the cut lines do not cross it |
| F3 | squares for abstracts and circles for bodies, fill for construction or pattern; `tricolon` labelled `in TRICOLON`; axis "arXiv change (95% CI)" |
| F4 | markers and legend as in F1; two-line pattern labels, with five labels moved and the LR axis raised to 60 so no labels collide |
| F5 | drawing unchanged (byte-identical files); new caption |
| F6 | 13 rows in four groups with a header each; held-out panel titled "Held-out LR (95% CI)"; axes narrowed to the data |

In F1 and F4 the marker shape still carries the flag, so fill was free
for the construction and pattern difference. In F3 shape had carried
abstracts and bodies by fill and shape together. Shape alone now carries
that, and fill carries the kind of row.

F6 rows are in group order (semicolon clause join, "every" and "no"
quantifiers, pronoun at a clause edge, stacked clauses), then by rank.
Each pattern row reads rank and pattern, such as `27 every_subject`.
The mapping comes from the detector docstrings in `tools/ticfinder.py`,
which cite each TF-020 rank and subtree, and agrees with the article's
Section 8.3 table:

| ranks | pattern |
|---|---|
| 2, 23 | `semicolon_join` |
| 11 | `every_object` |
| 26 | `no_object` |
| 27 | `every_subject` |
| 28 | `no_subject` |
| 25 | `closing_it` |
| 42 | `its_subject` |

The five stacked-clause rows (ranks 3, 32, 39, 41, 50) were left for
later work in TF-021. They show the rank and a short form of the subtree: `ROOT:`
dropped, `AUX:be` written `be`, and `PUNCT:` dropped before a
punctuation mark. Rank 39 reads `VERB(>punct:., >punct::)`. All 13
rows replicate, so each has an arXiv point. F6 labels are now in DejaVu
Sans Mono, since the short forms fit where the full strings of TF-023
did not.

F5's colour bar keeps "findings over expected". Article Section 8.1
does not name that ratio. The closest phrase there is findings "in
excess of their expected count", which names a difference. The glossary calls the ratio
"tic load" (TF-019), and the article does not use that term. The new
caption says the shade is findings over the count expected at the spec
pool rate, the outline is the dense test of Section 8.1, a dark cell
need not be dense, white cells are paragraphs without findings, and
the two rows (83
and 95 paragraphs) are not aligned.

### H1: plotted values match their reports

Holds. `figures.py check` prints MATCH for all six figures, 955
values. F6 has 91 values now (347 with the top 50). The H1 code did not
change.

### H2: grayscale and single-column width

Holds. All six figures are 3.50 inches wide with no text under 7 pt. The
grayscale copies of the changed figures were read at full size and at
3.5 inches, 150 dpi. Shape, fill, solid or dashed lines, bold with an
asterisk and gray bands carry every distinction. Two draws give
byte-identical files, and all six PDFs embed only TrueType fonts. Fixed
before review: the F4 two-line labels overlapped, the F1 and F2 legends
were crossed by the cut lines, F1's stacked pattern labels were
crowded, and F6's axes still had TF-023's top-50 ranges.

### H3: labels follow the rule

Holds. `draw` now records each figure's text in its `.json`: axis
titles, legend entries, group names and one label per plotted row with
its font and marker fills. `check` compares that text with the rule
and prints MATCH or the labels that differ. All six give MATCH, 89
texts. The selftest has 17 new rows: a figure that follows the rule,
and broken copies that must be caught. The broken copies have a missing
parent line, a wrong parent, an open marker on a construction, an id
in sans or in lower case, the TF-023 axis titles ("LR, LLM corpus over
spec pool" and "held-out ratio"), an old group name, a legend entry off
the list, and missing text.

### Notes

ticfinder on `images/paper/README.md` with `--no-waivers` leaves 13
findings, as TF-023 did. They are literal lists, the list of F6's
two panels in a caption, and universal claims checked against the data.
Seven new findings from the first draft of the captions were rewritten.

**Verdict.** H1, H2 and H3 hold. The figures are ready to place. None
is in the article yet.


## 32. TF-025 results (2026-12-03)

Step 29: second figure fixups. ticfinder stayed at sha256 94304bee9367;
no detector, pattern, level, fingerprint, waiver or report changed.
`eval/figures.py` went from sha256 5c9964b226d2 to 33a7f499683b.
`make regress` passed before and after, and `figures.py selftest` has
56 rows (39 before).

### The revised labelling rule

The rule at the top of `images/paper/README.md` was revised before any
figure changed. Three changes:

- The figures do not code the report's `flag` field. Table 1 of the
  article has no flag column, and the text after it says which rows read low
  and which measure vocabulary. The flag names left the legend words.
- A figure that plots a construction leaves out a pattern that is the
  construction's only pattern or holds all but a handful of its
  findings, as Table 1 does. The test: the pattern's LLM count and
  pool count, from "LRs: pattern" and "LRs: construction" of
  `eval/llm-lr-2026-12-03.json`, are each within 1 percent of the
  construction's. A pattern with no row in "LRs: pattern" is the only
  pattern. Of the 11 pattern rows, only `tricolon` passes (805 of 806
  LLM findings, 4,563 of 4,569 pool findings). The next closest,
  `af_rather_than`, holds 94.5 percent and 51 percent. A pattern
  plotted without its construction stays, as `semicolon_join` does in
  F2 and F6.
- A mined subtree with no ticfinder pattern is labelled by its rank
  alone, under its group's header. The task first asked for the rank
  and "stacked clause". The user's second review changed it to the
  rank alone, which matches the caption and does not repeat the
  header.

### The figures

| figure | change |
|---|---|
| F1 | circles only, filled for a construction and open for a pattern; legend "construction" and "pattern" only |
| F2 | drawing unchanged (byte-identical); its `.json` records marker shapes |
| F3 | `tricolon` row left out, 9 construction rows; legend "abstracts" and "bodies" only |
| F4 | markers as in F1; every point label placed again, with leader lines for labels away from their point; legend in one row above the plot; 3.8 inches tall; axes 0.3 to 8 and 0.05 to 100 |
| F5 | unchanged |
| F6 | stacked-clause rows read the rank alone, in the same column as the other ranks; panels moved right so the group headers clear the left axis |

F1 and F4 no longer read the `flag` field at all, so `check` does not
compare it (requirement 6, first choice). F1 loses 13 values, F3 9 and
F4 13.

**F4 placement.** The user's second review found five bad placements:
the `cc_negated_apposition` label sat above the `zero_object_relative`
point, the `OBJECT_RELATIVE` bar ran through the `CORRECTIVE_CONTRAST`
label, bars cut the second lines `in CORRECTIVE_CONTRAST` and
`in ALTERNATIVE_FRAMING`, `EMPHATIC_REFLEXIVE` crossed the y axis, and
`PARTICIPIAL_TAIL` sat far from its point. The H2 check could not see
any of these. `draw` now runs `f4_clashes`, which measures each label
box against each interval bar, marker, other label, leader line, the
legend and the axes, and each leader line against bars and markers.
It prints the clashes it finds, and finds none.

An automatic search over label positions was tried first and gave a
layout that read worse: it sent `af_rather_than` to the far corner on
a long leader that crossed two labels, and its model of leader lines
differed from matplotlib's. The labels were placed by hand instead,
with the clash check run after each change. With the legend in the
lower right, no placement without clashes was found, because the
legend took space that the low rows need. Moving it above the plot made room. The
`af_rather_than` label still has a long leader to the lower right,
because the space around its point cannot hold a two-line label.

**F6 layout.** Shorter labels let the left panel move left until the
group headers crossed its axis. `draw` now measures the widest header
and moves both panels right until it ends before that axis. The margin
is rounded to 0.001 of the figure width: unrounded, float noise in the
measured text gave a different `.svg` clip id on each draw.

### H1: plotted values match their reports

Holds. `figures.py check` prints MATCH for all six figures, 920 values
(955 before).

### H2: grayscale and single-column width

Holds. All six figures are 3.50 inches wide with no text under 7 pt.
The grayscale copies of F1, F3, F4 and F6 were read at 3.5 inches, 150
dpi. Filled and open circles stay distinct: the open circle is a white
disc with a black ring, and the interval lines stop at its edge. Two
draws give byte-identical files. Each PDF embeds only TrueType fonts
and carries no creation date. Fixed before review: the F6 headers
crossing the axis, and the F6 `.svg` that changed between draws.

### H3: labels follow the rule

Holds. All six figures give MATCH, 80 texts (89 before). `draw` also
records each row's marker shapes. `check` now catches a flag legend
entry, a marker other than a circle in F1 or F4, a pattern shown beside
its construction when it holds nearly all its findings, kind entries in
the legend of a one-kind figure, and an F6 label other than the rank
and pattern name, or the rank alone, in monospace. The F6 check builds
the expected label from the key, rank and group, so a wrong stored
label cannot pass by matching itself.

Selftest: 19 new rows. These include the three the task asked for: a
flag legend entry in F1, a construction's only pattern beside it in
F3, and a subtree string as an F6 label. Two TF-024 rows were removed
with the `short_subtree` function they tested. Two were changed: the
rows for a rule-following figure and a figure with no kind entries no
longer use the "no flag" legend entry.

### Notes

The TF-024 F4 caption said the vocabulary rows have LRs below 1.
`BORROWED_RIGOUR` is a vocabulary row with an LR of 2.33. The caption
also left out `EMPHATIC_REFLEXIVE`, at 0.88. The new caption names the four
rows with an LR below 1 and an arXiv ratio above 1.

The F6 rank table in the README now gives the full subtree string of
all 13 ranks, so each can be found in `eval/mine-2026-11-30.json`.
Nothing uses the short subtree form any more.

ticfinder on `images/paper/README.md` with `--no-waivers` leaves 13
findings, as after TF-024. They are literal lists and universal claims
that `check` tests. Six findings in the first drafts were rewritten.

**Verdict.** H1, H2 and H3 hold. The figures are ready to place. None
is in the article yet.

## 33. TF-026 results (2026-12-04)

Step 25: labels from editors outside this project. ticfinder stayed at
sha256 94304bee9367 (`en_core_web_md`, default phrase files, code-line
masker on); no detector, pattern, level, fingerprint, waiver or
`harvest.py` changed. The new script is `eval/external.py` (sha256
e0d2d2d42d26). The selftest has 40 rows and runs in `make regress`. The
report is `eval/external-2026-12-04.md` and `.json`, aggregates only.
The datasets, a `manifest.json` and the label files with text are
under `private/external/`.

### Data

| | LAMP | Beemo |
|---|---|---|
| source | `salesforce/creativity_eval` 3d029879df68 | `toloka/beemo` 9c014107fe9b |
| license as found | BSD-3-Clause repo, no data license | MIT edits, model licenses for outputs, CC-BY-NC prompts |
| items | 1,057 | 2,187 |
| draft words | 216,897 | 385,588 |
| findings | 5,435 | 5,820 |
| sentences with no finding | 6,616 | 19,826 |

All items hold a full draft and a full edited text. LAMP lacked one
comma between two edit records: 0 items loaded before the repair and
1,057 after. No parquet reader is installed, so the Beemo rows came as
JSON from the Hugging Face dataset server, which serves the same
parquet file (8,345,056 bytes). Six columns were kept, without the
prompts. Step 25 had three facts wrong, now corrected there: LAMP has
writer ids, LAMP has 11 edit categories, and Beemo's edits are heavier
than the stated ratio.

Settled before any label was counted: a row needs 20 findings counted
as rewritten plus kept; H4 uses construction rows and holds when the
Spearman correlation is above 0; the LAMP category share counts every
category a finding overlaps, with a row for sentences without a
finding added for reference.

### H1: the labels, failed

A reading of 20 findings per dataset (seeds 2602601 and 2602602)
agreed with the adapter in 12 of 20 for LAMP and 13 of 20 for Beemo,
under the bar of 18. In all 15 disagreements the reader saw a rewrite
where the adapter labelled the finding deleted. Two causes:

- `harvest.py`'s `best_match` assigns the full ratio whenever the
  quick ratio beats the running best, even when the full ratio is
  lower, so a later sentence can overwrite a better match. It can only
  move rewritten to deleted. On the full label sets a true maximum
  moved 807 of 2,157 deleted LAMP findings and 957 of 2,535 deleted
  LAMP base sentences to rewritten, and 931 of 3,889 and 2,387 of
  12,360 in Beemo. With it the same draws agree in 16 and 14 of 20.
- The 0.6 cut labels heavy rewrites deleted, and for edited sentences
  of 200 or more characters difflib's autojunk lowers the ratio.

The user chose to fix the maximum in `external.py` only, with the 0.6
cut and the autojunk default unchanged. H1 is recorded as failed on
the original draws. The ratio cancels the remaining bias only if the
bias is the same in each row. To show how far rows differ, the report
gives each row's median sentence length, a descriptive column added
after H1. Finding sentences are longer than the base in both
datasets: in Beemo, medians of 96 to 149 characters against 75, and
in LAMP, 124 to 150 against 108 for 11 of 12 construction rows
(`PRONOUN_REFERENCE` is 106). The blog harvest uses the same
function, so the blog rewritten counts are low too: debt row 15.

### Results

Base rewrite rates: LAMP 0.48, Beemo 0.69. Every row's rewrite ratio
lies between 0.80 and 1.51.

**H2 fails.** Only `CORRECTIVE_CONTRAST` has 20 findings: 1.08 (0.95
to 1.22) in LAMP and 1.12 (0.99 to 1.24) in Beemo.
`OBJECT_RELATIVE` (9 and 4), `cc_negated_apposition` (10 and 9) and
`zero_object_relative` (4 and 1) are too few. Fiction and short
answers rarely use them.

**H3.** `ABSOLUTE_QUANTIFIER` 1.36 (1.13 to 1.57) in LAMP, the highest
construction ratio there, and 1.14 (0.99 to 1.29) in Beemo.
`PRONOUN_REFERENCE` 1.05 (0.86 to 1.26) and 1.15 (0.97 to 1.30).
`SEMICOLON_JOIN` 0.91 (0.72 to 1.09) in LAMP, too few (14) in Beemo.

**H4, provisional.** In LAMP four constructions qualify:
`ALTERNATIVE_FRAMING`, `TRICOLON`, `PARTICIPIAL_TAIL` and
`CORRECTIVE_CONTRAST`. Their Spearman correlation with prec* is 0.80. Their ratios span 1.08 to 1.17 with overlapping intervals, and
four points carry little weight. In Beemo three qualify, so there is
no test. The prec* side comes from blog labels made with the unfixed
`best_match`, so H4 waits on the re-harvest of debt row 15.

In LAMP, 13 to 56% of a construction's rewritten findings touch none
of the span edits: the editor changed the sentence elsewhere.

**Check.** Five ratios recomputed by hand from the label files match
the report, primary and secondary.

**Verdict.** H1 and H2 fail, H3 is reported, H4 is provisional. The
external datasets do not show the paper's most overused constructions
being rewritten more than other sentences, mostly because they are
too rare there to test.

## 34. Pool reading of `cc_negated_apposition` and `cc_parallel_sibling` (2026-12-05)

Step 31. Done in a Claude Code session, with no task file. No code,
count, level or report changed.

**Draw.** The findings are the pool rows of
`private/specs/findings.jsonl`, the tables at ticfinder sha256
d35bdf75e9fe that the 2026-12-03 LR report reads: 132
`cc_negated_apposition` and 37 `cc_parallel_sibling` findings, as in
the report. For each pattern the findings were taken in file order,
shuffled with Python's `random.Random(seed)` (seed 30030 for
`cc_negated_apposition`, 30031 for `cc_parallel_sibling`), and the
first 20 were read. Counts only. The sentences stay outside the repo.

**Rule.** A finding is genuine when the sentence asserts X and rejects
Y in its place, the rule TF-009 and TF-010 read by. An additive
`X, not just Y` keeps Y, so it counts as not genuine, as the TF-010
split into `cc_additive` treats it.

| pattern | pool genuine | LLM genuine (TF-012) | failure kinds in the pool (count) |
|---|---|---|---|
| `cc_negated_apposition` | 12 of 20 | 18 of 20 | additive `not just` (6); a parse with no contrast, such as `while it is not` or a glossary line (2) |
| `cc_parallel_sibling` | 10 of 20 | 20 of 20 | a negation with no rejected alternative, such as `no longer`, `no matter what`, `has not yet` or `does not change` (7); a restriction with `but not` or a negated modifier (2); a concessive `though not always` (1) |

One `cc_negated_apposition` item is borderline: "there are two traits
involved, not just one" corrects a count in the form of the additive.
It is counted as not genuine. Counting it genuine gives 13 of 20.

**Reading.** Both patterns are genuine less often in the pool than in
the LLM corpus, as the 49% reading found for the coordinated and
cleft patterns. Both LRs are therefore biased low, and the precision
flag on these two rows now rests on their own readings. Scaling each
LR by the ratio of the two genuine shares gives about 29 for
`cc_negated_apposition` (19.57 times 0.90 over 0.60) and about 20 for
`cc_parallel_sibling` (9.84 times 1.00 over 0.50). These are rough
point figures with no interval, from 20 findings a side.

Seven of the ten `cc_parallel_sibling` failures come from a negation
with no rejected alternative. A guard for them would change pool
counts and the row's LR, so it waits with debt rows 12 to 14 until the
article's numbers are fixed.
