# Article contents by section

Source: `notes/tf_article.md`, from Section 1 to Data availability.
Wording follows the article.

## 1. Introduction

- LLMs generate code and prose with equal speed. Generated code can be
  verified deterministically: it compiles or not, and passes its tests or
  not.
- Analogy: syntax is to code what grammar is to prose, and testing is to
  code what comprehension is to prose. LLM prose reliably passes a grammar
  check, but comprehension is subjective.
- Between grammar and comprehension lies a problem of lesser consequence in
  code. Unreadable prose is not functional. Comprehension is commonly
  analyzed in terms of cognitive load [1].
- The paper examines characteristics that recur in LLM prose and, we argue,
  increase cognitive load. For the object relative clause the processing
  cost is well established [2].
- It describes methods for detecting these artifacts and measuring their
  frequency against human writing in the same register, implemented in a
  reference tool, ticfinder.
- An editor needs three things: which sentences carry these constructions,
  which construction each carries, and whether the draft uses it more often
  than a human writer would.
- Detectors of machine-generated text give a probability of model
  authorship; they neither name the construction nor give the human rate.
  Prose linters name findings but match fixed strings and word lists.
- ticfinder parses each sentence and matches 24 named constructions through
  28 syntactic and 161 lexical patterns. Code, tables and markup are masked.
- Each construction is measured against 602 human specifications from 2018
  to 2021 and checked against arXiv computer architecture papers before and
  after LLMs. Subtree mining finds further candidate
  constructions from the data alone; detectors for three groups were then
  written by hand. Each hypothesis
  was fixed before its test.
- Four contributions:
  1. A design for detecting constructions in prose: named constructions,
     patterns, offset-preserving masking, content-hash waivers (Section 3).
  2. A method for measuring overuse: a human baseline in the same register,
     and the change in published papers as a separate check (Section 4).
  3. Evidence of substantial overuse: the negated apposition at 19.6 times
     the human rate (14.7 to 26.2), the zero object relative at 14.3 times
     (7.4 to 27.9) (Section 7).
  4. A method for discovering new constructions from the data: candidates
     mined from the data alone, detectors for three groups written by hand;
     six of their patterns at 6.4 to 11.3 times on held-out documents, all six
     rising 1.31 to 3.05 times in arXiv papers (Section 6).
- Organization of the remaining sections.

## 2. Background and theory

### 2.1 An example

- A sentence from a `pacino` specification drafted with an LLM [3] contains
  two target constructions.
- "the entry the fetch port reads" is an object relative clause without
  "that": a zero object relative.
- "not the stored ones" is a negated noun phrase in apposition: a negated
  apposition, one of four corrective forms of the corrective contrast.
- Both are grammatical and occur in human writing. The LLM specifications
  use them 19.6 and 14.3 times as often per word as human specifications.

### 2.2 Constructions and processing cost

- Cognitive load is the demand a task places on limited working memory [1].
  Two accounts from sentence processing locate where that demand arises.
- Dependency locality theory [2]: cost grows with the distance to the word
  depended on. Object relatives are harder to read than subject relatives;
  reading slows at the embedded verb.
- Omitting the relativizer can add to the cost: with a full noun phrase as
  embedded subject, object relatives were read faster with "that" [4]. The
  Section 2.1 example is that case.
- Surprisal theory [5, 6]: difficulty grows with a word's negative log
  probability. Language-model estimates underpredict garden-path effects [7]
  and misplace the cost of object relatives [6]. Text with low average
  surprisal can still be hard to read at particular constructions.
- Negation has its own cost [8], which depends on context: licensed negation
  is integrated as readily as an affirmative [9]. A corrective contrast is
  taken to be licensed when the reader might plausibly hold the rejected
  alternative. ticfinder leaves that judgment to the editor.
- Clark, Martin and Mahowald [10]: frontier models overuse features linked to
  processing difficulty. In conversation, most use more object relatives
  without a relativizer than human text; against paraphrases of their own
  output, models overuse those without and underuse those with one.
- We argue that frequency adds a cost: a construction used at many times its
  usual rate draws attention to form at the expense of content.

### 2.3 Detecting machine-generated text

- Most research asks whether a text was produced by a model [11]: zero-shot
  methods (DetectGPT [12], Binoculars [13]), trained classifiers (RoBERTa
  [14], Ghostbuster [15]), interpretable features [16, 17], watermarking
  [18].
- Methods below the document level: SeqXGPT per sentence [19], a SemEval-2024
  boundary task [20], GLTR coloring tokens by rank [21].
- Benchmarks: RAID [22], M4 [23], Defactify [24]. RAID and M4 include
  scientific abstracts and are planned as a further test (Section 9).
- Each detector judges authorship. ticfinder asks which constructions occur
  substantially more often than in human writing of the same register, and
  where. GLTR is the nearest precedent, token by token rather than
  construction by construction.

### 2.4 Prose linters for LLM habits

- Style rules for the Vale linter. The largest, vale-ai-tells [25], is mostly
  word lists and regular expressions (146 of 170 rules are existence rules);
  deslop [26] takes the same approach.
- These rule sets name constructions ticfinder also measures (antithetical
  pairs, borrowed rigor, hedge cascades, hollow closers, em dashes, triads
  [27]). Independent authors flagging the same habits suggests the habits are
  widely recognized.
- String matching cannot detect a construction defined by dependency
  structure or a missing word, and the rule sets give no rate or human
  baseline.

### 2.5 Linguistic studies of LLM style

- Terčon and Dobrovoljc [28] surveyed 44 studies. Most measure whole-text
  properties, use one model family and one prompt wording; specifications
  do not appear. ticfinder measures individual constructions at their
  locations.
- Reinhart et al. [29]: Biber's 66 features from a parse; instruction-tuned
  models depart further from human rates (participial clauses 5.3 times,
  nominalizations 2.1 times). No specifications, no features for the zero
  object relative, corrective contrast or semicolon clause join.
- Muñoz-Ortiz et al. [30]: news text from six open models; relative clauses
  slightly more frequent, appositions less frequent. Parser labels do not
  distinguish "that" or negated appositions.
- Contrast: those models underuse negation and appositions, yet the negated
  apposition occurs at 19.6 times the human rate here. A broad feature can
  decline while a construction within it increases.
- Vocabulary in published writing after LLMs: Kobak et al. [31], Liang et
  al. [32, 33]. Section 4 applies the same before-and-after design to
  grammatical constructions.
- Zamaraeva et al. [34]: antithesis in NLP papers, found by regular
  expressions; `rather than` about seven times and `X, not Y` about fourfold
  from 2019 to 2026. Their `X, not Y` covers two ticfinder patterns with
  different LRs.
- Boggia [35]: epanorthosis forms across seven genres; 2.2 in oratory and
  academic abstracts, 0.2 in informal question-and-answer writing; none
  survives correction for seven tests. The forms leave out `X, not Y`.
- Shaib et al. [36]: templates of four to eight part-of-speech tags in
  generated text. The subtree miner differs: dependency arcs, not adjacency;
  shapes a template merges can be distinguished (`every_subject` 11.31,
  `every_object` 6.42); ranked against human text rather than by frequency.

## 3. Design of ticfinder

- Reads Markdown or plain text, parses with spaCy `en_core_web_md` [37];
  each finding gives a construction, line and confidence level, and each
  file a rate per 1,000 words.

### 3.1 Constructions and patterns

- A construction is a recurring way of building a sentence or phrase for one
  purpose, with a stable identifier (upper case). A pattern detects one form
  of it in the parse (lower case). Reports and settings work per
  construction; new forms get new patterns under the same identifier.
- Table 1: the five patterns of the corrective contrast (coordinated, cleft,
  parallel sibling, negated apposition, additive).
- The additive form shares the parse of `not X but Y` but has different
  precision, so it has its own pattern. Forms with different measured
  precision get separate identifiers or patterns, so a user can mute one.
- 24 constructions: 21 manually specified (20 from habits noticed in LLM
  drafts, `OBJECT_RELATIVE` to test a published claim) and 3 mined
  (`SEMICOLON_JOIN`, `ABSOLUTE_QUANTIFIER`, `PRONOUN_REFERENCE`).
- 14 parse-based constructions with 28 syntactic patterns; 10 lexical ones
  with 161 lexical patterns. A syntactic pattern generalizes over wording; a
  lexical pattern matches only its words.
- Table 2: the 24 constructions with function and example.
- Each construction carries a note on what to check. Every construction is
  legitimate English in some contexts; the decision rests with the editor.
- `OBJECT_RELATIVE` matches only noun-phrase subjects opened by a determiner,
  and each match gets a load score from 0 to 4.
- A guard rejects a match in a context known to produce false findings.
  Guards were tested on human findings labeled before the guard was written
  (Section 5.2).

### 3.2 Masking

- Code, tables, markup and figures are masked before parsing by replacing
  each character with a space, so offsets are kept, findings are reported at
  their lines, and word counts include only parsed text.

### 3.3 Reporting

- Per file: words, findings, rate per 1,000 words, counts by construction,
  then findings with line, text, pattern and identifier. HTML and JSON
  outputs.
- Confidence levels low, med and high come from the LR when there are enough
  findings, otherwise from judgment. Two measured constructions remain at
  high: `PARTICIPIAL_TAIL` (discouraged by the LLM corpus rules, rose 3.5
  times in arXiv) and `ABSTRACT_ADVERB` (findings mostly domain terms).
- No threshold flags a document. An optional density mode marks paragraphs
  where a construction occurs more often than chance would explain
  (Section 6.1).

### 3.4 Waivers

- A waiver hides a finding the editor kept. It is keyed to a hash of
  construction, pattern, matched text and sentence, without line numbers or
  offsets, so it survives edits elsewhere. A changed sentence makes it stale.
- Code linters offer comparable suppression. Waiver files also record which
  findings an editor kept, which Section 4.4 uses as labels.

## 4. Measurement method

- Overview of 4.1 to 4.5: corpora, LRs, published papers, edit-history
  labels, and the rules that governed the work.

### 4.1 Corpora

- LLM corpus: 70 `pacino` design, interface, verification and performance
  documents, drafted with Claude Code between May and November 2026 and
  revised by the author; 140,849 words after masking.
- Claude Code ran Claude Sonnet 4.6, Opus 4.8, Opus 5 and Opus 5.5 in turn
  over that period.
- The project's rules told the LLM not to use em dashes or decorative
  phrasing, so the corpus measures steered output. The rules do not mention
  the negated apposition, the zero object relative or the semicolon clause
  join.
- Spec pool: 602 documents from five public sources dated 2018 to 2021
  (Table 3: PEPs, IETF RFCs, Rust RFCs, RISC-V manual, OpenTitan).
- Same preprocessing for both corpora; a reading of 40 sentences per source
  found at most one with leftover non-prose text.
- Sources differ; the pool rate is the equal-weight mean of the five source
  rates, so the RFCs (56 percent of words) do not dominate.
- 36 of the author's pre-LLM specifications (about 80,000 words) serve as a
  check, reported in aggregate.
- The pool differs from arXiv bodies on 26 of 35 rates, so the baseline must
  come from the same register.

### 4.2 Likelihood ratios

- LR = rate in the LLM corpus divided by the pool rate; 1 means as often as
  human writers of specifications.
- 95% interval from 2,000 document resamples per corpus, sources resampled
  separately. Wide when findings are few or concentrated; asymmetric. It
  does not cover source choice, model choice or detector precision.
- An LR is reported only with at least 20 findings in each corpus.
- Levels come from the lower bound: med above 1, high at 3 or more.
- Precision affects the LR. Findings were read in random samples under a
  recorded seed and judged by Claude Code; totals only. LLM-side readings for
  18 of 23 rows; pool-side readings for the corrective contrast, the zero
  object relative and the mined patterns.
- The author labeled the 77 held-out human zero object relative findings
  blind to the LLM's judgments: first-pass agreement 69 of 77 (κ = 0.77).
  Seven of the eight disagreements came from an incomplete labeling rule;
  after resolution the labels differed on one finding, counted in Table 5
  with the author's label.
- Where pool findings are genuine less often, the LR understates overuse;
  ticfinder does not correct for this.

### 4.3 Published papers before and after LLMs

- The LLM corpus is one project; a second comparison uses many authors:
  arXiv `cs.AR` papers from 2018 to 2021 and from 2025 to 17 November 2026.
  One subfield and archive hold the register constant.
- 778 papers per window with usable LaTeX source; abstracts and bodies
  counted separately; math and citations masked.
- Measure: later rate divided by earlier rate, with resampled intervals;
  risen, fallen or flat at 20 findings per window. Not an LR.
- For the object relative, the zero-to-"that" ratio is compared between
  windows.

### 4.4 Labels from edit history

- An LR measures overuse; whether an editor wants a finding changed is a
  separate question, measured by labels.
- `harvest.py` compares the first committed draft of each blog post with the
  published version and labels each finding (Table 4: accepted, rewritten,
  deleted, open).
- prec* = rewritten / (rewritten + accepted); deleted findings are excluded.
  One editor's choices; a difflib threshold of 0.6 falls between two modes.
- Seven posts yield 132 accepted, 54 rewritten, 300 deleted, 8 open, with no
  separate annotation step.

### 4.5 Discipline

- Hypotheses and thresholds were recorded in advance and committed before
  their results; cut points were fixed in advance.
- Subtree mining used a discovery half; the held-out halves (35 LLM files,
  299 pool documents) were counted after the ranked list was frozen, so the
  selection could not inflate the mined LRs.
- Zero object relative guards were designed on one labeled set and scored on
  another. Failed hypotheses were recorded as null results and their code
  kept out.

## 5. Precision in human text

- A detector firing on human prose inflates the pool rate and conceals
  overuse. Initial pool readings showed three constructions firing on the
  normative language of specifications.

### 5.1 The corrective contrast in specifications

- Specifications use negated pairs that restrict, add or concede. Of 40
  random `not X but Y` pool findings: 23 restrictions, 6 concessions, 2
  additions.
- Test cases came first; the patterns, `af_less_than` and `neg_escalation`
  were narrowed. 14 of 15 genuine findings were kept; coordinated and cleft
  pool findings fell from 1,131 to 243.
- Afterwards 40 of 82 pool findings (49 percent) were genuine against 19 of
  20 in the LLM corpus. Remaining false positives are mostly concessive
  pairs. The LR is biased downward: on genuine findings alone it would be
  about twice as high. Zamaraeva et al. and Boggia report the same
  imbalance.

### 5.2 Guards for the zero object relative

- Nothing marks the start of a zero object relative. Before guards: 9 of 20
  pool and 6 of 80 earlier-window arXiv findings genuine.
- Six guards designed on one labeled set, evaluated on another (Table 5):
  73% of human false findings dropped, 91% of genuine kept; 97% of LLM
  genuine kept.
- After the guards: 15 of 20 pool findings genuine; LR 8.70 to 14.32; arXiv
  change 1.59 to 3.73.

### 5.3 What the readings show

- Patterns written from LLM text fire on human prose, above all on normative
  phrasing. Guards and narrowed patterns remove much of this. What remains
  inflates the human rate, so these LRs are, if anything, underestimates.

## 6. Beyond single findings

- Two extensions: density (clustering within a paragraph) and subtree mining
  (overused grammar without a list compiled in advance).

### 6.1 Density

- A paragraph is dense for a construction when k is 2 or more and the
  Poisson probability at the pool rate is 0.01 or less; the cut was fixed
  before labels were examined.
- `--density` marks dense findings, lists the paragraphs with the most
  excess findings, and draws a heat strip.

### 6.2 Subtree mining

- Manual detectors start from human review of LLM text; mining starts from
  both corpora and ends with candidates ranked by G².
- A subtree is two to four words with one root, each word as dependency
  label and part of speech; closed-class words keep the word.
- Counted on the discovery halves; a candidate needed 20 occurrences in 8 LLM
  documents and a higher LLM rate. The top 200 were recorded blind to the
  held-out and arXiv measurements.
- Table 6: 49 of the top 50 replicate on held-out documents; 37 of 49 rose in
  arXiv; 37 of 49 are not domain vocabulary.
- The author named four groups; all 13 of their subtrees replicated and rose
  in arXiv papers.

### 6.3 Detectors from mined shapes

- Three groups became constructions with seven patterns (Table 7, with
  examples from the LLM corpus); stacked clauses were left for later.
- Fixed phrases are excluded. Six patterns had 17 to 20 genuine of 20 in both
  corpora; `semicolon_join` about 89 percent in the pool and 81 percent in
  the LLM corpus. Similar precision, so no bias as in Section 5.1.
- Table 8: held-out LRs 6.42 to 11.31, all lower bounds above 4, all rose in
  arXiv; all six at high. `closing_it` has too few pool findings.
- The semicolon clause join rose most (3.05) and needs a parse. Earlier
  studies found fewer semicolons in AI text, but they counted all semicolons,
  in other genres and earlier models.

### 6.4 What mining cannot find

- The miner did not recover the zero object relative: it is defined by an
  absent word, and its core shape ranks 648th with 6 percent zero forms.
- Of ten manual patterns with 20 or more LLM findings, the miner recovered
  two (`af_rather_than`, `cc_parallel_sibling`); the others may span more
  than four words or depend on order and meaning.
- Mining finds short, frequent shapes; a person finds constructions defined
  by absence or meaning. Both end in a named construction with tests, a
  held-out LR and an arXiv check.

## 7. Results

- Overview: 7.1 LRs and held-out replication, 7.2 arXiv, 7.3 the object
  relative; mined constructions are in Section 6.

### 7.1 Likelihood ratios

- Table 9: manual constructions and patterns with 20 or more findings in both
  corpora, with LRs and arXiv change; Figure 1 plots the LRs.
- Largest: negated apposition 19.6, zero object relative 14.3. These
  understate the overuse because false matches are more common in the pool
  (negated apposition: 12 of 20 pool against 18 of 20 LLM genuine).
- In the LLM corpus the negated apposition dominates: 213 of 270 corrective
  contrasts, 6 coordinated.
- `BORROWED_RIGOUR`, `ABSTRACT_ADVERB` and `LLM_DICTION` measure vocabulary:
  4, 2 and 0 genuine of 20; their findings are a few domain terms.
- The em dash does not appear in the LLM corpus, consistent with the
  `pacino` rules and with reporting that an explicit prohibition eliminates
  em dashes in some current models [38].
- Table 10: the three largest pattern LRs on the held-out halves stay above 1
  and within their whole-corpus intervals, lower by up to one third, as
  expected when the largest are selected. Figure 2 adds the six mined
  patterns. The held-out halves are not unseen text for these detectors.

### 7.2 Published papers before and after LLMs

- The arXiv column measures a different population. Ten rows rose: six with
  an LR interval above 1, one (`ALTERNATIVE_FRAMING`) spanning 1, and three
  whose disagreement is consistent with the writing rules and domain terms.
- The negated apposition (5.01) and `rather than` (5.22) rose about fivefold,
  matching Zamaraeva et al.'s largest increases in NLP papers.
- Abstracts show the same direction; for eight of ten constructions the body
  ratio lies within the abstract interval, and the other two rose more in
  bodies (Figure 3).
- Figure 4: the two measures agree on direction but not on size; `rather
  than` has the largest rise and a modest LR; the negated apposition is high
  on both.

### 7.3 The object relative

- Clark, Martin and Mahowald [10] report overuse of object relatives without
  a relativizer and underuse of those with one.
- `OBJECT_RELATIVE` tests for a similar effect in the LLM corpus, the pool
  and the arXiv papers, with zero, "that" and auxiliary patterns (Table 11).
- Pool: no significant difference between the zero and "that" forms (32 and
  42 findings; ratio 1.03, 0.56 to 1.77). LLM corpus: 37 zero, 1 "that".
- arXiv: a significant shift toward the zero form, ratio 0.37 to 1.36, an
  increase by a factor of 3.73 (2.19 to 6.16); the zero form rose 2.52 times
  and the "that" form fell to 0.68.

### 7.4 Density on the blog drafts

- Dense paragraphs: 0.81 percent of pool, 0.66 percent of the author's
  pre-LLM specifications, 1.92 percent of the LLM corpus. `TRICOLON` and the
  corrective contrast separate the corpora most clearly.
- Table 12: prec* 1.00 in dense paragraphs against 0.61 elsewhere, a
  difference of 0.39 (0.25 to 0.53); the editor retained none of the dense
  findings.
- Dense paragraphs fell from 4.22 percent of draft paragraphs to 0.74 percent
  of final paragraphs, in 6 of 7 posts (Figure 5).
- The evidential base is thin: only 25 of 132 accepted findings could be
  assigned to a draft paragraph.

## 8. Discussion

- A large ratio shows a construction is typical of LLM drafts, not that an
  instance should be rewritten; Boggia [35] argues for calibration to the
  human rate. The negated apposition had 0 rewritten and 8 accepted findings
  in the blog edits.
- Licensing: a construction is a habit when nothing in its context licenses
  it. The first test (word recurrence) was null; checks will need to be
  specific to the role of each part.
- Density is a measurable proxy for part of an editor's judgment: none of 15
  dense findings retained against 25 of 64 elsewhere.

## 9. Future work

- Other models and writers: specifications from three vendors' models, RAID
  and M4 abstracts, `pacino` code comments, each against pre-LLM human text.
- Causes: whether Zamaraeva et al.'s preference account extends to the
  negated apposition and the zero object relative.
- Editor labels: new blog edits for the mined constructions, licensing and
  density.
- Stacked clauses: needs a construction and an LR.
- Parsing: a check with `en_core_web_trf`.
- Garden paths: a surprisal score to rank `TRAILING_LIGHT_VERB` findings.

## 10. Conclusion

- Generated prose could previously be checked only for grammar; the paper
  adds the rate of each named construction against human writing of the
  same register.
- 24 constructions; negated apposition 19.6 times and zero object relative
  14.3 times, stable on held-out documents; many rose in arXiv papers.
- Guards remove most zero object relative false findings and keep nearly all
  genuine ones. Subtree mining finds overused grammar from the data alone;
  detectors for three mined groups were written by hand, and six of their
  patterns occur 6.4 to 11.3 times on held-out documents.
- An editor receives named, located findings with measured rates and decides
  what to revise.

## Acknowledgments

- The text was edited with Claude Code (Claude Opus 5.5); no other
  language models were used.

## Data availability

- ticfinder, scripts, reports and blog labels under Apache 2.0 at
  github.com/uarchlabs/ticfinder; the README names the release.
- The LLM corpus and blog edit history are in the `pacino` repository, at the
  commit named in the README.
- The spec pool and arXiv papers are not redistributed; scripts rebuild them.
  The author's earlier specifications appear only in aggregate.
