# Article contents by section, paraphrased

Source: `notes/tf_article.md`, Section 1 to Data availability. Paraphrased
for a rewrite in the author's voice. Numbers, citations and section
references are kept as in the article.

## 1. Introduction

- You can check LLM-generated code: compile it and run the tests. You can't
  do the same for LLM-generated prose.
- The analogy: grammar is to prose what syntax is to code, and comprehension
  is to prose what testing is to code. LLM prose passes a grammar check the
  way generated code compiles. Whether a reader understands it is harder to
  judge.
- Hard-to-read code still runs. Hard-to-read prose fails at its only job.
  Reading difficulty is usually discussed as cognitive load [1].
- The paper looks at constructions that keep showing up in LLM prose and
  argues they make text harder to read. The object relative clause is the
  best-documented case [2].
- It shows how to detect these constructions and how to measure how much
  more often LLMs use them than people writing the same kind of document.
  The tool that does this is ticfinder.
- What an editor needs: which sentences have a construction, which one it
  is, and whether the draft uses it more than a person would.
- What exists today: AI detectors say how likely a text is machine-written,
  but don't say what the construction is or how common it is in human
  writing. Prose linters name what they find but only match strings, so
  they can't see a dropped "that" or a correction tucked into an appositive.
- ticfinder parses each sentence. 24 constructions cover many wordings
  through 28 syntactic and 161 lexical patterns. Code, tables and markup are
  masked out first.
- The human baseline is 602 specifications written 2018 to 2021. A second
  check uses arXiv computer architecture papers from before and after LLMs.
  Subtree mining finds more candidate constructions from the data
  alone, and detectors for three groups of them were then written by hand. Every hypothesis was
  written down before its test.
- Contributions:
  1. The design: named constructions with patterns underneath, masking that
     keeps character positions, and waivers that survive edits (Section 3).
  2. The measurement method: same-register human baseline, plus the
     before-and-after arXiv comparison (Section 4).
  3. The headline numbers: negated apposition at 19.6 times the human rate
     (14.7 to 26.2), zero object relative at 14.3 times (7.4 to 27.9)
     (Section 7).
  4. Mining: candidates come from the data alone, and detectors for three
     groups were written by hand. Six of their patterns run 6.4 to 11.3 times the human
     rate on held-out documents, and all six rose 1.31 to 3.05 times in arXiv
     papers (Section 6).

## 2. Background and theory

### 2.1 An example

- One sentence from a `pacino` spec [3] shows two of the constructions:
  "...the fetch port returns the slots being written, not the stored ones."
- "the entry the fetch port reads" is an object relative with "that" dropped:
  a zero object relative.
- "not the stored ones" corrects the noun before it: a negated apposition,
  one of four ways to write a corrective contrast.
- Both are normal English and people use them. The LLM specs use them 19.6
  and 14.3 times as often as human specs.

### 2.2 Constructions and processing cost

- Cognitive load is how much a task taxes working memory [1].
- Dependency locality [2]: the farther a word is from the word it attaches
  to, the more work it takes. That's why object relatives read slower than
  subject relatives: the reader holds the noun until the verb shows up.
- Dropping "that" can make it worse. With a full noun phrase as the clause
  subject, readers were faster when "that" was present [4]. The Section 2.1
  sentence is exactly that case.
- Surprisal [5, 6]: a word is harder the less predictable it is. But
  language-model surprisal underestimates garden-path costs [7] and puts the
  object-relative cost on the wrong word [6]. So text that a model finds
  predictable can still be hard to read at specific spots.
- Negation costs extra [8], unless the context sets it up [9]. A corrective
  contrast is fine when the reader might actually believe the thing being
  rejected; otherwise the reader has to invent it just to throw it out.
  ticfinder flags each one and lets the editor decide.
- Clark, Martin and Mahowald [10] found frontier models overuse features tied
  to reading difficulty. In conversation, most models drop "that" more often
  than people do; compared with paraphrases of their own output, models drop
  it more and keep it less.
- The paper's added argument: overuse has its own cost. A construction used
  many times more than normal pulls the reader's attention to the form.

### 2.3 Detecting machine-generated text

- Most work asks "did a model write this?" [11]: probability-based methods
  such as DetectGPT [12] and Binoculars [13], trained classifiers [14, 15],
  feature-based ones [16, 17], and watermarks [18].
- Some work at the sentence or token level: SeqXGPT [19], SemEval-2024 [20],
  GLTR [21].
- Benchmarks include RAID [22], M4 [23] and Defactify [24]. RAID and M4 have
  scientific abstracts and are a planned future test (Section 9).
- All of these answer the authorship question. ticfinder answers an editor's
  question: which constructions are overused here, and where. GLTR is the
  closest relative, but it works token by token.

### 2.4 Prose linters for LLM habits

- Vale style packages target LLM tells. The biggest, vale-ai-tells [25], is
  146 existence rules out of 170, mostly word lists and regexes. deslop [26]
  works the same way.
- They flag many of the same habits ticfinder measures (antithesis, borrowed
  rigor, hedges, em dashes, triads [27]). Different authors converging on the
  same list suggests the habits are real.
- String rules can't catch a construction defined by structure or by a
  missing word, and they report no rate and no human baseline.

### 2.5 Linguistic studies of LLM style

- A survey of 44 studies [28]: most measure whole-text averages, use one
  model family and one prompt, and none covers specifications. ticfinder
  counts individual constructions where they occur.
- Reinhart et al. [29] counted Biber's 66 features. Instruction-tuned models
  drift further from human rates (participial clauses 5.3 times,
  nominalizations 2.1 times). No specs, and none of their features matches
  the zero object relative, corrective contrast or semicolon join.
- Muñoz-Ortiz et al. [30] found slightly more relative clauses and fewer
  appositions in model news text. Their parser labels can't separate dropped
  "that" or negated appositions.
- The lesson: those models use negation and appositions less overall, yet the
  negated apposition runs at 19.6 times here. A broad category can go down
  while one construction inside it goes up.
- Vocabulary studies after LLMs: Kobak et al. [31] (13.5 percent of 2024
  PubMed abstracts), Liang et al. [32, 33]. This paper does the same
  before-and-after comparison for grammar.
- Zamaraeva et al. [34] used regexes on NLP papers: "rather than" up about
  seven times, "X, not Y" up about four times, 2019 to 2026. Their "X, not Y"
  lumps together two ticfinder patterns with different LRs.
- Boggia [35] measured three corrective forms in seven genres; 2.2 times in
  oratory and academic abstracts, 0.2 in informal Q&A, none significant after
  correction. The forms skip "X, not Y", which is most of what this paper
  finds.
- Shaib et al. [36] mined part-of-speech templates. The subtree miner here
  follows dependency links instead of word order, keeps apart shapes a
  template would merge ("every" on a subject at 11.31, on an object at 6.42),
  and ranks against human text instead of raw frequency.

## 3. Design of ticfinder

- Input is Markdown or plain text, parsed with spaCy `en_core_web_md` [37].
  Each finding has a construction, a line and a confidence level; each file
  gets rates per 1,000 words.

### 3.1 Constructions and patterns

- A construction is one rhetorical job done a recurring way, with a fixed id
  (upper case). A pattern detects one way of writing it (lower case). Users
  mute and count by construction; new wordings get new patterns under the
  old id.
- The corrective contrast has five patterns (Table 1). The additive "not only
  X but also Y" parses the same but has different precision, so it gets its
  own pattern. The general rule: split anything whose measured precision
  differs, so a user can mute it alone.
- 24 constructions: 21 written by hand (20 from habits seen in LLM drafts,
  plus `OBJECT_RELATIVE` to test a published claim) and 3 from mining.
- 14 are parse-based (28 patterns) and 10 are lexical (161 patterns). Parse
  patterns cover any wording; lexical ones match only listed words.
- Table 2 lists all 24 with examples.
- Each construction has a note saying what to check. None is wrong English;
  the editor decides.
- `OBJECT_RELATIVE` only matches subjects that start with a determiner, and
  scores each match 0 to 4 for load.
- A guard throws out a match in a context known to cause false hits. Guards
  were tested on human findings labeled before the guard existed.

### 3.2 Masking

- Code, tables, markup and figures are blanked with spaces before parsing.
  Character positions don't move, so line numbers stay right and word counts
  cover only prose.

### 3.3 Reporting

- Per file: word count, finding count, rate per 1,000 words, a count table,
  then each finding with line, text, pattern and id. HTML and JSON too.
- Confidence (low, med, high) comes from the LR when there's enough data,
  otherwise from judgment. Two exceptions stay at high: `PARTICIPIAL_TAIL`
  (the LLM corpus rules discouraged it, and it rose 3.5 times in arXiv) and
  `ABSTRACT_ADVERB` (its LLM findings are mostly domain terms).
- No document-level threshold. Optional density mode marks paragraphs where a
  construction piles up beyond chance (Section 6.1).

### 3.4 Waivers

- An editor can waive a finding they kept. The waiver hashes construction,
  pattern, text and sentence, not line numbers, so it survives unrelated
  edits; changing the sentence makes it stale.
- Code linters have similar suppressions. The waiver files double as a record
  of what the editor kept (Section 4.4).

## 4. Measurement method

- Corpora, LRs, the arXiv comparison, edit-history labels, and the ground
  rules.

### 4.1 Corpora

- LLM corpus: 70 `pacino` design, interface, verification and performance
  docs, drafted with Claude Code from May to November 2026 and revised by
  the author. 140,849 words after masking.
- The models over that period, in turn: Claude Sonnet 4.6, Opus 4.8, Opus 5
  and Opus 5.5.
- The project told the LLM not to use em dashes or decorative phrasing, so
  this is steered output. The rules say nothing about the negated apposition,
  zero object relative or semicolon join, which are among the biggest ratios.
- Spec pool: 602 docs from PEPs, IETF RFCs, Rust RFCs, the RISC-V manual and
  OpenTitan, all 2018 to 2021 (Table 3).
- Both go through the same cleanup. A spot check of 40 sentences per source
  found at most one non-prose leftover each.
- The sources differ in style, and RFCs are 56 percent of the words, so each
  source gets equal weight in the pool rate.
- 36 of the author's own pre-LLM specs (about 80,000 words) are a side check,
  reported only in aggregate.
- arXiv bodies from the same years differ from the pool on 26 of 35 rates. A
  baseline has to match the register.

### 4.2 Likelihood ratios

- LR = LLM rate over pool rate. 1 means "same as human spec writers".
- 95% intervals come from resampling documents 2,000 times. They're wide when
  findings are few or bunched in a few documents, and lopsided. They don't
  account for source choice, model choice or detector precision.
- No LR below 20 findings per corpus.
- Confidence: med if the lower bound is above 1, high if it's 3 or more.
- Precision matters. Random samples were read under a recorded seed and judged
  by Claude Code, totals only: LLM side for 18 of 23 rows, pool side for the
  corrective contrast, zero object relative and mined patterns.
- Check on the judge: the author labeled the 77 held-out human zero object
  relative hits without seeing Claude's labels. They agreed on 69 of 77
  (κ = 0.77). Seven of the eight disagreements came from an incomplete
  labeling rule; once settled, they differed on one hit, and Table 5 uses the
  author's label for it.
- When the pool has more false hits than the LLM corpus, the LR comes out too
  low. ticfinder doesn't correct for it.

### 4.3 Published papers before and after LLMs

- The LLM corpus is one project, so a second test uses many authors: arXiv
  `cs.AR` papers from 2018 to 2021 against 2025 to November 2026. Same
  subfield, same archive, same register.
- 778 papers per window with usable LaTeX. Abstracts and bodies counted
  separately.
- The measure is later rate over earlier rate, with intervals; at 20 findings
  per window a row is risen, fallen or flat. It is not an LR.
- For the object relative, the zero-to-"that" ratio is compared across the
  windows.

### 4.4 Labels from edit history

- LRs measure overuse. Whether an editor wants a finding changed is a
  different question.
- `harvest.py` compares each blog's first draft with the published version
  and labels each finding accepted, rewritten, deleted or open (Table 4).
- prec* = rewritten / (rewritten + accepted). Deleted sentences are left out.
  It's one editor's taste; the 0.6 similarity cut sits between two clear
  clusters.
- Seven posts: 132 accepted, 54 rewritten, 300 deleted, 8 open, with no
  separate labeling effort.

### 4.5 Discipline

- Hypotheses and pass/fail thresholds were committed before results.
- Mining ran on half the documents; the ranked list was frozen before the
  other half (35 LLM files, 299 pool docs) was counted, so picking winners
  couldn't inflate their LRs.
- The zero object relative guards were built on one labeled set and scored on
  another. Ideas that failed were recorded and their code left out.

## 5. Precision in human text

- If a detector fires on ordinary human prose, the pool rate goes up and real
  overuse gets hidden. Early pool readings caught three constructions firing
  on the normative language of specs.

### 5.1 The corrective contrast in specifications

- Specs use negated pairs that restrict, add or concede rather than correct.
  In 40 random pool hits: 23 restrictions, 6 concessions, 2 additions.
- Tests first, then the patterns (and `af_less_than`, `neg_escalation`) were
  tightened. 14 of 15 real hits survived; coordinated and cleft pool hits
  dropped from 1,131 to 243.
- After that, 40 of 82 pool hits (49 percent) were real against 19 of 20 in
  the LLM corpus. Most leftovers are concessions that parse like corrections.
  So the LR is too low; counting only real hits it would be about double.
  Zamaraeva et al. and Boggia see the same imbalance.

### 5.2 Guards for the zero object relative

- Nothing marks where a zero object relative starts, so look-alike word order
  matches. Before guards: 9 of 20 pool hits and 6 of 80 earlier arXiv hits
  were real.
- Six guards, built on one labeled set and checked on another (Table 5):
  dropped 73% of human false hits, kept 91% of human real hits and 97% of LLM
  real hits.
- After: 15 of 20 pool hits real. The LR went from 8.70 to 14.32 and the arXiv
  change from 1.59 to 3.73.

### 5.3 What the readings show

- Patterns written from LLM text misfire on human prose, mostly on normative
  phrasing. Guards and tighter patterns fix much of it. What's left still
  inflates the human rate, so these LRs are conservative.

## 6. Beyond single findings

- Two extensions: density (does a construction bunch up in a paragraph?) and
  mining (what grammar is overused that nobody listed?).

### 6.1 Density

- A paragraph is dense for a construction when it has at least two hits and
  the Poisson chance of that many at the pool rate is 1 percent or less. The
  cut was set before looking at labels.
- `--density` marks those hits, lists the worst paragraphs and draws a heat
  strip.

### 6.2 Subtree mining

- Hand-built detectors start from someone noticing a tic. Mining starts from
  the two corpora and ranks small dependency shapes by G².
- A subtree is two to four connected words with one root, recorded by
  dependency label and part of speech; small function words like "every" and
  "it" keep the word itself.
- Counted on the discovery halves: at least 20 hits in 8 LLM docs and a higher
  LLM rate. The top 200 were saved before any held-out or arXiv number was
  computed.
- Table 6: 49 of the top 50 replicated on held-out docs, 37 of 49 rose in
  arXiv, and 37 of 49 aren't just the author's domain vocabulary.
- The author grouped them into four sets; all 13 subtrees in those sets
  replicated and rose in arXiv.

### 6.3 Detectors from mined shapes

- Three groups became constructions with seven patterns (Table 7, with real
  LLM examples). Stacked clauses wait for later.
- Set phrases like "every time" and "no longer" are excluded. Six patterns
  read 17 to 20 real out of 20 in both corpora; `semicolon_join` about 89
  percent in the pool and 81 in the LLM corpus. Similar precision means no
  bias like the corrective contrast's.
- Table 8: held-out LRs from 6.42 to 11.31, every lower bound above 4, all
  rose in arXiv, all at high. `closing_it` has too few pool hits to measure.
- The semicolon join rose most in arXiv (3.05). It needs a parse, since
  semicolons also separate list items. Earlier studies saw fewer semicolons
  in AI text, but they counted every semicolon, in other genres, with older
  models.

### 6.4 What mining cannot find

- Mining missed the zero object relative: you can't mine a word that isn't
  there. Its base shape ranks 648th, and only 6 percent of that shape's hits
  are zero forms.
- Of ten hand-built patterns with 20 or more LLM hits, mining found two
  (`af_rather_than`, `cc_parallel_sibling`). The rest may be longer than four
  words or depend on order and meaning.
- So the two approaches complement each other: mining finds short frequent
  shapes, people find constructions defined by absence or meaning. Both end
  up as a named construction with tests, a held-out LR and an arXiv check.

## 7. Results

- 7.1 LRs and held-out replication, 7.2 arXiv, 7.3 the object relative. The
  mined constructions are covered in Section 6.

### 7.1 Likelihood ratios

- Table 9 lists the hand-built constructions and patterns with at least 20
  hits in both corpora, with LR and arXiv change. Figure 1 plots the LRs.
- Top two: negated apposition 19.6, zero object relative 14.3. Both are
  understated, because the pool has more false hits (negated apposition: 12
  of 20 real in the pool, 18 of 20 in the LLM corpus).
- The LLM corpus overwhelmingly uses the negated apposition form: 213 of 270
  corrective contrasts, only 6 "not X but Y".
- `BORROWED_RIGOUR`, `ABSTRACT_ADVERB` and `LLM_DICTION` really measure
  vocabulary: 4, 2 and 0 real out of 20, and their hits are a handful of
  domain terms ("idempotent", "mutually exclusive", "harness").
- No em dashes in the LLM corpus. That fits the `pacino` rules and recent
  reports that an explicit ban removes em dashes in some current models [38].
- Table 10: the top three LRs hold up on the held-out halves, staying inside
  their full-corpus intervals and dropping by up to a third, which is normal
  when you pick the biggest. Figure 2 adds the six mined patterns. These
  detectors were built on the full corpora, so the held-out halves aren't
  truly unseen.

### 7.2 Published papers before and after LLMs

- arXiv is a different population. Ten rows rose: six also have LRs above 1,
  `ALTERNATIVE_FRAMING`'s LR interval spans 1, and the other three are
  explained by the corpus rules and domain terms.
- The negated apposition (5.01) and "rather than" (5.22) rose about fivefold,
  the same two forms Zamaraeva et al. found rising most in NLP papers.
- Abstracts move the same way; for eight of ten constructions the body change
  falls inside the abstract interval, and the other two rose more in bodies
  (Figure 3).
- Figure 4: the two measures agree on direction, not on size. "rather than"
  rose most but has a modest LR; the negated apposition is high on both.

### 7.3 The object relative

- Clark, Martin and Mahowald [10] found models drop "that" more and keep it
  less.
- `OBJECT_RELATIVE` tests the same thing in specs and in arXiv, with zero,
  "that" and auxiliary patterns (Table 11).
- Human specs show no real preference (32 zero, 42 "that"; ratio 1.03, 0.56
  to 1.77). The LLM corpus: 37 zero, 1 "that".
- arXiv shifted toward dropping "that": the ratio went from 0.37 to 1.36, a
  3.73-times increase (2.19 to 6.16). Zero forms rose 2.52 times while "that"
  forms fell to 0.68 of their old rate.

### 7.4 Density on the blog drafts

- Dense paragraphs: 0.81 percent in the pool, 0.66 percent in the author's
  pre-LLM specs, 1.92 percent in the LLM corpus. `TRICOLON` and the corrective
  contrast show the biggest gap.
- Table 12: in dense paragraphs the editor kept none of the findings (prec*
  1.00) against 0.61 elsewhere, a gap of 0.39 (0.25 to 0.53).
- Dense paragraphs fell from 4.22 percent of draft paragraphs to 0.74 percent
  after editing, in 6 of 7 posts (Figure 5).
- The sample is small: only 25 of 132 accepted findings could be placed in a
  draft paragraph.

## 8. Discussion

- A high ratio means a construction is typical of LLM drafts. It doesn't mean
  any one instance needs rewriting. Boggia [35] makes the same point: aim for
  the human rate. The negated apposition, the most overused pattern, was kept
  every time in the blog edits (0 rewritten, 8 accepted).
- That leads to licensing: a construction is a tic only when nothing in the
  context justifies it. The first test (do the finding's words recur nearby?)
  failed, because technical prose repeats its vocabulary everywhere. A real
  check has to look at the specific parts: the rejected alternative, the list
  items, the trailing clause.
- Density gets at part of the editor's judgment: none of 15 findings in dense
  paragraphs were kept, against 25 of 64 elsewhere.

## 9. Future work

- Other models and writers: specs from three vendors' models, RAID and M4
  abstracts, and `pacino` code comments, each against pre-LLM human text.
- Causes: does Zamaraeva et al.'s preference-training explanation cover the
  negated apposition and zero object relative?
- Editor labels: new blog edits to label the mined constructions, test
  licensing and recheck density.
- Stacked clauses: still needs a construction and an LR.
- Parsing: try the transformer model `en_core_web_trf`.
- Garden paths: use surprisal to rank `TRAILING_LIGHT_VERB` findings.

## 10. Conclusion

- Prose could only be grammar-checked. This adds a measurable check: each
  named construction's rate against human writing of the same kind.
- 24 constructions. LLM specs use the negated apposition 19.6 times and the
  zero object relative 14.3 times as often as human specs, and both hold up
  on held-out documents. Many of the same constructions rose in arXiv papers.
- Tested guards remove most false zero object relative hits in human text
  and keep nearly all the real ones. Mining finds overused grammar from the
  data alone; detectors for three mined groups were written by hand, and six
  of their patterns run 6.4 to 11.3 times the human rate on held-out
  documents.
- The editor gets named, located findings with measured rates, and makes the
  call.

## Acknowledgments

- The text was edited with Claude Code (Claude Opus 5.5); no other
  language models were used.

## Data availability

- ticfinder, scripts, reports and blog labels: Apache 2.0 at
  github.com/uarchlabs/ticfinder, with the release named in the README.
- The LLM corpus and blog history: the `pacino` repo, at the commit named in
  the README.
- Spec pool and arXiv papers aren't redistributed; scripts rebuild them. The
  author's own earlier specs appear only in aggregate.
