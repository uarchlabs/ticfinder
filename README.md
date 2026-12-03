# ticfinder

Finds recurring LLM prose constructions in markdown or plain text, so a human
can decide what to cut.

ticfinder does not detect bad grammar. ticfinder looks for structural patterns
in legitimate English.  The premise is that these constructions *cluster* in LLM
generated prose, and the clustering is what breaks reader flow.

## Contents

- [1. Install](#1-install)
- [2. Use](#2-use)
- [3. What it looks for](#3-what-it-looks-for)
- [4. Output encoding](#4-output-encoding)
- [5. HTML report](#5-html-report)
- [6. Reading the output](#6-reading-the-output)
- [7. Interpreting the numbers](#7-interpreting-the-numbers)
- [8. Density](#8-density)
- [9. Working through a document](#9-working-through-a-document)
- [10. Waivers](#10-waivers)
  - [10.1 The waiver file](#101-the-waiver-file)
  - [10.2 Enabling and disabling](#102-enabling-and-disabling)
  - [10.3 Why ids are content hashes](#103-why-ids-are-content-hashes)
  - [10.4 Migrating waivers](#104-migrating-waivers)
- [11. When a rule is too noisy](#11-when-a-rule-is-too-noisy)
- [12. Skipping regions](#12-skipping-regions)
- [13. Phrase lists](#13-phrase-lists)
- [14. Adding a construction](#14-adding-a-construction)
  - [14.1 Constructions vs patterns](#141-constructions-vs-patterns)
- [15. Tests](#15-tests)
- [16. Known limits](#16-known-limits)
- [17. Reproducing the paper](#17-reproducing-the-paper)
  - [17.1 What is in the repository](#171-what-is-in-the-repository)
  - [17.2 What is elsewhere or not released](#172-what-is-elsewhere-or-not-released)
  - [17.3 Rebuilding](#173-rebuilding)

## 1. Install

```bash
pip install spacy
python3 -m spacy download en_core_web_md
pip install lemminflect      # optional: rewrite suggestions
```

With `lemminflect` installed, many `OBJECT_RELATIVE` findings carry a
suggested rewrite as a reduced passive, which puts the verb next to its
noun: `try: every variable assigned by the loops`. The suggestion is
printed under the finding, shown on its HTML card, and written as
`suggestion` in `--json` (an empty string when there is none). It is
not part of the fingerprint, so waivers are unaffected. No suggestion
is made when the verb ends in a preposition (`the file the logger
writes to`), when it has no natural passive (`has`, `contains`), or
when the `by` phrase would be long. Without `lemminflect` the findings
still report, with no suggestions. A suggestion is a starting point:
when the finding is not a real object relative, the suggestion reads
wrong too.

Use `md`, not `sm`. On `a bug wrapped in an excuse trenchcoat`, the small model
attaches `trenchcoat` as `advmod` of `excuse`, but `md` gets the compound right.
Parse quality is upstream of every structural detector. `en_core_web_trf` is
better still if you can afford the install.

## 2. Use

```bash
python3 ticfinder.py article.md
python3 ticfinder.py posts/*.md --stats
python3 ticfinder.py article.md --only CORRECTIVE_CONTRAST,PARTICIPIAL_TAIL
python3 ticfinder.py article.md --model sm     # sm/md/lg/trf shorthand
python3 ticfinder.py posts/*.md --json findings.json
python3 ticfinder.py posts/*.md --summary       # counts only, no findings
```

Findings are colour-coded by confidence: red = high, yellow = medium,
grey = low. Read the high ones, skim the rest.

Colour is ANSI escapes, and it switches off automatically when stdout is not a
terminal, so `> out.log` and `| less` come out clean. `NO_COLOR` and
`TERM=dumb` are honoured too. `--plain` forces it off, `--colour` forces it on.

Note that `--ascii` does *not* remove colour since escape codes are ASCII. The two flags do different jobs -- `--ascii` handles the text, `--plain`
handles the formatting.

## 3. What it looks for

Structural (dependency parse):

| id | what |
|---|---|
| `CORRECTIVE_CONTRAST` | rejects X, asserts Y: five surface forms |
| `ALTERNATIVE_FRAMING` | rather than / instead of / less…than |
| `NEG_ESCALATION` | didn't X, and couldn't have |
| `GAPPED_ANTITHESIS` | failed before the fix and passed after |
| `ABSTRACT_ADVERB` | structurally unable, fundamentally different |
| `EMPHATIC_REFLEXIVE` | the document itself |
| `PARTICIPIAL_TAIL` | `, making it easier to…` tacked on the end |
| `TRICOLON` | coordination of three or more |
| `DISGUISE_METAPHOR` | X wrapped in / wearing / masquerading as Y |
| `TRAILING_LIGHT_VERB` | the array write the last primitive made |
| `OBJECT_RELATIVE` | every variable (that) the loops assign |
| `SEMICOLON_JOIN` | two clauses joined by a semicolon with no linking word |
| `ABSOLUTE_QUANTIFIER` | `every` or `no` on a subject or object |
| `PRONOUN_REFERENCE` | a sentence that ends `verb it.`, or `its` on a subject |

Phrasal (token patterns, built in):

| id | what |
|---|---|
| `FRAME_MARKER` | throat-clearing, advance organizers |
| `HOLLOW_BOOSTER` | unearned assertions of importance |
| `CLOSER` | summative wrap-ups |
| `HEDGE_STACK` | two hedges on one claim |
| `EM_DASH` | split by function; pivot uses ranked high |

Word and phrase lists are not built in. They live in
`ticfinder-phrases.json`, which ships with six groups: `BORROWED_RIGOUR`,
`CONSULTANT_REGISTER`, `LLM_DICTION`, `EMPTY_FRAME`, `VAGUE_QUANTIFIER` and
`HOUSE_STYLE`. `HOUSE_STYLE` holds two of the author's own word
preferences. Edit or empty it to suit your own style.
See [13. Phrase lists](#13-phrase-lists).

## 4. Output encoding

By default output is UTF-8, and flagged em dashes appear as em dashes. Passing
argument `--ascii` for 7-bit output ticfinder's separators will also become ASCII and quoted source text is transliterated (em dash to `--`, curly quotes to straight, and so on). Any patterns that are not mapped are passed through.

ASCII mode also turns on automatically when `sys.stdout.encoding` isn't UTF-8.
Python sets that at startup and some environments leave it as ASCII, in which
case printing an em dash would crash the run.

`--json` always writes UTF-8 to disk; `--ascii` additionally sets
`ensure_ascii` so the file itself stays 7-bit.

## 5. HTML report

```bash
python3 ticfinder.py posts/*.md --html report/
```

Writes one self-contained HTML file per article: source on the left with
findings highlighted in place, list on the right. Each card in the right panel
carries the finding id and line number, so an id can be selected and pasted
straight into `--waive`. Click either side to jump to the other. Uncheck a
construction in the legend to hide it everywhere, which is how you read past a
noisy detector without editing config.

Highlight colour is reports confidence, rust = high, amber = medium,
grey = low.

Overlapping spans are resolved with highest confidence winning,
then longest. The header reports how many were suppressed, so a large number
there means two detectors are firing on the same text and one of them probably
should not be.

Single file, no JS dependencies, no network. Opens from `file://`.

## 6. Reading the output

Each file gets a header, an aligned count table sorted by frequency, then the
findings themselves. Output wraps to your terminal width (clamped 60-120), so
nothing runs off the screen or into a hard-to-read wrap.

Findings are **grouped by construction**, most frequent first, so each header
and note is printed only once. In positional order a note
reprints every time its construction recurs. In a real 3,500-word article
that is 21% of the whole report.

| flag | effect |
|---|---|
| `--compact` | one line per finding: id, line, construction, text |
| `--by-position` | document order instead of grouped |
| `--context` | show the surrounding sentence, windowed on the match |
| `--explain` | full note per construction, not just its first line |
| `--summary` | count table only, no findings |

By default only the first sentence of each note is shown; `--explain` gives the
rest. Context is off by default because file and line already point your editor
at it. When shown, the sentence is windowed *around* the match rather than
truncated from its start, so the flagged text stays visible.

If more than one file is passed to the tool a combined`ALL FILES` table is
printed at the end with percentage shares.  This view is useful to quickly
determine which constructions dominate your writing.

## 7. Interpreting the numbers

Most of what the tool flags is fine in isolation and only becomes a problem
when it repeats. One tricolon in an article is ordinary, but six is a pattern. The
count table and the `per_1000_words` figure in the header are reported to
distinguish occasional findings from a pattern of excessive occurrence.

There is no built-in threshold since a 'reasonable' rate depends on the
subject matter and the register. If you have writing from before you started
using an LLM, run the tool over it to get a baseline for your own prose.

Base rates also vary by document. On a technical article, six of eight
`ALTERNATIVE_FRAMING` hits were real choices between real options, and every
`CORRECTIVE_CONTRAST` survived the "was X actually claimed?" test. A domain
term can trip a detector on its own: `mutually exclusive` is `ABSTRACT_ADVERB`
and `by construction` is `BORROWED_RIGOUR`, and in a hardware document both
mean exactly what they say. A high count in one construction is a prompt to
read it, not evidence that it is wrong.

The waiver feature is offered to block reporting of structures that have
already been scanned and are acceptable.

`TRICOLON` is the clearest case of a construction that has to be read rather
than counted. Ordinary lists share the parse of a rhetorical tricolon, so every
coordination of three or more is reported and labelled by how list-like it
looks:

| label | meaning |
|---|---|
| `figure` | few enumeration signals; probably rhetorical |
| `list-like` | some signals |
| `enumeration` | several signals; probably an ordinary list |

The label comes from item count, determiners on the items, premodifiers, a cue
word in the lead-in (`conditions`, `formats`, `include`, `such as`), and
whether the members are short and of similar length. All three labels are
reported at medium confidence: in design and spec documents, each runs about
twice as often in LLM text as in human text (roadmap section 19). The label is
a hint, not a verdict.

Structural isomorphism was tried as a signal and removed. The classical
definition of isocolon is members of equal length and identical shape, and
ticfinder tried its own 55% POS-match threshold, but neither separates figure
from enumeration in technical prose: ordinary lists are parallel too -- that is
what makes them lists -- and POS mistags break identity for genuinely parallel
figures. The determiner and cue-word signals discriminate better.

A high `TRICOLON` count is expected rather than alarming. A 2026 study of
rhetorical miscalibration found tricolon to be the strongest single
differentiator between LLM and human writing (p < 0.001), at 7.13 per document
against 3.73 for human experts, and characterised it as structural filler
deployed independently of argumentative occasion.

`OBJECT_RELATIVE` and `TRAILING_LIGHT_VERB` report a verb that comes
at the end of its phrase, after the phrase's own subject, so the reader
holds a noun until the verb arrives. In "every variable the loops
assign", `variable` is what gets assigned, and `assign` comes after
`the loops`. This is an object relative clause: the noun it describes
is the object of the clause's verb. `zero_object_relative` finds the
form with no `that`, which frontier models use more than human writers
do (Clark et al. 2026, arXiv:2610.29162).
`that_object_relative` finds the form with `that` or `which`. Adding
`that` leaves the verb at the end, so it does not help the reader much.
It skips a `that` clause that states what a noun such as `rule` or
`claim` says, because that clause has no gap.
`aux_object_relative` finds the same clause when its verb follows
`does`, `did`, `can`, `could`, `will` or `would`, with or without
`not`: `a branch the table does not hold`.
`TRAILING_LIGHT_VERB` finds a phrase whose real action has become a
noun and whose last word is a light verb, an empty verb such as `made`
or `did`: `the array write the last primitive made`.

Each `OBJECT_RELATIVE` label carries a load from 0 to 4, one point for
each of: the noun follows a preposition, the noun is stacked on another
noun or is a verb used as a noun, the clause's subject is three or more
words, and the verb ends the clause. A short one with a pronoun subject
("the file you sent") is ordinary English and is not reported.

`zero_object_relative` reports at high confidence at every load. The
other `OBJECT_RELATIVE` patterns and `TRAILING_LIGHT_VERB` report at
low. In a reading of the pacino blogs, 16 of 20 `zero_object_relative`
findings were real object relatives. The zero form skips a match whose
verb is the sentence's main verb, or that opens with `which` or
`what`. With those checks, 15 of 20 of its findings in the human specs
are real, and it is about 14 times as common in LLM specs as in human
specs. The other patterns have too few findings in the LLM specs to
measure, so they stay at low. An earlier pattern for an `as` clause
with a missing object (`named as the planning documents use`) was
removed after no real case turned up in any corpus.

## 8. Density

```bash
python3 ticfinder.py article.md --density
python3 ticfinder.py posts/*.md --density --html report/
```

`--density` looks at where findings fall. A paragraph is a run of lines
of the masked text with no blank line between them, so a list or a table
counts as one paragraph. A paragraph is dense for a construction when it
holds two or more of its findings and that many would turn up by chance
at most 1% of the time in human writing of the same length. The chance
comes from a Poisson model at the construction's rate in the public spec
pool. The rates are in `tools/ticfinder-density-rates.json`, written from
`eval/spec-baseline-2026-11-29.json` by `eval/density.py rates`. At those
rates one tricolon in a 100-word paragraph is ordinary, and three are
not.

With the flag, each finding in a dense paragraph is marked `dense`, and
the report for each file ends with a tic load section. It gives the
number of dense paragraphs and up to five paragraphs with two or more
findings, ordered by load: findings over the number expected at the pool
rate. `--json` adds a `density` field to each finding and a `paragraphs`
list. The HTML report adds a heat strip with one band per paragraph and
outlines the findings in dense paragraphs.

The findings and their confidence are the same with the flag as without
it. Density counts waived findings as well. Waiving a finding leaves the
dense paragraphs as they were. Six constructions have no pool rate
and are never dense. The rates file lists the ones that have one.

In the blog edit history, findings in dense paragraphs were rewritten
more often. Of the findings that were rewritten or kept, all 15 in dense
paragraphs were rewritten, against 39 of 64 elsewhere (roadmap section
26). Under 1% of paragraphs in human specs are dense, against about 2%
in LLM-written specs.

## 9. Working through a document

Rewriting to clear a finding can create another one. Splitting a
`PARTICIPIAL_TAIL` into two sentences promotes whatever the tail contained
into a main clause, and a three-item list there becomes a `TRICOLON`. The
total can fall while a new finding appears, so **compare the finding set
between runs, not the count.** `--compact` output diffs well for this.

Because a finding id covers the sentence containing the match, rewriting a
sentence retires its id and any waiver written against it. Waiving as you go
therefore leaves stale entries behind. Work through the document first, one
construction at a time, and take the waive list from a single clean run at
the end.

## 10. Waivers

Each finding is assigned a short id. After reviewing a document and correcting
what needs correcting, the remaining findings can be waived:

```bash
./tools/tic_finder.py posts/BLOG_bpu_13.md --waive 46df5f,b695e7
```

Waived findings are hidden on later runs, so the reported count is the number
of findings not yet reviewed. A count of zero means every finding in the
document has been either corrected or waived.

```
posts/BLOG_bpu_13.md
  1,240 words * 4 findings (3.2 per 1k words)
  3 waived, 1 stale (no longer in the text) [posts/BLOG_bpu_13.waivers.json]
```

| flag | effect |
|---|---|
| `--waive IDS` | waive by id, or `all` for everything shown |
| `--unwaive IDS` | remove waivers, or `all` |
| `--show-waived` | include waived findings in output |
| `--waiver-dir DIR` | keep waiver files in DIR instead of beside the source |
| `--waiver-file F` | explicit path; single input file only |
| `--no-waivers` | ignore waiver files entirely |
| `--gen-waivers [STATE]` | write a waiver file covering every finding, `enabled` (default) or `disabled` |
| `--prune-stale` | drop waivers whose text is gone from the document |

The waiver path is derived from the source stem -- `BLOG_bpu_13.md` becomes
`BLOG_bpu_13.waivers.json`. 

`--gen-waivers` writes a waiver file covering every finding currently
reported, which is the quickest way to establish a baseline on a document you
have already reviewed elsewhere. `--gen-waivers disabled` writes the same file
with every entry inactive, which gives you the full list to work through
without suppressing anything yet. It refuses to run if the waiver file exists,
exiting non-zero without writing anything -- including when several files are
passed and only one of them already has a waiver file, so a batch run never
half-completes. It honours `--only`, `--off`, `--waiver-dir` and
`--waiver-file`, and cannot be combined with `--waive`, `--unwaive` or
`--no-waivers`. To add to an existing file, use `--waive all` instead.

### 10.1 The waiver file

```json
{
  "generated_by": "ticfinder",
  "source": "posts/BLOG_bpu_13.md",
  "waivers": {
    "46df5f": {
      "construction": "TRICOLON",
      "line_when_waived": 1,
      "pattern": "tricolon",
      "text": "fast, correct, and easy to extend"
    },
    "b695e7": {
      "construction": "BORROWED_RIGOUR",
      "line_when_waived": 4,
      "pattern": "",
      "text": "ground truth"
    }
  }
}
```

### 10.2 Enabling and disabling

Each entry carries an `enabled` flag. A waiver suppresses its finding only
while the flag is true; set it to `false` and the finding reports again, but
the entry stays in the file with its id, text and line intact. Flipping the
flag is a one-character edit, which makes it the cheapest way to re-examine a
decision without losing the record of having made it.

An entry with no `enabled` field counts as enabled, so waiver files written
before the field existed keep working unchanged.

Disabled entries are still tracked: the header reports how many are disabled,
and a disabled waiver whose text has since disappeared is still reported as
stale.

Only the keys of `waivers` are used for matching. They are the finding ids, and
nothing else in the file affects whether a waiver applies.  Everything inside
each entry is there so the file is readable six months later: `construction`
and `pattern` say which rule fired, `text` shows what was waived, and
`line_when_waived` records where it was at the time. That line number is
**not** used for matching and will go stale as the document changes. The line
number assists in locating the finding during interactive edits.

Entries are written in line order, so the file reads in the same sequence as
the document. Within a line the order is by id, so a resave that changes
nothing produces an identical file and the diff stays clean.

`source` is checked on file load and issues a warning on mismatch.  `pattern`
names the specific detector that produced the finding.

For constructions that have more than one detector, the pattern field indicates
the detector. For example `CORRECTIVE_CONTRAST` has four detectors, the pattern
field can be used to distinguish `cc_cleft` from `cc_parallel_sibling`, etc.. 

Findings that come from a phrase list have no detector function behind them, so
the field is empty.

If every waiver is removed with `--unwaive`, the file is rewritten with an
empty `waivers` object. A file with no waivers records that
the document was reviewed. A missing file means it never was.

Waiver files are only created or modified by `--waive` and `--unwaive`. A
normal run reads them and writes nothing.

### 10.3 Why ids are content hashes

The id hashes the construction, pattern, matched text and surrounding
sentence; with whitespace-normalised. The has excludes line and character
offsets, so:

- editing one paragraph does not invalidate waivers in another
- rewrapping a paragraph retains its waivers
- ensures changing a flagged sentence **does** drop the waiver

Waivers whose text has disappeared are reported as **stale** to avoid
accumulation of old waivers. Each one is listed with its id, the construction,
the line it was waived at and the text that was waived:

```
posts/BLOG_bpu_13.md
  1,240 words * 4 findings (3.2 per 1k words)
  3 waived, 2 stale (no longer in the text) [posts/BLOG_bpu_13.waivers.json]
    0416fb  was L5   FRAME_MARKER: It is worth noting
    46df5f  was L1   TRICOLON: fast, correct, and easy to extend
```

The id is what `--unwaive` takes, so a stale entry can be removed without
opening the file. `--prune-stale` drops all of them in one pass.

Stale entries are never removed automatically. A waiver goes stale because the
sentence changed, and that is either a rewrite worth recording or an accidental
revert worth noticing; the tool cannot tell which.

### 10.4 Migrating waivers

Two changes alter the id of a finding whose text did not change, so its
waiver shows as stale:

- ids written before TF-001 hashed only the first 240 characters of the
  sentence
- a pattern was renamed or split. The id hashes the pattern name. TF-007
  split `af_rather_instead` into `af_rather_than` and `af_instead_of`, so
  each of its findings has a new id

`RENAMED_PATTERNS` in `ticfinder.py` maps each new pattern name to the old
one. A normal run counts the waivers held under an old-style id and reports
the count. It writes nothing. `--migrate-waivers` rekeys them in the
waiver file and prints each one it moved. An entry whose `pattern` field held
the old name gets the new name.

```
./tools/ticfinder.py --waiver-dir waivers --migrate-waivers posts/*.md
```

Check the printed sentences after a migration from the 240-character ids,
since an edit past that point was not detected before.

The waiver file records the source path it was written for and warns on
mismatch. This covers the case where two directories hold the same filename.

## 11. When a rule is too noisy

Three levers, in order of bluntness.

**Mute an id.** `--off ALTERNATIVE_FRAMING` drops it entirely. Repeatable as a
comma list.

**Mute one pattern.** `--off af_less_than` drops a single pattern and leaves
the rest of its construction working.

**Find out what to mute.** `--patterns` reports hits per pattern rather than
per construction. A pattern with a large share is the first thing to check
when the tool feels noisy.

Patterns can carry their own confidence, overriding their construction's,
because base rates inside one rhetorical family vary enormously. `not X but Y`
is rare and diagnostic; a bare `rather than` is ordinary English. Reporting
them at the same confidence makes the good rules look unreliable.

That is also why `rather than` / `instead of` / `less...than` live under
`ALTERNATIVE_FRAMING` rather than `CORRECTIVE_CONTRAST`. Same rhetorical
family, completely different base rate. **Group ids by precision, not by
rhetorical neatness** -- an id is the unit you mute, so anything you would want
to mute separately needs its own id.

## 12. Skipping regions

There are pragmas which enable and disables ticfinder matching:

```markdown
<!-- ticfinder_off -->
*Jeff Nye is a microprocessor architect with 35 years of experience spanning
performance modeling, RTL implementation, and architecture...*
<!-- ticfinder_on -->
```

Everything between the markers is invisible to the tool: no findings, and the
text does not count toward the per-1000-word denominator either. Line numbers
outside the region stay correct, because the region is blanked in place rather
than removed.

`<!-- ticfinder_skip -->` skips just the next blank-line-delimited block, which
is less typing for a single paragraph. An unclosed `ticfinder_off` runs to the
end of the file -- useful when all your boilerplate is at the bottom.

`ticfinder_off`, `ticfinder-off` and `ticfinder off` are all accepted, in any
case. The header reports how many regions were skipped.

Suppression is all-or-nothing for a region. There is no way to disable a single
construction inside a fence; use `--off` for that.

## 13. Phrase lists

Word and phrase lists live in an external JSON file. Place a 
`ticfinder-phrases.json` in the working directory or beside the script and it
is picked up automatically; `--phrases FILE` overrides (repeatable),
`--no-phrases` disables.

```json
{"constructions": [
  {"id": "BORROWED_RIGOUR",
   "label": "Borrowed technical rigour",
   "note": "Ask whether the technical sense is actually intended.",
   "confidence": "low",
   "match_lemma": false,
   "phrases": ["ground truth", "threat model", "non-trivial"]}
]}
```

Two shorthands are accepted: a bare list of strings (everything becomes
`OVERUSED_PHRASE`), or a mapping of id to phrase list.

`match_lemma: true` matches inflected forms, so `leverage` also catches
`leveraged` and `leveraging`. It costs a full parse of each phrase at startup,
so use it for single words and leave it off for fixed multi-word phrases.

An entry in `phrases` is a string or an object. The object sets a confidence
for one phrase, or for single word forms of it:

```json
"phrases": [
  "paradigm",
  {"phrase": "landscape", "confidence": "med"},
  {"phrase": "leverage", "forms": {"leverages": "med", "leveraging": "med"}}
]
```

`confidence` applies to every match of the phrase. `forms` maps a matched
text, lowercased, to a level, which is how one lemma entry gives `leverages`
a different level from `leverage`. A form not in `forms` takes the phrase's
`confidence`, and a phrase without one takes the construction's. Levels are
`high`, `med` and `low`. An unknown key, an empty phrase, a bad level or a
`forms` value that is not a mapping stops the load with an error. The
confidence does not enter the finding's id, so changing a level keeps every
waiver.

Phrases are best grouped by why they are a problem rather than alphabetically.
Each group becomes its own construction id, with its own row in the summary and
its own mute, so the grouping determines what can be acted on. The shipped file
defines five: `BORROWED_RIGOUR`, `CONSULTANT_REGISTER`, `LLM_DICTION`,
`EMPTY_FRAME`, and `VAGUE_QUANTIFIER`.

## 14. Adding a construction

Structural ones are a function returning `(span, subtype)` pairs:

```python
@construction("MY_TIC", "Human-readable label",
              "What to check before cutting it.", "high")
def my_tic(doc, nlp):
    out = []
    for tok in doc:
        if tok.dep_ == "advcl" and tok.lemma_ == "suggest":
            out.append((doc[tok.left_edge.i:tok.right_edge.i + 1], "variant"))
    return out
```

A third element sets the confidence for that finding alone, overriding the
construction's. This is how `PARTICIPIAL_TAIL` reports a tail whose verb is
`use` at `med`, one level under its own `high`. A lemma missing from the table
gives `None`, which keeps the construction's level:

```python
    out.append((span, tok.lemma_, PT_LEMMA_CONFIDENCE.get(tok.lemma_)))
```

Phrasal ones are entries in `PHRASE_PATTERNS` using spaCy `Matcher` syntax,
though a phrase list in JSON is usually the better home for a word list.

### 14.1 Constructions vs patterns

A **construction** is a rhetorical move with a stable id. A **pattern** is one
executable query that finds one of its surface forms. One construction owns
many patterns:

```python
@construction("CORRECTIVE_CONTRAST", "Corrective contrast", "...", "high")
def cc_coordinated(doc, nlp): ...      # not X but Y

@pattern("CORRECTIVE_CONTRAST")
def cc_parallel_sibling(doc, nlp): ... # X, not Y
```

`CORRECTIVE_CONTRAST` currently has five patterns. Four cover the same
corrective move, which parses four different ways: coordinated with `but`, a
two-clause cleft (including across a sentence boundary), asyndetic sibling
phrases and negated apposition. The fifth pattern, `cc_additive`, matches the
additive form of the coordinated pattern, which adds to the first term and has
its own precision. Findings report which pattern fired in brackets, so a subtype that
turns out to be noisy can be removed without touching the id.

`@pattern` takes an optional confidence applying to every finding it produces:

```python
@pattern("TRICOLON", confidence="med")
def tricolon_parataxis(doc, nlp): ...
```

Two rules worth keeping:
- The **note** field says what to check, not "this is bad". Every construction
  is legitimate somewhere.
- One construction, many patterns. When surface forms drift, add patterns and
  keep the id. The id is what you report on and what you mute.

## 15. Tests

```bash
./tests.py              # everything
./tests.py detectors    # one section
./tests.py -v           # show every check, not just failures
```

Exits non-zero on failure, so it works as a make target or pre-commit hook.
Six sections:

| section | what it protects |
|---|---|
| `registry` | every construction and pattern is still wired up |
| `detectors` | labelled cases: does each construction fire where it should |
| `masking` | offsets preserved, right regions blanked, pragmas honoured |
| `spans` | no detector emits an inverted, empty or zero-width span |
| `waivers` | ids survive edits and reflowing elsewhere in the document |
| `cli` | flags parse, widths respected, HTML marks do not nest |

`detectors` is the section that matters. Each row is a construction, an
expected yes or no, and a sentence. Both halves earn their place: the negative
cases are what stop a detector being loosened until it fires on ordinary
English. When a miss or a false positive turns up in real writing, add the
sentence as a row before changing any code.

`registry` exists because a careless edit once deleted three constructions
silently. The tool ran fine and simply stopped reporting them.

<!-- ticfinder_off -->
![Ticfinder Screenshot](images/ticfinder.png)
<!-- ticfinder_on -->

## 16. Known limits

<!-- ticfinder_off -->
- Markdown masking blanks code blocks, link targets, tables, blockquotes
  and HTML, preserving offsets so line numbers stay accurate. Inline code is
  the exception: only its backticks are removed and the content is kept,
  because blanking an identifier mid-sentence left a hole the parser read
  across and invented coordinations that were not in the source. A finding
  lying entirely inside inline code is then dropped, so naming a construction
  as `not X but Y` does not flag it; one that straddles the boundary still
  reports.
- Code-line masking blanks lines outside code blocks that read as code:
  lines dense with code punctuation, whole-line comments (`//`, `/* */`,
  `--`, `;`, and `#` in plain text), preprocessor lines, assembly,
  bit-encoding rows, pseudocode and assignments. Offsets are preserved as
  above. Prose written as comment lines is blanked with the code, and a
  line holding one identifier, or a line of XML, JSON or a hex dump, is
  still read as prose. In a check of 40 lines this masker newly blanked in
  the author's specifications, 39 were code, and of 40 kept lines that
  show a code signal, 8 are code. `--no-code-mask` turns this layer off
  and keeps the markdown masking.
- Quoted text is not suppressed. `"this is not a bug but a feature"` reports,
  because quotation marks do too many jobs to read as a mention marker. Use
  backticks when naming a construction, or fence a long quotation with
  `ticfinder_off`.
- `TRICOLON` and the phrase-list constructions are noisy by design; they are
  rate signals.
- The `--density` rates come from design and specification documents. Blog
  drafts run higher for several constructions: `ALTERNATIVE_FRAMING` at
  about 5.6 times the pool rate and `TRICOLON` at about 2.2 times. More
  blog paragraphs are then dense than the 1% level suggests, and some of
  that is the register of a blog, which the test cannot tell apart from
  LLM drafting. The blog result rests on 25 kept findings measured in the
  draft.
- Licensing checks are not implemented. `CORRECTIVE_CONTRAST` cannot yet tell
  you whether X was ever actually claimed earlier in the document. That check
  is the obvious next thing to build and the thing that would most improve
  precision.
<!-- ticfinder_on -->

## 17. Reproducing the paper

The paper "Measuring LLM writing habits in technical prose" reports
measurements made with ticfinder. The release that matches the paper is
**[release tag to be added]**. Check out that tag to get the code that
produced its numbers. Later commits may change detectors, levels or
counts.

### 17.1 What is in the repository

| paper section | report or data |
|---|---|
| 4.1, 6: editor labels | `eval/labels.jsonl`, `eval/harvest-summary.json` |
| 4.2: spec pool rates | `eval/spec-baseline-2026-11-30.md` and `.json` |
| 5, Tables 1 and 2: likelihood ratios, held-out | `eval/llm-lr-2026-12-03.md` and `.json` |
| 5.2, 5.3: arXiv before and after | `eval/arxiv-bodies-full-2026-11-30.md` and `.json` |
| 7: precision readings and guards | `eval/TICFINDER_ROADMAP.md`, sections 17, 18 and 23 (counts only) |
| 8.1: density | `eval/density-2026-11-29.md` and `.json` |
| 8.2, 8.3: subtree mining and mined detectors | `eval/mine-2026-11-30.md` and `.json`, `eval/llm-lr-2026-12-03.md` |

Each report names the ticfinder version (`tools/ticfinder.py` sha256)
its tables were written with. `eval/TICFINDER_ROADMAP.md` records each
step: the hypotheses fixed before the run, the results, and the null
results.

### 17.2 What is elsewhere or not released

| data | where | how to get it |
|---|---|---|
| LLM corpus: 70 specification files | `pacino` at commit f88a61b, https://github.com/uarchlabs/pacino | `eval/llm_specs.py survey` reads the kept files from git at the pin |
| blog drafts and edits | `pacino` history | `eval/harvest.py` (see below) |
| spec pool: 602 documents from PEPs, IETF RFCs, Rust RFCs, the RISC-V manuals and OpenTitan | public sources, not redistributed | `eval/spec_baseline.py fetch` |
| arXiv `cs.AR` abstracts and LaTeX sources | arXiv, not redistributed (mixed licenses) | `eval/arxiv_rates.py fetch`, then `eval/arxiv_bodies.py fetch --want all --sample-name full` |
| the author's pre-LLM specifications | private | not available; the paper reports aggregates only |
| sentences read in precision checks | `private/`, git-ignored | not available; they quote third-party and private text |

Fetched corpora and per-document tables go under `private/`, which git
ignores.

### 17.3 Rebuilding

Each `eval/` script prints its subcommands with `-h`. In outline:

```bash
. tools/setup.sh                      # sets PACINO and other variables
make regress                          # tests, including the eval selftests

python3 eval/spec_baseline.py fetch    # spec pool
python3 eval/spec_baseline.py analyse
python3 eval/arxiv_rates.py fetch      # arXiv abstracts and ids
python3 eval/arxiv_bodies.py fetch --want all --sample-name full
python3 eval/arxiv_bodies.py analyse --sample-name full --seed 8008 --json
python3 eval/llm_specs.py survey       # LLM corpus from pacino
python3 eval/llm_specs.py analyse
python3 eval/harvest.py $PACINO --waiver-dir waivers --docs <blogs> \
    --out private/tf019/harvest-labels.jsonl

python3 eval/mine.py count pool --any-version     # subtree mining
python3 eval/mine.py count author --any-version
python3 eval/mine.py count llm --any-version
python3 eval/mine.py rank                         # writes the frozen list
python3 eval/mine.py count arxiv --any-version    # frozen candidates only
python3 eval/mine.py report

python3 eval/density.py analyse pool --any-version   # density
python3 eval/density.py analyse author --any-version
python3 eval/density.py analyse llm --any-version
python3 eval/density.py harvest --any-version
python3 eval/density.py report --out OUT.md --json OUT.json
```

`mine.py` and `density.py` check that ticfinder is at the version
their reports were made with, and `--any-version` runs them at a later
one. `mine.py rank` refuses to overwrite an existing candidate list
unless given `--force`. The arXiv count reads the bodies fetched above and counts only the
subtrees in the frozen list, so it runs after `rank`.

The blog list for `harvest.py` is in `eval/TICFINDER_ROADMAP.md`,
section 4. The full arXiv run downloads about 1,800 source archives and
takes several hours on one core.

A report can be rebuilt from stored tables without a rerun:
`analyse --report-only --table-sha SHA` reads tables written by an
earlier ticfinder version, and `eval/jsoncheck.py` checks that a
report's JSON matches its markdown. Some scripts pin the version of
the tables they read and need `--any-version` at a later ticfinder.
`planning/PROJECT_STATUS.md` lists the current pins.
