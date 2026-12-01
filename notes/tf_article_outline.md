# ticfinder article: outline and claims

Working draft, 2026-11-30. This file plans a white paper about
ticfinder and the measurements made with it in TF-001 to TF-020. It
holds an outline and a table of the claims the paper wants to make,
each tied to its evidence and marked ready or not. The gaps list at the
end is the plan for the work still needed before the results sections
can be written.

## Working title and thesis

Candidate titles:

- Measuring LLM writing habits in technical prose
- Observations on LLM-drafted technical prose

Thesis, one paragraph. LLM-drafted technical prose overuses a small set
of grammatical constructions, and the overuse can be measured per
construction: against a matched corpus of human writing in the same
register, against published papers before and after LLMs, and against
what an editor actually rewrote. A dependency parse finds these
constructions more precisely than the regex rule sets the field uses
today. The result is a tool that marks sentences for a human editor,
with a rate and a measured likelihood ratio for each construction,
instead of a single probability that a document is machine-written.

Audience: technical writers and editors who work with LLM drafts,
people building writing linters, and researchers in stylometry and
AI-text detection.

## Outline

1. **Introduction.** The problem: LLM drafts read as LLM drafts, and
   writers want to know which sentences cause that and why. Detectors
   answer a different question (was this machine-written?) with one
   score per document (FIXME: care needs to be taken many detectors will also grade the likelihood that sentence(s) are AI generated). Contributions, as a short list matching
   section 3 to 8 below.
2. **Background and related work.**
   - AI-text detection families: zero-shot statistical (DetectGPT,
     Binoculars), trained classifiers, watermarking, stylometric
     features (roadmap s.2).
   - Prose linters for LLM tells: vale-ai-tells, deslop,
     vale-llm-slop, slopster (`notes/competitive-review.md`). About
     85% of the largest rule set is regex; none parses dependencies.
   - Convergent taxonomy: independent rule sets name the same moves
     (corrective contrast, tricolon, hedge stacks, borrowed rigour).
   - Linguistics of LLM style: Clark, Martin and Mahowald (2026) on
     reduced object relatives; Biber's register features.
3. **Design of ticfinder.**
(FIXME: the design of ticfinder should be a front discussion, if ticfinder's design is new, or if it is not new but contributes something to the field, then fine. If neither of these is true the audience for this whitepaper shrinks. Some more thought in the area would help determine the size of the audience. But now that i have been reading further, this measure of contribution might be provided in the claims section.)
   - Constructions and patterns: a stable id a user mutes, with one or
     more parse queries under it, each with its own confidence.
   - Masking that keeps character offsets (code, tables, markup).
   - Content-hash waivers: an editor's "this one is fine" survives
     edits and line shifts. Precedent in code linters (Psalm, Semgrep,
     SonarQube); new for prose.
   - Rates per 1,000 words and levels, with no verdict on the author.
4. **Measurement method.** The core of the paper.
   - Labels from edit history (`harvest.py`): a finding the editor
     rewrote is a true positive, one waived and kept is a false one.
     prec* = rewritten / (rewritten + accepted).
   - The LLM corpus: 70 design and interface files from the `pacino`
     project (pin f88a61b), 140,849 words after masking. They were
     drafted with an LLM under project rules that ban em dashes and
     decorative phrasing, so the corpus measures steered output.
   - A matched human baseline: the spec pool, 602 documents from five
     public sources dated 2018 to 2021, weighted equally by source.
   - Likelihood ratios of the LLM rate over the pool rate, with
     bootstrap intervals; levels set from the lower bound (set C).
   - arXiv `cs.AR` before and after LLMs, abstracts and bodies, as a
     corpus that shares no author with the LLM corpus.
   - Discipline: hypotheses and cuts fixed before data is read,
     held-out sets, frozen candidate lists, null results recorded.
5. **Results: constructions LLM drafts overuse.** The LR table, the
   arXiv changes, and the object relative case study (from paper claim
   to detector to measured LR 14.3).
6. **Results: what editors rewrite.** prec* per construction, and the
   cases where corpus frequency and editor judgment disagree
   (`TRICOLON`, `cc_negated_apposition`).
7. **Precision in human text.** Detectors firing on normative spec
   language; guards measured on held-out readings; the `md` and `trf`
   parsers compared.
8. **Beyond single findings.** Density against a Poisson null, and
   subtree mining that finds overused grammar without a hand-written
   rule, including what it cannot find.
9. **Limitations.** One LLM corpus, one editor, one register, parse
   errors, and correlation in the arXiv comparison.
10. **Conclusion and availability.** What is released (code, scripts,
    reports) and what cannot be (private specs, licensed full texts).

## Claims and evidence

Status: **ready** means the evidence supports the claim as worded;
**qualify** means it can go in with the caveat named; **not yet** means
more work is needed first (see the gaps list).

| # | claim | evidence | source | status |
|---|---|---|---|---|
| C1 | Existing LLM-tell linters match surface strings; none uses a dependency parse. | Largest rule set (vale-ai-tells) is about 85% `existence` rules; Vale's only linguistic check reads POS tags. | `notes/competitive-review.md` | qualify: recheck the four projects at writing time |
| C2 | Independent rule sets converge on the same constructions, so the constructions are real habits and not one editor's taste. | 8 ticfinder constructions have counterparts in other projects, one under the same name (`BorrowedRigor`). | `notes/competitive-review.md` | ready, as qualitative support |
| C3 | Content-hash waivers carry editor judgments through later edits, which no prose linter offered before. | Fingerprints hash construction, pattern, text and sentence, never line numbers; the TF-001 baseline harvest found every existing waiver still matching. | CLAUDE.md, README Waivers, roadmap s.4 | qualify: add a count of waivers that survived real blog revisions |
| C4 | Edit history gives precision labels with no annotation effort. | 7 blogs: 132 accepted, 54 rewritten, 300 deleted, 8 open (TF-019). | roadmap s.4, s.26 | qualify: one editor, 7 documents; deleted sentences are excluded as ambiguous |
| C5 | Register matters: a human baseline must come from the same kind of writing. | Against arXiv pre-window bodies, 21 of 26 rows differ from the spec pool. | roadmap s.16 | ready |
| C6 | LLM-drafted specs overuse specific constructions by large, measurable factors. | LR over the equal-weight pool: `cc_negated_apposition` 19.57 (14.68 to 26.18), `zero_object_relative` 14.32 (7.43 to 27.90), `cc_parallel_sibling` 9.84 (5.78 to 17.05), `TRICOLON` 2.03 (1.84 to 2.25). | `eval/llm-lr-2026-11-29.md` | not yet: one LLM corpus, 70 `pacino` files, shaped by its generation rules (see G1) |
| C7 | Some constructions run below the human rate in LLM specs. | `PARTICIPIAL_TAIL` 0.54, `ABSTRACT_ADVERB` 0.45, `LLM_DICTION` 0.37; `EM_DASH` absent. | `eval/llm-lr-2026-11-29.md`, roadmap s.19 | not yet: likely an effect of the corpus's generation rules, which forbid some forms (G1) |
| C8 | Human-authored papers changed after LLMs arrived. | `cs.AR` abstracts: `PARTICIPIAL_TAIL` 3.1x, `rather than` 3.8x, `TRICOLON` 1.4x. Bodies: zero to `that` relative ratio rose 1.59x (1.12 to 2.27). | roadmap s.11, s.15, s.22 | qualify: correlation in time; other trends in the field could explain part of it |
| C9 | The overuse reaches paper bodies and is not confined to abstracts. | For 5 of 7 constructions the body ratio lies inside the abstract interval; full run of 1,556 papers agrees with the pilot. | roadmap s.12, s.15 | ready |
| C10 | A construction can be frequent in LLM text and still be accepted by an editor. | `cc_negated_apposition` has the largest LR but 0 rewritten and 8 accepted in the baseline harvest; `TRICOLON` LR about 2 with prec* 0.17. | roadmap s.4, s.20, `eval/llm-lr-2026-11-29.md` | qualify: small label counts; worth a section of its own |
| C11 | Pattern rules written from LLM text fire on ordinary human prose, and measured guards fix much of it. | `CORRECTIVE_CONTRAST` read 49% real in the pool against 19 of 20 in the LLM corpus; zero-form guards raised pool real findings from 9 of 20 to 15 of 20. | roadmap s.17, s.19, s.23 | ready |
| C12 | A parser choice trades precision for speed in a measurable way. | `trf` keeps 20 of 21 real human zero-form findings against 16 for `md`, at about 20 times the cost per sentence. | roadmap s.23 | ready |
| C13 | Clusters of one construction are a stronger signal than single findings. | Under a Poisson null at the pool rate: 0.81% of pool paragraphs dense against 1.92% of LLM paragraphs; in blog drafts prec* 1.00 in dense paragraphs against 0.61 elsewhere. | roadmap s.26 | not yet: rests on 25 accepted findings (G2) |
| C14 | Mining dependency subtrees finds overused grammar without hand-written rules. | 49 of the top 50 replicate on held-out documents; 37 of those rose in arXiv; 37 are not the author's domain register. | roadmap s.27, `eval/mine-2026-11-30.md` | qualify: no mined candidate is a measured detector yet (G3) |
| C15 | Subtree mining cannot find a construction defined by a missing word. | The zero object relative's shape ranks 648; only 6% of its occurrences are zero forms. | roadmap s.27 | ready, as a stated limit |
| C16 | Recording null results changed what the tool does. | Referent-score licensing for `TRICOLON`, concessive cues, a lemma list, and `as_parenthetical` were tested and kept out of the code. | roadmap s.10, s.14, s.18, s.24 | ready |
| C17 | A construction is a tic only when nothing in its context licenses it, and that can be measured. | The roadmap's founding idea (s.1). The first licensing test was null; the rest are planned (step 12). | roadmap s.1, s.10 | not yet: no positive result (G4) |

## Gaps to close before the results sections

| # | gap | blocks | proposed work |
|---|---|---|---|
| G1 | One LLM corpus, `pacino`, whose generation rules steer its style. | C6, C7 | A second and third LLM corpus of technical specs from other models and writers, without those rules, measured against the same pool. The largest single gap. |
| G2 | One editor and few labels. | C4, C10, C13 | More edited LLM drafts, and if possible a second editor; step 12 and debt row 5 already need them. |
| G3 | Mined candidates are not detectors. | C14 | TF-021 (drafted): build three groups, measure LR on held-out halves, arXiv change and harvest prec*. |
| G4 | The licensing idea has no positive result. | C17 | Step 12. If it stays null, the paper drops C17 as a claim and states it as an open question. |
| G5 | No head-to-head with other tools. | C1 | Run vale-ai-tells and deslop on the pool and the LLM corpus; compare finding rates and a precision reading. |
| G6 | Waiver durability is asserted, not counted. | C3 | Count waivers that survived real blog revisions in the `pacino` history. |
| G7 | Release plan. | section 10 | Decide what can be published: code and scripts (Apache-2.0), reports and JSON, the pool's source list and rebuild script. The author's specs and arXiv full texts stay out. |

## Data and quoting rules for the paper

- The author's pre-LLM specs appear as aggregates only: no examples,
  no per-file figures (FIXME there is only one file that needs this restriction, most of my other specs are owned by me exclusively, What is the path to these specs).
- arXiv full texts appear as counts only. (FIXME is this necessary ? )
- Example sentences should be synthetic (Ideally these are real and quotable, synthetic if necessary), written like the test rows in
  `tools/tests.py`, unless the source allows quoting.
- The LLM corpus can be named (`pacino`) and described in detail. Its
  blog and spec sentences can be quoted (author's decision, 2026-11-30).
- Run ticfinder on every draft of the paper.

## Figures and tables to plan

- A sentence with its findings marked, from a synthetic paragraph.
- The construction and pattern hierarchy, with levels.
- The LR table with intervals and set C bands (C6, C7).
- arXiv post over pre ratios, abstracts and bodies (C8, C9).
- prec* against LR per construction, to show C10.
- The density heat strip on a draft and its final version (C13).
- The top mined subtrees, with held-out and arXiv ratios (C14).

## Open questions for the author

- Venue and length: an arXiv preprint, a blog series, or a workshop
  paper (for example a computational linguistics or writing tools
  workshop). Length follows from that.
  (FIXME: the venue is selected by the degree of contribution to the field, if it's informal or ancedotal report then blogs/maybe work shop, if we can convince ourselves there is a contribution then the length will arXiv length and blogs/whitepapers created by filtering that source text.)
- Which models and versions drafted the `pacino` files, and over what
  dates, for the corpus description in section 4.
  (FIXME: there are blog generation session handoffs in the pacino directory which have this information)
- Whether to frame the tool as an editor's aid only, and say plainly
  that it is not meant to evade detectors (roadmap s.2 already does). (FIXME: I think framing as a solution to an interesting new problem (new: LLM generated prose is relatively new) , and it also helps when you are creating documentation for your project. The ghist of this is code generation is fast, and documentation creation does not benefit as much because of the quirks in LLM prose. Good open project have good/well written documentation, that is a lenghty process made more stark w/ AI generated code, ticfinder helps)
- Which claims are the headline. My suggestion: C6 with C10 (what LLMs
  overuse, and why frequency alone does not decide a rewrite), with
  the method in section 4 as the lasting contribution.

  (C6 for sure, I'm less sure of C10. Lets talk)
