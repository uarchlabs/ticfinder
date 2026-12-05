# ticfinder article: outline and claims

Working draft, 2026-11-30, updated 2026-12-02. This file plans a
paper about ticfinder and the measurements made with it in TF-001 to
TF-021. The draft text is in `copy_tf_article.md` (repo root), the
working copy since 2026-12-02; `notes/tf_article.md` is the earlier
draft. It
holds an outline and a table of the claims the paper wants to make,
each tied to its evidence and marked ready or not. The gaps list at the
end is the plan for the work still needed before the results sections
can be written.

## Decisions (2026-12-01)

- **Venue:** an arXiv-length paper. Blogs or white papers are cut
  from it later.
- **Front matter:** the problem statement, the design (how ticfinder
  solves the problem) and the context of previous work come first.
  More of the previous work can move to the back if that is the usual
  layout in comparable arXiv papers.
- **Headline claims:** C6 and C14 as reworded below. C1, C5, C8 and
  C9 support them. C10 is a secondary finding. C17 is an open question
  in Section 9 unless step 12 gives a positive result (placed there
  2026-12-03; the outline has no separate discussion section).
- **Quoting the author's writing:** every file in `$WRITING_SAMPLES`
  may be quoted except those under `$WRITING_SAMPLES/private`, which
  are never quoted or named (CLAUDE.md, Data handling).

## Decisions (2026-12-02)

- **Abstracts:** a long abstract (about 480 words) and a short one
  (under 250) are final drafts in `copy_tf_article.md`. Both follow
  problem and motivation, approach, key results, significance.
- **Framing:** the paper opens on code against prose. Generated code
  can be verified by compiling and testing it; generated prose has no
  check beyond grammar. The constructions, we argue, add to cognitive
  load (C18). The method gives prose a measurable check between
  grammatical correctness and comprehension.
- **Generalization is a stated strength (C19):** 25 constructions
  cover the many ways each is written, through 28 syntactic and 163
  lexical patterns.
- **Section 2 is background and theory.** It opens with the real
  example sentence, then the theory behind cognitive load, then prior
  work.
- **Abstract content:** C10 (frequency against one editor's judgment)
  and C15 (the miner cannot find a missing word) are body-only. The
  abstract scopes its results to the corpus measured ("the LLM-drafted
  specifications we measured") and states no separate limit.
- **Examples:** real sentences from the `pacino` corpus by default.
- **Title in use:** "Measuring LLM writing habits in technical prose".
  Not formally chosen.

## Working title and thesis

Candidate titles:

- Measuring LLM writing habits in technical prose
- Observations on LLM-drafted technical prose

Thesis, one paragraph (2026-12-02, following the abstract). Generated
code can be verified by compiling and testing it; generated prose can
be checked only for grammar. LLM-drafted technical prose overuses a set
of grammatical constructions that, we argue, add to cognitive load, and
the overuse can be measured construction by construction: against
human writing in the same register, and against published papers
before and after LLMs. Constructions generalize over surface wording,
so a dependency parse catches forms that fixed strings cannot. The
result gives prose a measurable check between grammatical correctness
and comprehension, and gives an editor named, located findings in
place of a single probability of machine authorship.

Audience: technical writers and editors who work with LLM drafts,
people building writing linters, and researchers in stylometry and
AI-text detection.

## Outline

0. **Abstract.** Long and short versions, final drafts (2026-12-02).
1. **Introduction.** Drafted (2026-12-02): the code and prose analogy
   (syntax to grammar, testing to comprehension), the problem between
   grammar and comprehension, cognitive load, and what the paper
   presents. The contrast with detectors: they give a probability of
   model authorship, for a document or a sentence; ticfinder names the
   construction and its rate against human writing. Contributions, as a
   short list matching sections 3 to 8 below.
2. **Background and theory.** Opens with the real `pacino` example
   sentence and its two constructions. Theory: cognitive load and
   processing difficulty (object relatives; Hale 2001, Levy 2008),
   which supports C18 with examples. Then prior work:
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
   Decided 2026-12-01: the design stays at the front, after the problem
   statement and with the context of previous work.
   - Constructions and patterns: a stable id a user mutes, with one or
     more parse queries under it, each with its own confidence.
     Current counts: 25 constructions, 28 syntactic patterns (14
     constructions) and 163 lexical patterns (26 built-in phrase
     patterns, 136 phrase-list entries, the em dash check; 11
     constructions). Generalization over wording is the point (C19).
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
   (`TRICOLON`, `cc_negated_apposition`). The prec* table gets a
   deleted column (or deleted share) per construction, from the
   harvest current when the section is drafted. Deletions are 48 to
   70% for the four largest constructions in the TF-019 harvest. Only
   `TRICOLON` (103) and `ALTERNATIVE_FRAMING` (34) have more than 15
   labelled findings, so mark prec* rows that rest on few labels.
   External editors (LAMP, Beemo): `eval/external-2026-12-04.md`.
7. **Precision in human text.** Detectors firing on normative spec
   language; guards measured on held-out readings; the `md` and `trf`
   parsers compared.
8. **Beyond single findings.** Density against a Poisson null, and
   subtree mining that finds overused grammar without a hand-written
   rule, including what it cannot find.
9. **Discussion and future work** (restructured from Limitations,
   2026-12-03). 9.1 what was measured: one register, one LLM corpus
   under its project's rules, one editor, parse errors, correlation in
   the arXiv comparison, stated once and without apology. 9.2 frequency
   and judgment: C10, licensing (C17) as an open question, the null
   results (C16) that Section 4.5 points to, density as a stand-in for
   judgment. 9.3 future work: other models and writers (step 24),
   other editors (steps 12 and 25), stacked clauses, a `trf` option.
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
| C6 | LLM-drafted specs overuse specific constructions by large, measurable factors. | LR over the equal-weight pool: `cc_negated_apposition` 19.57 (14.68 to 26.18), `zero_object_relative` 14.32 (7.43 to 27.90), `cc_parallel_sibling` 9.84 (5.78 to 17.05), `TRICOLON` 2.03 (1.84 to 2.25). | `eval/llm-lr-2026-11-29.md`, `eval/llm-lr-2026-12-03.md`, roadmap s.29 | qualify: one LLM corpus, 70 `pacino` files, shaped by its generation rules (see G1). Held-out rerun (TF-022, step 26) holds: `cc_negated_apposition` 16.58 (10.99 to 24.91), `zero_object_relative` 14.22 (5.88 to 34.37), `cc_parallel_sibling` 6.66 (3.39 to 13.94), on 35 LLM files and 299 pool documents. The zero form's held-out pool side partly overlaps its guard-design documents (10 of 20 TF-016 development findings) |
| C7 | Some constructions run below the human rate in LLM specs. | `PARTICIPIAL_TAIL` 0.54, `ABSTRACT_ADVERB` 0.45, `LLM_DICTION` 0.37; `EM_DASH` absent. | `eval/llm-lr-2026-11-29.md`, roadmap s.19 | not yet: likely an effect of the corpus's generation rules, which forbid some forms (G1) |
| C8 | Human-authored papers changed after LLMs arrived. | `cs.AR` abstracts of the 778 papers per window: `PARTICIPIAL_TAIL` 2.83x (2.47 to 3.28), `rather than` 2.90x (1.54 to 6.48), `TRICOLON` 1.44x (1.29 to 1.61). The TF-004 figures from all 955 and 2,627 abstracts (3.1x, 3.8x, 1.4x) were measured before TF-006 to TF-016 and are superseded. All sections: zero to `that` relative ratio rose 3.73x (2.19 to 6.16); bodies only 3.42x (1.90 to 6.05). Before the TF-016 guards it read 1.59x (1.12 to 2.27), mostly parser errors in both windows (Section 7.2). | roadmap s.11, s.15, s.22, s.23; `eval/arxiv-bodies-full-2026-11-30.md` | qualify: correlation in time; other trends in the field could explain part of it |
| C9 | The overuse reaches paper bodies and is not confined to abstracts. | Full run of 1,556 papers at the current ticfinder: for 8 of 10 constructions the body ratio lies inside the abstract interval; the two exceptions, `PARTICIPIAL_TAIL` (3.55 against 2.83) and `ABSTRACT_ADVERB` (1.64 against 1.19), rose more in bodies. The TF-005 pilot gave 5 of 7. | roadmap s.12, s.15; `eval/arxiv-bodies-full-2026-11-30.md` (Abstract against body) | ready |
| C10 | A construction can be frequent in LLM text and still be accepted by an editor. | `cc_negated_apposition` has the largest LR but 0 rewritten and 8 accepted in the baseline harvest; `TRICOLON` LR about 2 with prec* 0.17. | roadmap s.4, s.20, `eval/llm-lr-2026-11-29.md` | qualify: small label counts; worth a section of its own. Body only, not in the abstracts (2026-12-02). Roadmap step 25 adds labels from other editors (LAMP, Beemo). |
| C11 | Pattern rules written from LLM text fire on ordinary human prose, and measured guards fix much of it. | `CORRECTIVE_CONTRAST` read 49% real in the pool against 19 of 20 in the LLM corpus; zero-form guards raised pool real findings from 9 of 20 to 15 of 20. | roadmap s.17, s.19, s.23 | ready |
| C12 | A parser choice trades precision for speed in a measurable way, and the trade depends on the corpus. | Human text: `trf` keeps 20 of 21 real zero-form findings against 16 for `md`, and drops 55 of 56 not real. LLM corpus: `trf` keeps only 29 of 36 real findings (81%), against 22 for plain `md` and 35 for `md` with the six guards. `trf` costs about 20 times as much per sentence. | roadmap s.23 | ready; report both corpora |
| C13 | Clusters of one construction are a stronger signal than single findings. | Under a Poisson null at the pool rate: 0.81% of pool paragraphs dense against 1.92% of LLM paragraphs; in blog drafts prec* 1.00 in dense paragraphs against 0.61 elsewhere. | roadmap s.26 | not yet: rests on 25 accepted findings (G2) |
| C14 | Mining dependency subtrees finds overused constructions without hand-written rules, and the constructions it finds hold up as detectors. | Mining: 49 of the top 50 replicate on held-out documents, 37 of those rose in arXiv, 37 are not the author's domain register. Detectors (TF-021): six mined patterns have held-out LRs of 6.42 to 11.31 (lower ends 4.28 to 8.15) and rose 1.31 to 3.05 times in arXiv bodies. `closing_it` has too few findings to measure. | roadmap s.27, s.28, `eval/mine-2026-11-30.md`, `eval/llm-lr-2026-11-30.md` | qualify: no editor labels yet (step 12); one LLM corpus (G1); the limit in C15 goes with it |
| C15 | Subtree mining cannot find a construction defined by a missing word. | The zero object relative's shape ranks 648; only 6% of its occurrences are zero forms. | roadmap s.27 | ready, as a stated limit |
| C16 | Recording null results changed what the tool does. | Six null results: the first licensing test (content-word recurrence), referent-score licensing for `TRICOLON`, the `PARTICIPIAL_TAIL` lemma list, concessive cues for `cc_coordinated`, `as_parenthetical` (built, then removed when it found nothing in the corpora), and the TF-002 code masker's effect on blog prec* (no change, since it blanked nothing in the 7 blogs; the masker stayed for the spec corpora). The first five were kept out of the code or removed. | roadmap s.4, s.9, s.10, s.14, s.18, s.23 | ready |
| C17 | A construction is a tic only when nothing in its context licenses it, and that can be measured. | The roadmap's founding idea (s.1). The first licensing test was null; the rest are planned (step 12). | roadmap s.1, s.10 | not yet: no positive result (G4) |
| C18 | The overused constructions add to the reader's cognitive load and impede comprehension. | Psycholinguistics of object relatives and surprisal (Hale 2001, Levy 2008); real examples from the `pacino` corpus. | `notes/ticfinder-orc-context.md` references | argued, not measured: stated as "we argue" in the abstract; supported by citation and examples |
| C19 | A construction generalizes over surface wording, so one syntactic pattern covers many wordings that fixed strings miss. | 25 constructions; 28 syntactic patterns and 163 lexical patterns; the corrective contrast covers "X, not Y", "not X but Y" and "It isn't X. It's Y." | `tools/ticfinder.py`, `tools/ticfinder-phrases.json` | ready; recount before submission |

## Gaps to close before the results sections

| # | gap | blocks | proposed work |
|---|---|---|---|
| G1 | One LLM corpus, `pacino`, whose generation rules steer its style. | C6, C7, C14 | Roadmap step 24 (added 2026-12-01): specs generated by three models against the spec pool, RAID and M4 abstracts against pre-LLM arXiv abstracts, and `pacino` code comments against pre-2022 human comments. The largest single gap. |
| G2 | One editor and few labels. | C4, C10, C13 | More edited LLM drafts, and if possible a second editor; step 12 and debt row 5 already need them. |
| G3 | Mined candidates are not detectors. | C14 | Closed by TF-021 (roadmap s.28): three groups built, LRs on held-out halves and arXiv changes measured. Harvest prec* cannot be measured until blogs are edited with the new constructions reported (step 12). Stacked clauses are Future Work. |
| G4 | The licensing idea has no positive result. | C17 | Step 12. If it stays null, the paper drops C17 as a claim and states it as an open question. |
| G5 | No head-to-head with other tools. | C1 | Run vale-ai-tells and deslop on the pool and the LLM corpus; compare finding rates and a precision reading. |
| G6 | Waiver durability is asserted, not counted. | C3 | Count waivers that survived real blog revisions in the `pacino` history. |
| G7 | Release plan. | section 10 | Decide what can be published: code and scripts (Apache-2.0), reports and JSON, the pool's source list and rebuild script. The author's specs and arXiv full texts stay out. |

## Data and quoting rules for the paper

- Files under `$WRITING_SAMPLES/private` appear as aggregates only:
  no examples, no per-file figures, no file names. Every other file in
  `$WRITING_SAMPLES` may be quoted (decided 2026-12-01).
- arXiv full texts stay out of the repository and are never
  redistributed. The paper may quote a short sentence with a citation
  as an example of a parser or detector error, never as an example of
  an LLM habit (decided 2026-12-03; CLAUDE.md, Data handling).
- Example sentences are real and quotable by default, mostly from the
  `pacino` corpus; synthetic ones, written like the test rows in
  `tools/tests.py`, only where no real sentence fits (decided
  2026-12-02).
- The LLM corpus can be named (`pacino`) and described in detail. Its
  blog and spec sentences can be quoted (author's decision, 2026-11-30).
- Run ticfinder on every draft of the paper. The paper should pass
  its own tool, which also demonstrates it. Misses found this way go
  to debt row 12.

## Related work to check

Candidates for section 2, added 2026-12-01. Names and years marked
(memory) were not checked against the source.

- The datamllab list, `github.com/datamllab/awsome-LLM-generated-text-detection`:
  33 entries that end in late 2022 (GPT-2 and GPT-3 era). Cite it
  only through the older stylometry work it lists: "The Limitations of
  Stylometry for Detecting Machine-Generated Fake News" (CL 2020),
  "Feature-based detection of automated language models: tackling
  GPT-2, GPT-3 and Grover", "Unraveling the Mystery of Artifacts in
  Machine Generated Text" (LREC 2022), GLTR (arXiv 1906.04043),
  "Cross-Domain Detection of GPT-2-Generated Technical Text" (NAACL
  2022) and "A Benchmark Corpus for the Detection of Automatically
  Generated Text in Academic Publications" (arXiv 2202.02013).
- The survey it names, "The Science of Detecting LLM-Generated Texts"
  (Tang, Chuang and Hu, CACM 2024; memory).
- A current detection survey to replace the list as the survey cite,
  for example Wu et al., "A Survey on LLM-Generated Text Detection"
  (Computational Linguistics; memory).
- Detection datasets that count no constructions: Defactify (arXiv
  2510.22874, six models, news, paired with human articles), RAID, M4,
  Beemo (memory).
- Grammatical features of LLM text: Reinhart et al., "Do LLMs write
  like humans? Variation in grammatical and rhetorical styles" (PNAS
  2025; memory). It uses Biber's features, the closest prior work to
  C6. Read it before drafting section 2.
- Human writing after LLMs, for C8: Kobak et al. on excess vocabulary
  in PubMed abstracts (2024; memory), and Liang et al. on LLM-modified
  text in papers and in peer reviews (2024; memory).

## Figures and tables to plan

- A sentence with its findings marked, from a real `pacino` paragraph.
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
  Decided 2026-12-01: an arXiv-length paper.
- Which models and versions drafted the `pacino` files, and over what
  dates, for the corpus description in section 4.
  (FIXME: there are blog generation session handoffs in the pacino directory which have this information)
- Whether to frame the tool as an editor's aid only, and say plainly
  that it is not meant to evade detectors (roadmap s.2 already does). (FIXME: I think framing as a solution to an interesting new problem (new: LLM generated prose is relatively new) , and it also helps when you are creating documentation for your project. The ghist of this is code generation is fast, and documentation creation does not benefit as much because of the quirks in LLM prose. Good open project have good/well written documentation, that is a lenghty process made more stark w/ AI generated code, ticfinder helps)
- Which claims are the headline. My suggestion: C6 with C10 (what LLMs
  overuse, and why frequency alone does not decide a rewrite), with
  the method in section 4 as the lasting contribution.

  (C6 for sure, I'm less sure of C10. Lets talk)
  Decided 2026-12-01: C6 and the reworded C14; see Decisions.
