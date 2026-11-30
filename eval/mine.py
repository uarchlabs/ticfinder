#!/usr/bin/env python3
"""Dependency-subtree mining over the spec pool and the LLM corpus
(roadmap 5.5, TF-020).

  selftest   synthetic rows on spaCy Docs built with fixed heads, labels
             and tags (no parse): node labels, subtree enumeration at
             sizes 2 to 4, direction marks, canonical strings, the split,
             the equal-weight rate ratio, G2, the support rule, folding
             and recovery.
  count CORPUS
             parse one corpus (pool, author, llm or arxiv) and write its
             per-document subtree table under private/mine/: document
             id, split, words and occurrences per subtree string. No
             text. For llm, also ticfinder's finding spans and the token
             offsets of each occurrence of a supported subtree. For
             arxiv, only the subtrees of the frozen candidate list.
  rank       the discovery ranking from the discovery halves, folded into
             representatives; writes the frozen candidate list (top 200
             representatives) to private/mine/candidates.json. Refuses to
             overwrite it.
  report     held-out ratios, the author's rates, recovery, and the arXiv
             ratios when the arXiv table exists: eval/mine-<date>.md and
             .json.
  review     private/tf020/review.md: the replicated top-50 candidates
             with 5 example sentences each from the LLM corpus.

The miner (fixed in prompts/TF-020.md before any rank was seen):

  text       each document prepared as its corpus script prepares it,
             masked with tf.mask_markdown() as tf.analyse() does, parsed
             whole with en_core_web_md (ticfinder's load_model). Whitespace
             tokens are dropped; a sentence with no is_alpha token is
             skipped. Words are is_alpha tokens.
  node       dep:POS (coarse UPOS). Closed classes (DET ADP AUX PRON CCONJ
             SCONJ PART PUNCT) add the lowercased lemma: dep:POS:lemma.
             The secondary reading ("abstract") never adds the lemma.
  subtree    2 to 4 tokens of one sentence with one root, every other
             token's head in the set. Children are marked < (before the
             head) or > (after) and sorted by their marked strings:
             label(<child, >child, ...).
  split      per corpus (the pool within each source), documents sorted
             by sha256("20020:" + id); the first ceil(n/2) are discovery,
             the rest held-out.
  ratio      LLM rate over the pool's equal-weight rate (mean of the five
             source rates), per 1,000 words.
  support    >= 20 occurrences in >= 8 documents of the LLM discovery half
             and a discovery ratio above 1.
  ranking    G2 of LLM discovery against pool discovery, pooled counts.
  folding    walking down the ranking, a candidate folds into the first
             higher-ranked representative that holds the root token of 80%
             or more of its LLM discovery occurrences.
  recovery   a candidate recovers a ticfinder pattern when >= 50% of its
             LLM occurrences (both halves) have a token inside a finding
             span of the pattern and >= 25% of the pattern's LLM findings
             contain one of its occurrences (every token inside the span).
  held-out   the ratio on the held-out halves, 95% bootstrap interval over
             documents, seed 20020, 2,000 draws; replicates when the lower
             end is above 1.
  arXiv      post-window over pre-window rate in arXiv cs.AR bodies,
             bootstrap over papers, the same seed and draws.
  domain     the author's rate is at least half the LLM-corpus rate.
"""

import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse          # noqa: E402
import gzip              # noqa: E402
import hashlib           # noqa: E402
import json              # noqa: E402
import math              # noqa: E402
import random            # noqa: E402
import sys               # noqa: E402
import time              # noqa: E402
from collections import Counter, defaultdict   # noqa: E402
from pathlib import Path                        # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

TF_PIN = "b52f0200c5c9"          # ticfinder at ec8fbdc (TF-019)
OUT = ROOT / "private" / "mine"
SUMS = OUT / "sha256sums.txt"
CANDIDATES = OUT / "candidates.json"
REVIEW = ROOT / "private" / "tf020" / "review.md"
CORPORA = ("pool", "author", "llm", "arxiv")
READINGS = ("primary", "abstract")
SOURCES = ["peps", "ietf", "rust", "riscv", "opentitan"]

SEED = 20020
DRAWS = 2000
MIN_SIZE, MAX_SIZE = 2, 4
CLOSED = {"DET", "ADP", "AUX", "PRON", "CCONJ", "SCONJ", "PART", "PUNCT"}
SUPPORT_N = 20
SUPPORT_DOCS = 8
FOLD_SHARE = 0.8
REC_OCC = 0.5
REC_FIND = 0.25
TOP_FROZEN = 200
TOP_H1 = 100
TOP_H = 50
H2_NEED = 25
H3_MIN = 10
DOMAIN_SHARE = 0.5
EXAMPLES = 5
PATTERN_MIN = 20                 # H1 secondary: patterns with this many


def settings():
    return {"seed": SEED, "draws": DRAWS, "sizes": [MIN_SIZE, MAX_SIZE],
            "closed_classes": sorted(CLOSED), "support_n": SUPPORT_N,
            "support_docs": SUPPORT_DOCS, "fold_share": FOLD_SHARE,
            "recovery_occurrences": REC_OCC, "recovery_findings": REC_FIND,
            "frozen": TOP_FROZEN, "model": "en_core_web_md",
            "pool_used": "equal"}


# ---------------------------------------------------------------- miner

def node_label(tok, lemma=True):
    """dep:POS, plus :lemma for a closed-class token when lemma is set."""
    lab = f"{tok.dep_}:{tok.pos_}"
    if lemma and tok.pos_ in CLOSED:
        lab += ":" + tok.lemma_.lower()
    return lab


def _build(label, kids):
    return label if not kids else f"{label}({', '.join(sorted(kids))})"


def subtrees(doc):
    """Every subtree of 2 to 4 tokens in the doc, as (primary string,
    abstract string, token indices with the root first)."""
    out = []
    for sent in doc.sents:
        if not any(t.is_alpha for t in sent):
            continue
        lo, hi = sent.start, sent.end
        toks = [t for t in sent if not t.is_space]
        lab = {t.i: (node_label(t), node_label(t, False)) for t in toks}
        depth = {}

        def dep(t):
            d, x, seen = 0, t, []
            while x.head.i != x.i and lo <= x.head.i < hi:
                if x.i in depth:
                    break
                seen.append(x)
                x = x.head
            base = depth.get(x.i, 0)
            for k, y in enumerate(reversed(seen), 1):
                depth[y.i] = base + k
            depth.setdefault(x.i, base)
            return depth[t.i]
        order = sorted((t for t in toks if t.i in lab), key=lambda t: -dep(t))
        rooted = {}
        for t in order:
            lp, la = lab[t.i]
            parts = [(1, [], [], (t.i,))]
            for c in t.children:
                if c.i not in rooted:
                    continue
                m = "<" if c.i < t.i else ">"
                new = []
                for s, kp, ka, tk in parts:
                    for k, cp, ca, ct in rooted[c.i]:
                        if s + k <= MAX_SIZE:
                            new.append((s + k, kp + [m + cp], ka + [m + ca],
                                        tk + ct))
                parts += new
            mine = [(s, _build(lp, kp), _build(la, ka), tk)
                    for s, kp, ka, tk in parts]
            rooted[t.i] = [x for x in mine if x[0] < MAX_SIZE]
            out.extend((p, a, tk) for s, p, a, tk in mine if s >= MIN_SIZE)
    return out


def doc_words(doc):
    return sum(1 for t in doc if t.is_alpha)


def split_key(i, seed=SEED):
    return hashlib.sha256(f"{seed}:{i}".encode("utf-8")).hexdigest()


def split_of(ids, seed=SEED):
    """{id: "discovery" | "held-out"} for one group of document ids."""
    order = sorted(set(ids), key=lambda i: split_key(i, seed))
    half = (len(order) + 1) // 2
    return {i: ("discovery" if k < half else "held-out")
            for k, i in enumerate(order)}


def rate(n, w):
    return n / w * 1000 if w else math.nan


def divide(a, b):
    if b:
        return a / b
    return math.inf if a else math.nan


def equal_ratio(llm, pool):
    """llm = (count, words); pool = {source: (count, words)}. Returns
    (llm rate, equal-weight pool rate, ratio), rates per 1,000 words."""
    lr = rate(*llm)
    pr = sum(rate(*v) for v in pool.values()) / len(pool)
    return lr, pr, divide(lr, pr)


def g2(a, b, c, d):
    """Log-likelihood ratio of count a in c words against b in d words."""
    e1 = c * (a + b) / (c + d)
    e2 = d * (a + b) / (c + d)
    s = 0.0
    if a:
        s += a * math.log(a / e1)
    if b:
        s += b * math.log(b / e2)
    return 2 * s


def supported(n, docs, ratio):
    return n >= SUPPORT_N and docs >= SUPPORT_DOCS and ratio > 1


def fold(ranked, roots, stop=None):
    """ranked: candidate ids best first; roots: {id: list of root tokens,
    one per LLM discovery occurrence}. Returns (representatives in order,
    {folded id: representative id}). With stop, the walk ends once that
    many representatives are found."""
    reps, folded, holders = [], {}, defaultdict(list)
    pos = {}
    for c in ranked:
        if stop is not None and len(reps) >= stop:
            break
        occ = roots[c]
        hits = Counter()
        for x in occ:
            for r in holders.get(x, ()):
                hits[r] += 1
        into = None
        for r, n in sorted(hits.items(), key=lambda kv: pos[kv[0]]):
            if n >= FOLD_SHARE * len(occ):
                into = r
                break
        if into is None:
            pos[c] = len(reps)
            reps.append(c)
            for x in set(occ):
                holders[x].append(c)
        else:
            folded[c] = into
    return reps, folded


def recovery(occs, finds):
    """occs: [(doc, (offsets...))]; finds: [(doc, start, end)]. Returns
    (share of occurrences with a token inside a span, share of findings
    containing an occurrence, recovers)."""
    by_doc = defaultdict(list)
    for d, a, b in finds:
        by_doc[d].append((a, b))
    occ_doc = defaultdict(list)
    for d, offs in occs:
        occ_doc[d].append(offs)
    meet = 0
    for d, offs in occs:
        if any(a <= o < b for a, b in by_doc.get(d, ()) for o in offs):
            meet += 1
    contain = 0
    for d, a, b in finds:
        if any(all(a <= o < b for o in offs) for offs in occ_doc.get(d, ())):
            contain += 1
    so = meet / len(occs) if occs else 0.0
    sf = contain / len(finds) if finds else 0.0
    return so, sf, so >= REC_OCC and sf >= REC_FIND


# ------------------------------------------------------------- selftest

def mkdoc(vocab, words, heads, deps, pos, lemmas):
    from spacy.tokens import Doc
    spaces = [not w.isspace() and i + 1 < len(words)
              and not words[i + 1].isspace() for i, w in enumerate(words)]
    return Doc(vocab, words=words, spaces=spaces, heads=heads, deps=deps,
               pos=pos, lemmas=lemmas)


CAT = (["The", "cat", "sat", "on", "the", "mat", "."],
       [1, 2, 2, 2, 5, 3, 2],
       ["det", "nsubj", "ROOT", "prep", "det", "pobj", "punct"],
       ["DET", "NOUN", "VERB", "ADP", "DET", "NOUN", "PUNCT"],
       ["the", "cat", "sit", "on", "the", "mat", "."])

CAT_LABELS = ["det:DET:the", "nsubj:NOUN", "ROOT:VERB", "prep:ADP:on",
              "det:DET:the", "pobj:NOUN", "punct:PUNCT:."]
CAT_ABSTRACT = ["det:DET", "nsubj:NOUN", "ROOT:VERB", "prep:ADP",
                "det:DET", "pobj:NOUN", "punct:PUNCT"]

CAT_TREES = {   # worked by hand: 6 edges, 6 three-sets, 6 four-sets
    2: ["nsubj:NOUN(<det:DET:the)", "ROOT:VERB(<nsubj:NOUN)",
        "ROOT:VERB(>prep:ADP:on)", "ROOT:VERB(>punct:PUNCT:.)",
        "prep:ADP:on(>pobj:NOUN)", "pobj:NOUN(<det:DET:the)"],
    3: ["ROOT:VERB(<nsubj:NOUN(<det:DET:the))",
        "ROOT:VERB(<nsubj:NOUN, >prep:ADP:on)",
        "ROOT:VERB(<nsubj:NOUN, >punct:PUNCT:.)",
        "ROOT:VERB(>prep:ADP:on, >punct:PUNCT:.)",
        "ROOT:VERB(>prep:ADP:on(>pobj:NOUN))",
        "prep:ADP:on(>pobj:NOUN(<det:DET:the))"],
    4: ["ROOT:VERB(<nsubj:NOUN(<det:DET:the), >prep:ADP:on)",
        "ROOT:VERB(<nsubj:NOUN(<det:DET:the), >punct:PUNCT:.)",
        "ROOT:VERB(<nsubj:NOUN, >prep:ADP:on, >punct:PUNCT:.)",
        "ROOT:VERB(<nsubj:NOUN, >prep:ADP:on(>pobj:NOUN))",
        "ROOT:VERB(>prep:ADP:on(>pobj:NOUN), >punct:PUNCT:.)",
        "ROOT:VERB(>prep:ADP:on(>pobj:NOUN(<det:DET:the)))"],
}

# the same shape in two token orders gives one string
ORDER_A = (["Quickly", "he", "ran"], [2, 2, 2],
           ["advmod", "nsubj", "ROOT"], ["ADV", "PRON", "VERB"],
           ["quickly", "he", "run"])
ORDER_B = (["He", "quickly", "ran"], [2, 2, 2],
           ["nsubj", "advmod", "ROOT"], ["PRON", "ADV", "VERB"],
           ["he", "quickly", "run"])
ORDER_TREE = "ROOT:VERB(<advmod:ADV, <nsubj:PRON:he)"

# direction marks
LEFT = (["Quickly", "ran"], [1, 1], ["advmod", "ROOT"], ["ADV", "VERB"],
        ["quickly", "run"])
RIGHT = (["Ran", "quickly"], [0, 0], ["ROOT", "advmod"], ["VERB", "ADV"],
         ["run", "quickly"])

# a whitespace token is dropped; a sentence with no word is skipped
SKIP = (["Go", "now", "\n", ".", "*", "*"], [0, 0, 1, 0, 4, 4],
        ["ROOT", "advmod", "dep", "punct", "ROOT", "punct"],
        ["VERB", "ADV", "SPACE", "PUNCT", "SYM", "PUNCT"],
        ["go", "now", "\n", ".", "*", "*"])
SKIP_TREES = ["ROOT:VERB(>advmod:ADV)", "ROOT:VERB(>punct:PUNCT:.)",
              "ROOT:VERB(>advmod:ADV, >punct:PUNCT:.)"]

G2_ROWS = [   # (a, b, c, d, G2) worked by hand
    (10, 10, 1000, 1000, 0.0),
    (20, 5, 1000, 1000, 9.63724),     # 2(20 ln 1.6 + 5 ln 0.4)
    (5, 0, 1000, 1000, 6.93147),      # 2(5 ln 2)
    (30, 10, 1000, 3000, 43.9445),    # E = 10, 30: 2(30 ln 3 + 10 ln 1/3)
]

RATIO_ROWS = [  # (name, llm, pool, (llm rate, pool rate, ratio))
    ("equal weight, not by words", (10, 1000),
     {"a": (1, 1000), "b": (9, 3000)}, (10.0, 2.0, 5.0)),
    ("pool zero", (4, 2000), {"a": (0, 1000), "b": (0, 1000)},
     (2.0, 0.0, math.inf)),
    ("both zero", (0, 2000), {"a": (0, 1000)}, (0.0, 0.0, math.nan)),
]

SUPPORT_ROWS = [  # (n, docs, ratio, supported)
    (20, 8, 1.5, True), (19, 8, 2.0, False), (20, 7, 2.0, False),
    (20, 8, 1.0, False), (25, 9, math.inf, True), (40, 12, 0.5, False),
]

R = [("d1", 1), ("d1", 5), ("d2", 3), ("d2", 7), ("d3", 0)]
FOLD_ROWS = [
    ("80% of roots shared folds; 60% does not; a fold goes to the first "
     "representative that holds it",
     ["A", "B", "C", "D"],
     {"A": R,
      "B": R[:4] + [("d9", 1)],                       # 4 of 5 in A
      "C": R[:3] + [("d8", 1), ("d8", 2)],            # 3 of 5 in A
      "D": [("d8", 1), ("d8", 2), R[0], R[1]] + [("d8", 1)]},   # in C
     (["A", "C"], {"B": "A", "D": "C"})),
    ("occurrences count with multiplicity",
     ["A", "E"], {"A": R, "E": [R[0]] * 4 + [("d9", 9)]},
     (["A"], {"E": "A"})),
    ("folding needs a higher-ranked representative",
     ["E", "A"], {"A": R, "E": [R[0]] * 4 + [("d9", 9)]},
     (["E", "A"], {})),
]

F = [("d1", 0, 10), ("d1", 20, 30), ("d2", 0, 10), ("d2", 40, 50)]
RECOVERY_ROWS = [   # (name, occurrences, findings, recovers)
    ("2 of 4 occurrences meet a span, 1 of 4 findings contains one",
     [("d1", (2, 5)), ("d1", (8, 12)), ("d2", (60, 62)), ("d3", (1, 2))],
     F, (0.5, 0.25, True)),
    ("1 of 4 occurrences meets a span",
     [("d1", (2, 5)), ("d2", (60, 62)), ("d2", (70, 72)), ("d3", (1, 2))],
     F, (0.25, 0.25, False)),
    ("a straddling occurrence meets a span but is not contained",
     [("d1", (8, 12)), ("d2", (8, 12))], F, (1.0, 0.0, False)),
    ("3 of 5 findings contain one",
     [("d1", (2, 5)), ("d1", (21, 25)), ("d2", (2, 4))],
     F + [("d3", 0, 5)], (1.0, 0.6, True)),
    ("offsets in another document do not count",
     [("d3", (2, 5))], F, (0.0, 0.0, False)),
]


def cmd_selftest(args):
    import spacy
    vocab = spacy.blank("en").vocab
    rows, fails = 0, []

    def check(name, got, want):
        nonlocal rows
        rows += 1
        ok = got == want
        if not ok:
            fails.append(name)
        if not ok or args.verbose:
            print(f"{'ok ' if ok else 'FAIL'} {name}" +
                  ("" if ok else f"\n     want {want!r}\n     got  {got!r}"))

    def run(fn, *a):
        try:
            return fn(*a)
        except NotImplementedError:
            return "not implemented"

    def trees(spec, size=None, abstract=False):
        got = run(subtrees, mkdoc(vocab, *spec))
        if not isinstance(got, list):
            return got
        return sorted(t[1 if abstract else 0] for t in got
                      if size is None or len(t[2]) == size)

    def near(x, y, tol=1e-4):
        if isinstance(x, float) and isinstance(y, float):
            if math.isnan(x) or math.isnan(y):
                return math.isnan(x) and math.isnan(y)
            if math.isinf(x) or math.isinf(y):
                return x == y
            return abs(x - y) <= tol * max(1.0, abs(y))
        return False

    cat = mkdoc(vocab, *CAT)
    check("label: with closed-class lemmas",
          [run(node_label, t) for t in cat], CAT_LABELS)
    check("label: abstract", [run(node_label, t, False) for t in cat],
          CAT_ABSTRACT)
    for k in (2, 3, 4):
        check(f"subtrees: size {k}", trees(CAT, k), sorted(CAT_TREES[k]))
    check("subtrees: none above size 4, none of size 1",
          len(trees(CAT)), 18)
    got = run(subtrees, cat)
    check("subtrees: root first, distinct token sets",
          sorted(len(set(t[2])) == len(t[2]) for t in got)
          if isinstance(got, list) else got, [True] * 18)
    check("subtrees: a node with three children",
          "ROOT:VERB(<nsubj:NOUN, >prep:ADP:on, >punct:PUNCT:.)"
          in trees(CAT, 4), True)
    check("subtrees: abstract reading",
          "ROOT:VERB(<nsubj:NOUN, >prep:ADP, >punct:PUNCT)"
          in trees(CAT, 4, True), True)
    check("canonical: two token orders, one string",
          (ORDER_TREE in trees(ORDER_A, 3), ORDER_TREE in trees(ORDER_B, 3)),
          (True, True))
    check("direction: before the head", trees(LEFT),
          ["ROOT:VERB(<advmod:ADV)"])
    check("direction: after the head", trees(RIGHT),
          ["ROOT:VERB(>advmod:ADV)"])
    check("skip: whitespace token and wordless sentence", trees(SKIP),
          sorted(SKIP_TREES))
    check("words: is_alpha tokens", doc_words(cat), 6)

    ids = [f"doc{i}" for i in range(9)]
    sp = run(split_of, ids)
    if isinstance(sp, dict):
        check("split: ceil(n/2) discovery",
              Counter(sp.values()), Counter({"discovery": 5,
                                             "held-out": 4}))
        check("split: deterministic", run(split_of, list(reversed(ids))),
              sp)
        check("split: the seed matters",
              any(run(split_of, ids, s) != sp for s in (1, 2, 3)), True)
        a = {i: v for i, v in sp.items()}
        b = run(split_of, ids[:4])
        check("split: within a group, of that group only",
              Counter(b.values()), Counter({"discovery": 2, "held-out": 2}))
        check("split: by hash order", sorted(i for i, v in a.items()
                                             if v == "discovery"),
              sorted(sorted(ids, key=lambda i: hashlib.sha256(
                  f"{SEED}:{i}".encode()).hexdigest())[:5]))
    else:
        check("split", sp, "dict")
    for name, llm, pool, want in RATIO_ROWS:
        got = run(equal_ratio, llm, pool)
        check(f"ratio: {name}",
              all(near(float(g), w) for g, w in zip(got, want))
              if isinstance(got, tuple) else got, True)
    for a, b, c, d, want in G2_ROWS:
        got = run(g2, a, b, c, d)
        check(f"g2: {a} in {c} against {b} in {d}",
              near(float(got), want, 1e-5) if isinstance(got, (int, float))
              else got, True)
    for n, d, r, want in SUPPORT_ROWS:
        check(f"support: n={n} docs={d} ratio={r}", run(supported, n, d, r),
              want)
    for name, ranked, roots, want in FOLD_ROWS:
        check(f"fold: {name}", run(fold, ranked, roots), want)
    for name, occs, finds, want in RECOVERY_ROWS:
        got = run(recovery, occs, finds)
        check(f"recovery: {name}",
              (near(got[0], want[0]), near(got[1], want[1]), got[2])
              if isinstance(got, tuple) else got, (True, True, want[2]))
    print(f"selftest: {rows - len(fails)}/{rows} rows pass")
    return 1 if fails else 0


# ---------------------------------------------------------------- count

def tf_setup(any_version=False):
    import arxiv_rates as AR
    ver = AR.tf_version()
    if ver["sha256"] != TF_PIN and not any_version:
        sys.exit(f"ticfinder is {ver['sha256']}, not the pinned {TF_PIN}; "
                 "pass --any-version to run anyway")
    tf = AR.load_tf()
    nlp = tf.load_model("en_core_web_md")
    nlp.max_length = 5_000_000
    return ver, tf, nlp


def corpus_docs(corpus, tf):
    """(id, group, text to parse, suffix) per document. The text is what
    tf.analyse() parses: the corpus script's preparation, then
    tf.mask_markdown(). group is the pool source, the arXiv window, or the
    corpus name."""
    if corpus == "arxiv":
        import arxiv_bodies as AB
        AB.use_paths(None, "full")
        _, papers = AB.kept_papers()
        for window, pid, _ in papers:
            src = (AB.EXP / (pid.replace("/", "_") + ".tex")).read_text(
                encoding="utf-8")
            masked, _ = AB.mask_tex(src)
            yield (pid, window, tf.mask_markdown(masked, {}, tf.CODE_MASK,
                                                 markdown=False), ".txt")
        return
    import density as D
    for did, source, text, suffix, path in D.corpus_docs(corpus):
        md = tf.is_markdown_path(path if path is not None
                                 else Path("doc" + suffix))
        yield (did, source, tf.mask_markdown(text, {}, tf.CODE_MASK,
                                             markdown=md), suffix, text)


def table_path(corpus, reading):
    return OUT / f"{corpus}-{reading}.jsonl.gz"


def positions_path(reading):
    return OUT / f"llm-{reading}-positions.jsonl.gz"


FINDINGS = OUT / "llm-findings.jsonl"


def write_gz(path, rows):
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=False) + "\n")


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        first = True
        for line in f:
            r = json.loads(line)
            if first:
                first = False
                yield r["meta"]
            else:
                yield r


def write_sums():
    lines = []
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p != SUMS:
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                         f"{p.name}\n")
    SUMS.write_text("".join(lines), encoding="utf-8")


def finding_key(f):
    return f"{f.construction} / {f.pattern}" if f.pattern else f.construction


def run_path(corpus):
    return OUT / f"{corpus}-run.json"


def cmd_count(args):
    load0 = os.getloadavg()
    t0 = time.monotonic()
    ver, tf, nlp = tf_setup(args.any_version)
    extra = ()
    if args.corpus == "llm":
        import spec_baseline as SB
        extra = SB.phrase_setup(tf)[0]
    keep = None
    if args.corpus == "arxiv":
        if not CANDIDATES.exists():
            sys.exit("no frozen candidate list; run rank first")
        cj = json.loads(CANDIDATES.read_text(encoding="utf-8"))
        keep = {rd: {c["subtree"] for c in cj["readings"][rd]["candidates"]}
                for rd in READINGS}
    docs = corpus_docs(args.corpus, tf)
    # the split needs every id first: list the ids without the texts
    ids = [(d[0], d[1]) for d in corpus_docs(args.corpus, IdOnly())]
    groups = defaultdict(list)
    for did, g in ids:
        groups[g].append(did)
    split = {}
    for g, v in groups.items():
        for i, x in split_of(v).items():
            split[(g, i)] = x
    head = {"corpus": args.corpus, "tf_sha256": ver["sha256"],
            "tf_commit": ver["commit"], "settings": settings(),
            "ids": ("sha16 of the path relative to WRITING_SAMPLES"
                    if args.corpus == "author" else "corpus record id"),
            "only_frozen_candidates": keep is not None}
    OUT.mkdir(parents=True, exist_ok=True)
    outs = {rd: gzip.open(table_path(args.corpus, rd), "wt",
                          encoding="utf-8") for rd in READINGS}
    for rd in READINGS:
        outs[rd].write(json.dumps({"meta": {**head, "reading": rd}}) + "\n")
    occ = {rd: defaultdict(list) for rd in READINGS}   # llm only
    finds = []
    n_doc = n_words = mism = 0
    tmpdir = OUT / "tmp"
    for d in docs:
        did, group, text = d[0], d[1], d[2]
        doc = nlp(text)
        words = doc_words(doc)
        n_doc += 1
        n_words += words
        cnt = {rd: Counter() for rd in READINGS}
        for p, a, tk in subtrees(doc):
            for rd, key in zip(READINGS, (p, a)):
                if keep is not None and key not in keep[rd]:
                    continue
                cnt[rd][key] += 1
                if args.corpus == "llm":
                    occ[rd][sys.intern(key)].append(
                        (did, [doc[i].idx for i in tk]))
        for rd in READINGS:
            outs[rd].write(json.dumps(
                {"doc": did, "group": group, "split": split[(group, did)],
                 "words": words, "counts": dict(sorted(cnt[rd].items()))})
                + "\n")
        if args.corpus == "llm":
            # ticfinder's findings on the same text, for recovery
            tmpdir.mkdir(parents=True, exist_ok=True)
            tmp = tmpdir / ("doc" + d[3])
            tmp.write_text(d[4], encoding="utf-8")
            try:
                fs, st = tf.analyse(str(tmp), nlp, None, extra, set())
            finally:
                tmp.unlink()
            if st["words"] != words:
                mism += 1
            for f in fs:
                finds.append({"doc": did, "key": finding_key(f),
                              "construction": f.construction,
                              "start": f.start, "end": f.end})
        if n_doc % 25 == 0:
            print(f"  {n_doc}/{len(ids)} documents, {n_words:,} words, "
                  f"{time.monotonic() - t0:.0f}s", file=sys.stderr,
                  flush=True)
    for f in outs.values():
        f.close()
    try:
        tmpdir.rmdir()
    except OSError:
        pass
    secs = round(time.monotonic() - t0, 1)
    meta = {**head, "generated": time.strftime("%Y-%m-%d"),
            "documents": n_doc, "words": n_words,
            "load_average_start": [round(x, 2) for x in load0],
            "seconds": secs, "nice": os.nice(0),
            "threads": os.environ.get("OMP_NUM_THREADS")}
    if args.corpus == "llm":
        meta["word_mismatch_with_ticfinder"] = mism
        meta["findings"] = len(finds)
        FINDINGS.write_text("".join(json.dumps(f) + "\n" for f in
                                    [{"meta": meta}] + finds),
                            encoding="utf-8")
        for rd in READINGS:
            # offsets only for subtrees meeting the LLM side of the support
            # rule: they are the only ones rank and report can need
            n_disc, d_disc = Counter(), defaultdict(set)
            for key, v in occ[rd].items():
                for did, _ in v:
                    if split[("llm", did)] == "discovery":
                        n_disc[key] += 1
                        d_disc[key].add(did)
            keepk = sorted(k for k in occ[rd] if n_disc[k] >= SUPPORT_N
                           and len(d_disc[k]) >= SUPPORT_DOCS)
            meta[f"positions_{rd}"] = len(keepk)
            write_gz(positions_path(rd),
                     [{"meta": {**head, "reading": rd,
                                "subtrees": len(keepk),
                                "offsets": "token start characters in the "
                                "masked text, root first"}}]
                     + [{"subtree": k, "occ": occ[rd][k]} for k in keepk])
    run_path(args.corpus).write_text(json.dumps(meta, indent=1) + "\n",
                                     encoding="utf-8")
    write_sums()
    print(f"{args.corpus}: {n_doc} documents, {n_words:,} words; load "
          f"{meta['load_average_start'][0]} at start, {secs:.0f} s"
          + (f"; {len(finds)} ticfinder findings, {mism} word-count "
             "mismatches" if args.corpus == "llm" else ""), file=sys.stderr)
    return 0


class IdOnly:
    """Stands in for ticfinder when corpus_docs() is walked for ids only."""
    CODE_MASK = True

    @staticmethod
    def mask_markdown(text, *a, **k):
        return ""

    @staticmethod
    def is_markdown_path(p):
        return False


# ----------------------------------------------------------------- rank

def load_table(corpus, reading, want=None, split=None):
    """(meta, rows); rows keep only the subtrees in want (all when None)
    and only documents of the given split (all when None)."""
    it = read_gz(table_path(corpus, reading))
    meta = next(it)
    rows = []
    for r in it:
        if split is not None and r["split"] != split:
            continue
        if want is not None:
            r["counts"] = {k: v for k, v in r["counts"].items() if k in want}
        rows.append(r)
    return meta, rows


def load_positions(reading, want=None):
    it = read_gz(positions_path(reading))
    meta = next(it)
    return meta, {r["subtree"]: [(d, tuple(o)) for d, o in r["occ"]]
                  for r in it if want is None or r["subtree"] in want}


def discovery_rank(reading):
    """Supported candidates best first, each a dict of discovery counts."""
    lmeta, llm = load_table("llm", reading, split="discovery")
    n, docs = Counter(), Counter()
    for r in llm:
        for k, v in r["counts"].items():
            n[k] += v
            docs[k] += 1
    pre = {k for k in n if n[k] >= SUPPORT_N and docs[k] >= SUPPORT_DOCS}
    lw = sum(r["words"] for r in llm)
    pmeta, pool = load_table("pool", reading, want=pre, split="discovery")
    pw = Counter()
    pn = defaultdict(Counter)
    for r in pool:
        pw[r["group"]] += r["words"]
        for k, v in r["counts"].items():
            pn[k][r["group"]] += v
    out = []
    for k in pre:
        lr, prate, ratio = equal_ratio(
            (n[k], lw), {g: (pn[k][g], pw[g]) for g in SOURCES})
        if not supported(n[k], docs[k], ratio):
            continue
        pt = sum(pn[k].values())
        out.append({"subtree": k, "llm_n": n[k], "llm_docs": docs[k],
                    "llm_rate": lr, "pool_n": pt, "pool_rate": prate,
                    "ratio": ratio, "g2": g2(n[k], pt, lw, sum(pw.values()))})
    out.sort(key=lambda c: (-c["g2"], c["subtree"]))
    info = {"llm_documents": len(llm), "llm_words": lw,
            "pool_documents": len(pool), "pool_words": dict(pw),
            "llm_side_support": len(pre), "supported": len(out)}
    return out, info, lmeta, pmeta


def cmd_rank(args):
    if CANDIDATES.exists() and not args.force:
        sys.exit(f"{CANDIDATES} exists and is frozen; not overwritten")
    out = {"kind": "mine-candidates", "generated": time.strftime("%Y-%m-%d"),
           "settings": settings(), "readings": {}}
    for rd in READINGS:
        ranked, info, lmeta, pmeta = discovery_rank(rd)
        _, pos = load_positions(rd, {c["subtree"] for c in ranked})
        split = {r["doc"]: r["split"]
                 for r in load_table("llm", rd, want=set())[1]}
        roots = {k: [(d, o[0]) for d, o in v if split[d] == "discovery"]
                 for k, v in pos.items()}
        reps, folded = fold([c["subtree"] for c in ranked], roots,
                            stop=TOP_FROZEN)
        by = {c["subtree"]: (i, c) for i, c in enumerate(ranked, 1)}
        members = defaultdict(list)
        for f, r in folded.items():
            members[r].append(f)
        cands = []
        for i, k in enumerate(reps, 1):
            dr, c = by[k]
            cands.append({"rank": i, "discovery_rank": dr, **c,
                          "folded": sorted(members[k],
                                           key=lambda x: by[x][0])})
        out["tf_sha256"] = lmeta["tf_sha256"]
        out["tf_commit"] = lmeta["tf_commit"]
        out["readings"][rd] = {**info, "walked": max(
            [by[k][0] for k in reps] + [by[k][0] for k in folded] + [0]),
            "folded": len(folded), "candidates": cands}
        print(f"{rd}: {info['supported']:,} supported of "
              f"{info['llm_side_support']:,}; {len(cands)} representatives, "
              f"{len(folded)} folded", file=sys.stderr)
    OUT.mkdir(parents=True, exist_ok=True)
    CANDIDATES.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    write_sums()
    return 0


# --------------------------------------------------------------- report

TARGET = "OBJECT_RELATIVE / zero_object_relative"
SECONDARY = ("CORRECTIVE_CONTRAST / cc_negated_apposition",
             "CORRECTIVE_CONTRAST / cc_parallel_sibling")


def boot_weights(n, rng):
    """DRAWS x n multiplicities of a bootstrap over n documents."""
    import numpy as np
    idx = rng.integers(0, n, size=(DRAWS, n))
    m = np.zeros((DRAWS, n))
    np.add.at(m, (np.arange(DRAWS)[:, None], idx), 1)
    return m


def matrix(rows, keys):
    import numpy as np
    col = {k: j for j, k in enumerate(keys)}
    c = np.zeros((len(rows), len(keys)))
    for i, r in enumerate(rows):
        for k, v in r["counts"].items():
            if k in col:
                c[i, col[k]] = v
    return c, np.array([r["words"] for r in rows], dtype=float)


def boot_rates(m, c, w):
    import numpy as np
    with np.errstate(divide="ignore", invalid="ignore"):
        return (m @ c) / (m @ w)[:, None] * 1000


def interval(draws):
    import numpy as np
    with np.errstate(invalid="ignore"):
        lo, hi = np.nanpercentile(draws, [2.5, 97.5], axis=0)
    return lo, hi


def jn(x, nd=4):
    if x is None:
        return None
    if isinstance(x, float) and math.isinf(x):
        return "inf"
    if isinstance(x, float) and math.isnan(x):
        return None
    return round(float(x), nd)


def jci(v, lo, hi):
    return {"value": jn(v), "lo": jn(lo), "hi": jn(hi)}


def load_findings():
    lines = FINDINGS.read_text(encoding="utf-8").splitlines()
    meta = json.loads(lines[0])["meta"]
    by = defaultdict(list)
    for line in lines[1:]:
        f = json.loads(line)
        by[f["key"]].append((f["doc"], f["start"], f["end"]))
    return meta, by


def recoveries(occs, finds):
    """Every pattern the occurrences recover, and the pattern they overlap
    most, as {key, occ, find, recovers}."""
    rec, best = [], None
    for key, fl in finds.items():
        so, sf, ok = recovery(occs, fl)
        row = {"key": key, "occ": so, "find": sf, "recovers": ok}
        if ok:
            rec.append(row)
        if so > 0 and (best is None or (so, sf) > (best["occ"],
                                                    best["find"])):
            best = row
    rec.sort(key=lambda r: (-r["occ"], -r["find"], r["key"]))
    return rec, best


def reading_rows(rd, cj, fmeta, finds, mats):
    cands = cj["readings"][rd]["candidates"]
    keys = [c["subtree"] for c in cands]
    want = set(keys)
    _, llm = load_table("llm", rd, want=want)
    _, pool = load_table("pool", rd, want=want)
    _, auth = load_table("author", rd, want=want)
    hl = [r for r in llm if r["split"] == "held-out"]
    hp = {g: [r for r in pool if r["split"] == "held-out" and r["group"] == g]
          for g in SOURCES}
    c_l, w_l = matrix(hl, keys)
    lr_d = boot_rates(mats["llm"], c_l, w_l)
    src_d, src_pt = [], []
    for g in SOURCES:
        c, w = matrix(hp[g], keys)
        src_d.append(boot_rates(mats[g], c, w))
        src_pt.append((c.sum(0), w.sum()))
    import numpy as np
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_d = lr_d / np.mean(src_d, axis=0)
    lo, hi = interval(ratio_d)
    ca, wa = matrix(auth, keys)
    cl, wl = matrix(llm, keys)
    _, pos = load_positions(rd, want)
    arx = None
    if table_path("arxiv", rd).exists():
        _, ax = load_table("arxiv", rd, want=want)
        arx = {}
        for g in ("pre", "post"):
            gr = [r for r in ax if r["group"] == g]
            c, w = matrix(gr, keys)
            arx[g] = (c.sum(0), w.sum(), boot_rates(mats["arxiv-" + g], c, w))
        with np.errstate(divide="ignore", invalid="ignore"):
            ad = arx["post"][2] / arx["pre"][2]
        alo, ahi = interval(ad)
    rows = []
    for j, c in enumerate(cands):
        k = c["subtree"]
        n_l = c_l[:, j].sum()
        _, _, hr = equal_ratio((n_l, w_l.sum()),
                               {g: (src_pt[i][0][j], src_pt[i][1])
                                for i, g in enumerate(SOURCES)})
        rec, best = recoveries(pos.get(k, []), finds)
        a_rate = rate(ca[:, j].sum(), wa.sum())
        l_rate = rate(cl[:, j].sum(), wl.sum())
        row = {"reading": rd, "rank": c["rank"], "subtree": k,
               "discovery_rank": c["discovery_rank"],
               "llm_n": c["llm_n"], "llm_docs": c["llm_docs"],
               "pool_n": c["pool_n"], "ratio": jn(c["ratio"]),
               "g2": jn(c["g2"]), "folded": len(c["folded"]),
               "heldout": {**jci(hr, lo[j], hi[j]),
                           "llm_n": int(n_l),
                           "pool_n": int(sum(src_pt[i][0][j]
                                             for i in range(len(SOURCES))))},
               "replicates": bool(lo[j] > 1),
               "llm_rate": jn(l_rate), "author_rate": jn(a_rate),
               "author_n": int(ca[:, j].sum()),
               "domain": bool(a_rate >= DOMAIN_SHARE * l_rate),
               "recovers": [r["key"] for r in rec],
               "recovery": [{**r, "occ": jn(r["occ"]),
                             "find": jn(r["find"])} for r in rec],
               "overlap": None if best is None else
               {**best, "occ": jn(best["occ"]), "find": jn(best["find"])}}
        if arx is not None:
            pn, pw = arx["pre"][0][j], arx["pre"][1]
            qn, qw = arx["post"][0][j], arx["post"][1]
            row["arxiv"] = {"pre_n": int(pn), "pre_rate": jn(rate(pn, pw)),
                            "post_n": int(qn),
                            "post_rate": jn(rate(qn, qw)),
                            **jci(divide(rate(qn, qw), rate(pn, pw)),
                                  alo[j], ahi[j])}
            row["rose"] = bool(alo[j] > 1)
        rows.append(row)
    words = {"llm_heldout": w_l.sum(), "llm": wl.sum(), "author": wa.sum(),
             **{f"pool_heldout_{g}": src_pt[i][1]
                for i, g in enumerate(SOURCES)}}
    if arx is not None:
        words.update({"arxiv_pre": arx["pre"][1], "arxiv_post": arx["post"][1]})
    return rows, words


def outcomes(rows, rd, have_arxiv):
    top100 = [r for r in rows if r["rank"] <= TOP_H1]
    top50 = [r for r in rows if r["rank"] <= TOP_H]
    rep = [r for r in top50 if r["replicates"]]
    out = []

    def add(h, measure, result, verdict):
        out.append({"table": "Outcomes", "hypothesis": h, "reading": rd,
                    "measure": measure, "result": result,
                    "verdict": verdict})
    for t in (TARGET,) + SECONDARY:
        hit = [r["rank"] for r in top100 if t in r["recovers"]]
        h = "H1" if t == TARGET else "H1 secondary"
        add(h, f"top {TOP_H1} representatives recovering `{t}`",
            f"{len(hit)}" + (f" (best rank {min(hit)})" if hit else ""),
            ("found" if hit else "not found") if t != TARGET else
            ("holds" if hit else "fails"))
    n = sum(1 for r in top50 if r["replicates"])
    add("H2", f"top {TOP_H} with held-out lower end above 1",
        f"{n} of {len(top50)}", "holds" if n >= H2_NEED else "fails")
    if have_arxiv:
        if len(rep) < H3_MIN:
            add("H3", "replicated top 50 with arXiv lower end above 1",
                f"{sum(r['rose'] for r in rep)} of {len(rep)}", "too few")
        else:
            k = sum(r["rose"] for r in rep)
            add("H3", "replicated top 50 with arXiv lower end above 1",
                f"{k} of {len(rep)}", "holds" if 2 * k >= len(rep)
                else "fails")
    k = sum(1 for r in rep if not r["domain"])
    add("H4", "replicated top 50 not flagged domain", f"{k} of {len(rep)}",
        ("holds" if 2 * k >= len(rep) else "fails") if rep else "none")
    return out


def pattern_rows(allrows, finds):
    out = []
    for key in sorted(finds):
        if len(finds[key]) < PATTERN_MIN:
            continue
        r = {"table": "H1: best rank per pattern", "pattern": key,
             "findings": len(finds[key])}
        for rd in READINGS:
            hit = [x["rank"] for x in allrows[rd] if key in x["recovers"]]
            r[rd] = min(hit) if hit else None
        out.append(r)
    return out


# rendering, shared in form with eval/jsoncheck.py (kind "mine")

def code(s):
    s = s.replace("|", "\\|")
    return f"`` {s} ``" if "`" in s else f"`{s}`"


def f2(x):
    return "-" if x is None else ("inf" if x == "inf" else f"{x:.2f}")


def f3(x):
    return "-" if x is None else ("inf" if x == "inf" else f"{x:.3f}")


def cci(d):
    return f"{f2(d['value'])} ({f2(d['lo'])} to {f2(d['hi'])})"


def yn(b):
    return "yes" if b else "no"


def render(r):
    t = r["table"]
    if t.startswith("Candidates"):
        rec = ", ".join(code(k) for k in r["recovers"]) or "-"
        return (f"| {r['rank']} | {code(r['subtree'])} | {r['llm_n']} "
                f"({r['llm_docs']}) | {r['pool_n']} | {f2(r['ratio'])} | "
                f"{f2(r['g2'])} | {cci(r['heldout'])} | {yn(r['replicates'])}"
                f" | {f3(r['llm_rate'])} | {f3(r['author_rate'])} | "
                f"{yn(r['domain'])} | {rec} |")
    if t.startswith("H3"):
        a = r["arxiv"]
        return (f"| {r['rank']} | {code(r['subtree'])} | {a['pre_n']} | "
                f"{f3(a['pre_rate'])} | {a['post_n']} | {f3(a['post_rate'])}"
                f" | {cci(a)} | {yn(r['rose'])} |")
    if t == "H1: best rank per pattern":
        return (f"| {code(r['pattern'])} | {r['findings']} | "
                + " | ".join("-" if r[rd] is None else str(r[rd])
                             for rd in READINGS) + " |")
    return (f"| {r['hypothesis']} | {r['reading']} | {r['measure']} | "
            f"{r['result']} | {r['verdict']} |")


def cmd_report(args):
    import numpy as np
    cj = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    fmeta, finds = load_findings()
    runs = {c: json.loads(run_path(c).read_text(encoding="utf-8"))
            for c in CORPORA if run_path(c).exists()}
    have_arxiv = all(table_path("arxiv", rd).exists() for rd in READINGS)
    # bootstrap multiplicities: one generator, groups in a fixed order,
    # shared by every candidate and both readings
    _, lrows = load_table("llm", "primary", want=set())
    _, prows = load_table("pool", "primary", want=set())
    rng = np.random.default_rng(SEED)
    mats = {"llm": boot_weights(sum(r["split"] == "held-out"
                                    for r in lrows), rng)}
    for g in SOURCES:
        mats[g] = boot_weights(sum(r["split"] == "held-out" and
                                   r["group"] == g for r in prows), rng)
    if have_arxiv:
        _, arows = load_table("arxiv", "primary", want=set())
        rng = np.random.default_rng(SEED)
        for g in ("pre", "post"):
            mats["arxiv-" + g] = boot_weights(
                sum(r["group"] == g for r in arows), rng)
    allrows, words, outs = {}, {}, []
    for rd in READINGS:
        allrows[rd], words[rd] = reading_rows(rd, cj, fmeta, finds, mats)
        outs += outcomes(allrows[rd], rd, have_arxiv)
    prow = pattern_rows(allrows, finds)
    date = args.date or time.strftime("%Y-%m-%d")
    stem = HERE / f"mine-{date}"
    jrows = list(outs) + prow
    for rd in READINGS:
        for r in allrows[rd]:
            if r["rank"] <= TOP_H1:
                jrows.append({"table": f"Candidates: {rd}", **r})
        if have_arxiv:
            for r in allrows[rd]:
                if r["rank"] <= TOP_H and r["replicates"]:
                    jrows.append({"table": f"H3: arXiv, {rd}", **r})
    J = {"kind": "mine", "generated": date, "tf_sha256": cj["tf_sha256"],
         "tf_commit": cj["tf_commit"], "settings": settings(),
         "candidates_sha256": hashlib.sha256(CANDIDATES.read_bytes())
         .hexdigest()[:12],
         "corpora": {c: {k: runs[c].get(k) for k in
                         ("documents", "words", "seconds",
                          "load_average_start", "nice", "threads",
                          "generated")} for c in runs},
         "readings": {rd: {k: v for k, v in cj["readings"][rd].items()
                           if k != "candidates"} for rd in READINGS},
         "heldout_words": {rd: {k: int(v) for k, v in words[rd].items()}
                           for rd in READINGS},
         "llm_findings": fmeta["findings"], "rows": jrows}
    L = report_lines(J, allrows, outs, prow, have_arxiv)
    stem.with_suffix(".json").write_text(json.dumps(J, indent=1) + "\n",
                                         encoding="utf-8")
    stem.with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {stem}.md and .json", file=sys.stderr)
    for o in outs:
        print(f"  {o['hypothesis']} ({o['reading']}): {o['measure']}: "
              f"{o['result']}, {o['verdict']}", file=sys.stderr)
    return 0


def report_lines(J, allrows, outs, prow, have_arxiv):
    L = []
    p = L.append
    st = J["settings"]
    p(f"# Subtree mining, {J['generated']}")
    p("")
    p("Generated by `eval/mine.py report` (TF-020, roadmap 5.5). Subtree "
      "strings and aggregates only: no text from any corpus.")
    p("")
    p("## Setup")
    p("")
    p(f"- ticfinder {J['tf_commit']}, sha256 {J['tf_sha256']}; model "
      f"`{st['model']}`; frozen candidate list sha256 "
      f"{J['candidates_sha256']}.")
    p(f"- Seed {st['seed']}, {st['draws']:,} bootstrap draws. Subtrees of "
      f"{st['sizes'][0]} to {st['sizes'][1]} tokens. Closed classes carry "
      f"their lemma in the primary reading: {', '.join(st['closed_classes'])}."
      " The abstract reading drops every lemma.")
    p(f"- Support: {st['support_n']} or more occurrences in "
      f"{st['support_docs']} or more LLM discovery documents and a "
      "discovery ratio above 1. Ranked by G2 on pooled counts. A candidate "
      f"folds into a higher representative holding the root token of "
      f"{st['fold_share']:.0%} or more of its LLM discovery occurrences. "
      f"Recovery needs {st['recovery_occurrences']:.0%} of occurrences "
      f"meeting a finding span and {st['recovery_findings']:.0%} of the "
      "pattern's findings containing an occurrence.")
    p("- Ratios are LLM rate over the pool's equal-weight rate (mean of "
      "the five source rates), per 1,000 words.")
    p("")
    p("| corpus | documents | words | load at start | time |")
    p("|---|---|---|---|---|")
    for c, m in J["corpora"].items():
        p(f"| {c} | {m['documents']:,} | {m['words']:,} | "
          f"{m['load_average_start'][0]} | {m['seconds']:,.0f} s |")
    p("")
    p("| reading | LLM-side support | supported | walked | folded | "
      "representatives |")
    p("|---|---|---|---|---|---|")
    for rd, m in J["readings"].items():
        p(f"| {rd} | {m['llm_side_support']:,} | {m['supported']:,} | "
          f"{m['walked']:,} | {m['folded']:,} | {TOP_FROZEN} |")
    p("")
    p("## Outcomes")
    p("")
    p("H1 to H4 are decided on the primary reading. The abstract reading "
      "and the H1 secondary rows are reported and not used to decide.")
    p("")
    p("| hypothesis | reading | measure | result | verdict |")
    p("|---|---|---|---|---|")
    for o in outs:
        p(render(o))
    p("")
    p("## H1: best rank per pattern")
    p("")
    p(f"Each ticfinder pattern with {PATTERN_MIN} or more LLM-corpus "
      "findings, and the best rank among the "
      f"{TOP_FROZEN} frozen representatives of a candidate that recovers "
      "it (`-`: none does).")
    p("")
    p("| pattern | LLM findings | " + " | ".join(READINGS) + " |")
    p("|---|---|" + "---|" * len(READINGS))
    for r in prow:
        p(render(r))
    for rd in READINGS:
        p("")
        p(f"## Candidates: {rd}")
        p("")
        p(f"The top {TOP_H1} representatives. Discovery columns: LLM n "
          "(documents), pool n, ratio and G2. Held-out: the ratio on the "
          "held-out halves with its 95% interval, and whether the lower end "
          "is above 1. Rates are per 1,000 words over every document of "
          "the LLM corpus and of the author's specs; domain means the "
          "author's rate is at least half the LLM rate.")
        p("")
        p("| rank | subtree | LLM n (docs) | pool n | ratio | G2 | held-out "
          "ratio (95% CI) | replicates | LLM rate | author rate | domain | "
          "recovers |")
        p("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in J["rows"]:
            if r["table"] == f"Candidates: {rd}":
                p(render(r))
    if have_arxiv:
        for rd in READINGS:
            p("")
            p(f"## H3: arXiv, {rd}")
            p("")
            p("The replicated candidates of the top 50: arXiv `cs.AR` body "
              "counts and rates per 1,000 words, pre and post window, and "
              "the post over pre ratio with its 95% interval.")
            p("")
            p("| rank | subtree | pre n | pre rate | post n | post rate | "
              "post over pre (95% CI) | rose |")
            p("|---|---|---|---|---|---|---|---|")
            for r in J["rows"]:
                if r["table"] == f"H3: arXiv, {rd}":
                    p(render(r))
    return L


# --------------------------------------------------------------- review

DEPS = {"ROOT": "the head of the sentence", "nsubj": "subject",
        "nsubjpass": "passive subject", "dobj": "object",
        "pobj": "object of a preposition", "prep": "preposition",
        "det": "determiner", "amod": "adjective", "advmod": "adverb",
        "aux": "auxiliary", "auxpass": "passive auxiliary",
        "relcl": "relative clause", "acl": "clause modifying a noun",
        "ccomp": "clausal complement", "xcomp": "open clausal complement",
        "conj": "conjunct", "cc": "coordinator", "punct": "punctuation",
        "neg": "negation", "compound": "compound part", "poss": "possessor",
        "nummod": "number", "appos": "apposition", "attr": "attribute",
        "acomp": "adjective complement", "mark": "subordinator",
        "advcl": "adverbial clause", "npadvmod": "noun used as an adverb",
        "agent": "by-agent", "dep": "unclassified dependent",
        "pcomp": "clause after a preposition", "dative": "indirect object",
        "oprd": "object predicate", "expl": "expletive", "prt": "particle",
        "case": "possessive marker", "quantmod": "quantifier",
        "preconj": "pre-conjunction", "predet": "pre-determiner",
        "csubj": "clausal subject", "intj": "interjection",
        "parataxis": "loosely joined clause", "nmod": "noun modifier",
        "meta": "meta element", "csubjpass": "passive clausal subject"}
POS = {"NOUN": "noun", "VERB": "verb", "ADJ": "adjective", "ADV": "adverb",
       "PROPN": "proper noun", "NUM": "number", "AUX": "auxiliary",
       "PRON": "pronoun", "DET": "determiner", "ADP": "preposition",
       "CCONJ": "conjunction", "SCONJ": "subordinating conjunction",
       "PART": "particle", "PUNCT": "punctuation", "SYM": "symbol",
       "X": "other", "INTJ": "interjection", "SPACE": "space"}


def parse_tree(s):
    """(label, [(mark, child), ...]) from a canonical string."""
    i = 0

    def label():
        nonlocal i
        j = s.index(":", i)
        k = j + 1
        while k < len(s) and s[k].isupper():
            k += 1
        if k < len(s) and s[k] == ":":
            k += 2              # a lemma has at least one character
            while k < len(s) and s[k] not in "(),":
                k += 1
        out = s[i:k]
        i = k
        return out

    def tree():
        nonlocal i
        lab = label()
        kids = []
        if i < len(s) and s[i] == "(":
            i += 1
            while True:
                m = s[i]
                i += 1
                kids.append((m, tree()))
                if s[i] == ")":
                    i += 1
                    break
                i += 2          # ", "
        return lab, kids
    t = tree()
    if i != len(s):
        raise ValueError(s)
    return t


def gloss(s):
    def word(lab):
        parts = lab.split(":", 2)
        d = DEPS.get(parts[0], parts[0])
        w = POS.get(parts[1], parts[1])
        lem = f" \"{parts[2]}\"" if len(parts) > 2 else ""
        return f"{w}{lem} ({d})"

    def g(t, top=True):
        lab, kids = t
        if not kids:
            return word(lab)
        bits = [f"{'before' if m == '<' else 'after'} it, {g(c, False)}"
                for m, c in kids]
        out = f"{word(lab)} with " + "; ".join(bits)
        return out if top else f"[{out}]"
    try:
        return "a " + g(parse_tree(s))
    except (ValueError, IndexError):
        return "(no reading: the string did not parse)"


def cmd_review(args):
    stem = HERE / f"mine-{args.date}.json"
    J = json.loads(stem.read_text(encoding="utf-8"))
    rows = [r for r in J["rows"] if r["table"] == "Candidates: primary"
            and r["rank"] <= TOP_H and r["replicates"]]
    ver, tf, nlp = tf_setup(args.any_version)
    _, pos = load_positions("primary", {r["subtree"] for r in rows})
    rng = random.Random(SEED)
    picks = {}
    need = set()
    for r in rows:
        occ = sorted(pos[r["subtree"]])
        picks[r["subtree"]] = rng.sample(occ, min(len(occ), 4 * EXAMPLES))
        need |= {d for d, _ in picks[r["subtree"]]}
    texts = {d[0]: d[2] for d in corpus_docs("llm", tf) if d[0] in need}
    docs = {d: nlp(t) for d, t in texts.items()}
    L = [f"# TF-020 review list ({args.date})", "",
         "Private: example sentences from the LLM corpus only. Matched "
         "tokens are in [[double brackets]]. Seeded draw, seed "
         f"{SEED}, candidates in rank order.", ""]
    for r in rows:
        k = r["subtree"]
        L += [f"## {r['rank']}. `{k}`", "",
              f"- Reading: {gloss(k)}.",
              f"- Discovery: LLM {r['llm_n']} in {r['llm_docs']} documents, "
              f"pool {r['pool_n']}, ratio {f2(r['ratio'])}, G2 "
              f"{f2(r['g2'])}; held-out {cci(r['heldout'])}"
              + (f"; arXiv post over pre {cci(r['arxiv'])}"
                 if "arxiv" in r else "") + ".",
              f"- LLM rate {f3(r['llm_rate'])}, author's rate "
              f"{f3(r['author_rate'])} per 1,000 words; domain "
              f"{yn(r['domain'])}.",
              "- ticfinder: " + (
                  "recovers " + ", ".join(f"`{x}`" for x in r["recovers"])
                  if r["recovers"] else "recovers none") + "; overlaps most "
              + ("nothing" if not r["overlap"] else
                 f"`{r['overlap']['key']}` ({r['overlap']['occ']:.0%} of "
                 f"occurrences meet a span, {r['overlap']['find']:.0%} of its"
                 " findings contain one)") + ".", ""]
        seen, n = set(), 0
        for d, offs in picks[k]:
            doc = docs[d]
            at = {t.idx: t for t in doc}
            toks = [at[o] for o in offs if o in at]
            if not toks:
                continue
            sent = toks[0].sent
            if (d, sent.start) in seen:
                continue
            seen.add((d, sent.start))
            mark = {t.i for t in toks}
            txt = "".join((f"[[{t.text}]]" if t.i in mark else t.text)
                          + t.whitespace_ for t in sent)
            L.append(f"{n + 1}. " + " ".join(txt.split()))
            n += 1
            if n == EXAMPLES:
                break
        L.append("")
    REVIEW.parent.mkdir(parents=True, exist_ok=True)
    REVIEW.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {REVIEW}: {len(rows)} candidates", file=sys.stderr)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("selftest")
    s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(fn=cmd_selftest)
    s = sub.add_parser("count")
    s.add_argument("corpus", choices=CORPORA)
    s.add_argument("--any-version", action="store_true")
    s.set_defaults(fn=cmd_count)
    s = sub.add_parser("rank")
    s.add_argument("--force", action="store_true",
                   help="overwrite the frozen candidate list")
    s.set_defaults(fn=cmd_rank)
    s = sub.add_parser("report")
    s.add_argument("--date", help="report date (default today)")
    s.set_defaults(fn=cmd_report)
    s = sub.add_parser("review")
    s.add_argument("--date", required=True, help="the report to read")
    s.add_argument("--any-version", action="store_true")
    s.set_defaults(fn=cmd_review)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
