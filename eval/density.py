#!/usr/bin/env python3
"""Construction density against a Poisson null at the spec pool rate
(roadmap 5.4, TF-019).

  selftest   synthetic rows for paragraph splitting, word counts, finding
             assignment, the Poisson tail, the dense rule, the 3-paragraph
             window and a construction with no rate.
  analyse CORPUS
             ticfinder over one corpus (pool, author or llm) and its
             paragraph table: per paragraph, the document id, the
             paragraph index, the word count and the findings per
             construction. No text. Written under private/density/.
  harvest    (phase 2) the harvested blogs, draft and final.
  report     the tables of the report from the stored paragraph tables.

The cut (fixed before any label was read):

  paragraph  a maximal run of lines of the ticfinder-masked text that each
             hold at least one word character. Words are spaCy is_alpha
             tokens, as ticfinder counts them. A finding belongs to the
             paragraph that holds its start offset.
  dense      for construction c with pool rate r per 1,000 words, a
             paragraph of w words with k findings of c is dense for c when
             k >= 2 and P(X >= k) <= 0.01, X ~ Poisson(r * w / 1000).
  readings   primary: per construction, per paragraph, at 0.01.
             p05: the same at 0.05. window3: windows of 3 consecutive
             paragraphs sliding by one (one window of all paragraphs when a
             document has fewer than 3); a finding is dense when any
             window holding it is. all: every rated construction together,
             r the sum of their rates.

A paragraph counts as dense under a reading when it holds a finding that
is dense under that reading. Under the primary and p05 readings that is
the same as the paragraph being dense.

The null rates are the equal-weight pool rates of table "Rates:
construction" in RATES_JSON. Constructions without a row there have no
rate; they are never dense and are listed with their finding counts.
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

RATES_JSON = HERE / "spec-baseline-2026-11-29.json"   # TF-018 reports
RATES_TABLE = "Rates: construction"
TF_PIN = "572d579f6330"          # ticfinder at 5c20e24 (TF-018)
OUT = ROOT / "private" / "density"
SUMS = OUT / "sha256sums.txt"
CORPORA = ("pool", "author", "llm")
ALPHA = 0.01
ALPHA2 = 0.05
WINDOW = 3
READINGS = ("primary", "p05", "window3", "all")
BOOT_SEED = 19019
DRAWS = 2000
MIN_FINDINGS = 20                # H2: per-construction rows
ALL = "*"                        # key of the all-constructions reading


# ------------------------------------------------------------- the cut

_WORD = re.compile(r"\w")


def paragraphs(masked):
    """[(start, end)] of each paragraph in the masked text: maximal runs of
    lines that hold a word character. end is the end of the last line,
    before its newline."""
    out, cur, pos = [], None, 0
    for line in masked.split("\n"):
        lo, hi = pos, pos + len(line)
        if _WORD.search(line):
            cur = [lo, hi] if cur is None else [cur[0], hi]
        elif cur is not None:
            out.append(tuple(cur))
            cur = None
        pos = hi + 1
    if cur is not None:
        out.append(tuple(cur))
    return out


def paragraph_of(spans, offset):
    """Index of the paragraph holding offset, or None."""
    import bisect
    i = bisect.bisect_right([a for a, _ in spans], offset) - 1
    if i >= 0 and spans[i][0] <= offset < spans[i][1]:
        return i
    return None


def paragraph_words(spans, tokens):
    """Words per paragraph. tokens is a spaCy Doc (or any sequence of
    tokens with idx and is_alpha)."""
    w = [0] * len(spans)
    for t in tokens:
        if t.is_alpha:
            i = paragraph_of(spans, t.idx)
            if i is None:
                raise ValueError(f"word at {t.idx} outside every paragraph")
            w[i] += 1
    return w


def poisson_tail(lam, k):
    """P(X >= k) for X ~ Poisson(lam). Standard library only. Sums the
    lower terms when they are under half, otherwise the upper terms, so
    small tails keep their precision."""
    if k <= 0:
        return 1.0
    if lam <= 0:
        return 0.0

    def pmf(i):
        return math.exp(i * math.log(lam) - lam - math.lgamma(i + 1))
    lower = math.fsum(pmf(i) for i in range(k))
    if lower < 0.5:
        return 1.0 - lower
    terms, i = [], k
    while True:
        t = pmf(i)
        terms.append(t)
        if i > lam and t < 1e-17 * max(terms):
            break
        i += 1
    return math.fsum(terms)


def is_dense(k, words, rate, alpha=ALPHA):
    """The dense rule for one construction in one stretch of text."""
    if rate is None or k < 2:
        return False
    return poisson_tail(rate * words / 1000, k) <= alpha


def _windows(n, size=WINDOW):
    """Index ranges of the sliding windows over n paragraphs."""
    if n == 0:
        return []
    if n < size:
        return [range(n)]
    return [range(j, j + size) for j in range(n - size + 1)]


def dense_flags(paras, rates, reading):
    """paras: [{"words": w, "counts": {cid: k}}] for one document, in order.
    Returns, per paragraph, the set of keys with a dense finding there
    under the reading: construction ids, or ALL for the all reading.
    Constructions without a rate are never dense."""
    out = [set() for _ in paras]
    if reading in ("primary", "p05"):
        alpha = ALPHA if reading == "primary" else ALPHA2
        for p, o in zip(paras, out):
            for c, k in p["counts"].items():
                if is_dense(k, p["words"], rates.get(c), alpha):
                    o.add(c)
    elif reading == "all":
        rsum = sum(rates.values())
        for p, o in zip(paras, out):
            k = sum(n for c, n in p["counts"].items() if c in rates)
            if is_dense(k, p["words"], rsum):
                o.add(ALL)
    elif reading == "window3":
        for win in _windows(len(paras)):
            w = sum(paras[i]["words"] for i in win)
            ks = Counter()
            for i in win:
                ks.update(paras[i]["counts"])
            for c, k in ks.items():
                if is_dense(k, w, rates.get(c)):
                    for i in win:
                        if paras[i]["counts"].get(c):
                            out[i].add(c)
    else:
        raise ValueError(reading)
    return out


# ------------------------------------------------------------ selftest
#
# Synthetic rows only, written before the code they test.

T1 = "Alpha beta.\nGamma delta.\n\nEpsilon zeta."
T2 = "Alpha one.\n          \nBeta two."              # fully masked line
T3 = "Intro line:\n- one\n- two\n- three\n\nAfter the list."
T4 = "\n\nLead.\n  ...  \nTail.\n\n"                 # no word character
T5 = "The cat sat.\n\nTwo dogs, 3 birds and x86 cores."

SPLIT_ROWS = [
    ("blank line ends a paragraph", T1, [(0, 24), (26, 39)]),
    ("fully masked line ends a paragraph", T2, [(0, 10), (22, 31)]),
    ("a list is one paragraph", T3, [(0, 31), (33, 48)]),
    ("line with no word character, leading and trailing blanks", T4,
     [(2, 7), (16, 21)]),
    ("empty text", "", []),
    ("whitespace only", "   \n \n", []),
    ("no trailing newline, one line", "Only.", [(0, 5)]),
]

ASSIGN_ROWS = [
    ("first character of paragraph 0", T1, 0, 0),
    ("start inside the second line of paragraph 0", T1, 14, 0),
    ("first character of paragraph 1", T1, 26, 1),
    ("last character of paragraph 1", T1, 38, 1),
    ("offset on the blank line", T1, 25, None),
    ("newline after paragraph 0", T1, 24, None),
    ("list item belongs to the list paragraph", T3, 20, 0),
]

WORD_ROWS = [
    ("is_alpha tokens only, per paragraph", T5, [3, 5]),
    ("list paragraph", T3, [5, 3]),
]

TAIL_ROWS = [   # (lam, k, P(X >= k)) from closed forms
    (1.0, 2, 1 - 2 / math.e),                       # 0.264241...
    (0.5, 1, 1 - math.exp(-0.5)),
    (2.0, 3, 1 - 5 * math.exp(-2)),
    (10.0, 10, 0.5420702855281478),
    (0.1, 5, 7.6678017e-08),                        # series
    (0.0, 1, 0.0),
    (3.0, 0, 1.0),
    (0.0, 0, 1.0),
]

DENSE_ROWS = [  # (name, k, words, rate, alpha, dense)
    ("k = 1 never dense, however unlikely", 1, 1000, 0.01, ALPHA, False),
    ("k = 0", 0, 100, 1.0, ALPHA, False),
    ("k = 2 in a short paragraph", 2, 50, 0.6, ALPHA, True),
    ("k = 2 in a long paragraph", 2, 2000, 0.6, ALPHA, False),
    ("k = 2 tricolons in 100 words at 0.01", 2, 100, 2.831, ALPHA, False),
    ("k = 2 tricolons in 100 words at 0.05", 2, 100, 2.831, ALPHA2, True),
    ("k = 3 tricolons in 100 words", 3, 100, 2.831, ALPHA, True),
    ("rate 0 with k = 2", 2, 100, 0.0, ALPHA, True),
    ("no rate", 3, 50, None, ALPHA, False),
]

RATES = {"TRICOLON": 2.831, "CLOSER": 0.0315, "EM_DASH": 0.1275}


def P(w, **c):
    return {"words": w, "counts": c}


FLAG_ROWS = [   # (name, reading, paras, expected per-paragraph key sets)
    ("primary: two tricolons in a short paragraph", "primary",
     [P(40, TRICOLON=2), P(40, TRICOLON=1)], [{"TRICOLON"}, set()]),
    ("primary: one finding per paragraph is never dense", "primary",
     [P(20, TRICOLON=1), P(20, TRICOLON=1), P(20, TRICOLON=1)],
     [set(), set(), set()]),
    ("window3: one per paragraph over 3 short paragraphs is dense",
     "window3", [P(20, TRICOLON=1), P(20, TRICOLON=1), P(20, TRICOLON=1)],
     [{"TRICOLON"}] * 3),
    ("window3: a paragraph without a finding is not counted", "window3",
     [P(20, TRICOLON=2), P(20), P(20, TRICOLON=1)],
     [{"TRICOLON"}, set(), {"TRICOLON"}]),
    ("window3: findings 4 paragraphs apart share no window", "window3",
     [P(20, CLOSER=1), P(20), P(20), P(20), P(20, CLOSER=1)],
     [set()] * 5),
    ("window3: under 3 paragraphs is one window", "window3",
     [P(30, CLOSER=1), P(30, CLOSER=1)], [{"CLOSER"}, {"CLOSER"}]),
    ("window3: dense window at the end only", "window3",
     [P(500, TRICOLON=1), P(500), P(10, TRICOLON=1), P(10, TRICOLON=2),
      P(10)],
     [set(), set(), {"TRICOLON"}, {"TRICOLON"}, set()]),
    ("p05: two tricolons in 100 words", "p05",
     [P(100, TRICOLON=2)], [{"TRICOLON"}]),
    ("primary: the same is not dense at 0.01", "primary",
     [P(100, TRICOLON=2)], [set()]),
    ("all: two constructions, one each, short paragraph", "all",
     [P(30, CLOSER=1, EM_DASH=1)], [{ALL}]),
    ("primary: the same is not dense per construction", "primary",
     [P(30, CLOSER=1, EM_DASH=1)], [set()]),
    ("no rate: never dense, and not counted by all", "primary",
     [P(10, NO_RATE=5)], [set()]),
    ("no rate under all", "all", [P(10, NO_RATE=5, CLOSER=1)], [set()]),
    ("empty document", "window3", [], []),
]


def blank_tokenizer():
    import spacy
    return spacy.blank("en")


def cmd_selftest(args):
    rows = 0
    fails = []

    def check(name, got, want):
        nonlocal rows
        rows += 1
        ok = got == want
        if not ok:
            fails.append(name)
        if not ok or args.verbose:
            print(f"{'ok ' if ok else 'FAIL'} {name}" +
                  ("" if ok else f"\n     want {want!r}\n     got  {got!r}"))

    def run(name, fn, *a):
        try:
            return fn(*a)
        except NotImplementedError:
            return "not implemented"

    for name, text, want in SPLIT_ROWS:
        check(f"split: {name}", run(name, paragraphs, text), want)
    for name, text, off, want in ASSIGN_ROWS:
        sp = run(name, paragraphs, text)
        got = run(name, paragraph_of, sp, off) if isinstance(sp, list) \
            else sp
        check(f"assign: {name}", got, want)
    nlp = blank_tokenizer()
    for name, text, want in WORD_ROWS:
        sp = run(name, paragraphs, text)
        got = run(name, paragraph_words, sp, nlp.make_doc(text)) \
            if isinstance(sp, list) else sp
        check(f"words: {name}", got, want)
    for lam, k, want in TAIL_ROWS:
        got = run("tail", poisson_tail, lam, k)
        ok = isinstance(got, float) and (
            abs(got - want) <= 1e-12 if want == 0 or want > 1e-6
            else abs(got - want) / want < 1e-5)
        check(f"tail: lam={lam} k={k}", "ok" if ok else got,
              "ok")
    for name, k, w, r, al, want in DENSE_ROWS:
        check(f"dense: {name}", run(name, is_dense, k, w, r, al), want)
    for name, reading, paras, want in FLAG_ROWS:
        check(f"flags: {name}", run(name, dense_flags, paras, RATES, reading),
              want)
    print(f"selftest: {rows - len(fails)}/{rows} rows pass")
    return 1 if fails else 0


# -------------------------------------------------------------- rates

def load_rates(path=RATES_JSON):
    """{construction: pool_equal rate per 1,000 words} and the source
    record every table and report carries."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    rates = {r["construction"]: r["pool_equal"]["rate"]
             for r in d["rows"] if r["table"] == RATES_TABLE}
    src = {"file": Path(path).name, "kind": d["kind"],
           "generated": d["generated"], "table": RATES_TABLE,
           "field": "pool_equal.rate", "pool_used": d["pool_used"],
           "tf_sha256": d["tf_sha256"], "tf_commit": d["tf_commit"],
           "sha256": hashlib.sha256(Path(path).read_bytes())
           .hexdigest()[:12], "constructions": len(rates)}
    return rates, src


# ------------------------------------------------------------- analyse

def tf_setup(any_version=False):
    import arxiv_rates as AR
    import spec_baseline as SB
    ver = AR.tf_version()
    if ver["sha256"] != TF_PIN and not any_version:
        sys.exit(f"ticfinder is {ver['sha256']}, not the pinned {TF_PIN}; "
                 "pass --any-version to run anyway")
    tf = AR.load_tf()
    nlp = tf.load_model("en_core_web_md")
    nlp.max_length = 5_000_000
    extra, _ = SB.phrase_setup(tf)
    return ver, tf, nlp, extra


def corpus_docs(corpus):
    """(id, source, text, suffix, path-or-None) for each document, with
    the text prepared as the corpus's own script prepares it."""
    import spec_baseline as SB
    if corpus == "pool":
        _, docs = SB.load_docs()
        for src in SB.SOURCES:
            for rec in docs[src]:
                yield (rec["id"], src, SB.kept_text(rec)[1], SB.SUFFIX[src],
                       None)
    elif corpus == "llm":
        import llm_specs as LS
        for rec in LS.load_docs():
            yield rec["id"], "llm", LS.kept_text(rec)[1], LS.ANALYSE_AS, None
    elif corpus == "author":
        root, files = SB.author_files()
        for p in files:
            yield (SB.sha16(str(p.relative_to(root))), "author",
                   p.read_text(encoding="utf-8"), p.suffix, p)
    else:
        raise ValueError(corpus)


def doc_paragraphs(tf, nlp, extra, text, suffix, path=None, tmpdir=None):
    """ticfinder on one document and its paragraph rows. Returns (findings,
    stats, spans, words, counts, orphans): counts is one Counter per
    paragraph; orphans counts findings whose start is in no paragraph."""
    if path is None:
        tmpdir.mkdir(parents=True, exist_ok=True)
        tmp = tmpdir / ("doc" + suffix)
        tmp.write_text(text, encoding="utf-8")
        try:
            fs, st = tf.analyse(str(tmp), nlp, None, extra, set())
        finally:
            tmp.unlink()
        md = tf.is_markdown_path(tmp)
    else:
        fs, st = tf.analyse(str(path), nlp, None, extra, set())
        md = tf.is_markdown_path(path)
    masked = tf.mask_markdown(text, {}, tf.CODE_MASK, markdown=md)
    spans = paragraphs(masked)
    words = paragraph_words(spans, nlp.make_doc(masked))
    if sum(words) != st["words"]:
        raise ValueError(f"paragraph words {sum(words)} != ticfinder "
                         f"words {st['words']}")
    counts = [Counter() for _ in spans]
    para_of, orphans = [], 0
    for f in fs:
        i = paragraph_of(spans, f.start)
        para_of.append(i)
        if i is None:
            orphans += 1
        else:
            counts[i][f.construction] += 1
    return fs, st, spans, words, counts, para_of, orphans


STORED = {   # the per-document tables of the TF-018 runs, for a cross-check
    "pool": ROOT / "private" / "specs" / "per_doc.jsonl",
    "author": ROOT / "private" / "specs" / "author.jsonl",
    "llm": ROOT / "private" / "llm-specs" / "per_doc.jsonl",
}


def stored_counts(corpus):
    p = STORED[corpus]
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            out[r["id"]] = (r["tf_sha256"], r["words"],
                            r["counts"]["construction"])
    return out


def table_path(corpus):
    return OUT / f"{corpus}.jsonl"


def write_sums():
    lines = []
    for p in sorted(OUT.glob("*.jsonl")) + sorted(OUT.glob("*.json")):
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                     f"{p.name}\n")
    SUMS.write_text("".join(lines), encoding="utf-8")


def cmd_analyse(args):
    rates, src = load_rates()
    load0 = os.getloadavg()
    t0 = time.monotonic()
    ver, tf, nlp, extra = tf_setup(args.any_version)
    stored = stored_counts(args.corpus)
    rows, n_doc, n_words, orphans = [], 0, 0, 0
    match = mismatch = unstored = 0
    for did, source, text, suffix, path in corpus_docs(args.corpus):
        fs, st, spans, words, counts, _, orph = doc_paragraphs(
            tf, nlp, extra, text, suffix, path, OUT / "tmp")
        n_doc += 1
        n_words += st["words"]
        orphans += orph
        for i, (w, c) in enumerate(zip(words, counts)):
            rows.append({"doc": did, "source": source, "para": i,
                         "words": w, "counts": dict(sorted(c.items()))})
        s = stored.get(did)
        if s is None or s[0] != ver["sha256"]:
            unstored += 1
        elif s[1] == st["words"] and s[2] == dict(
                Counter(f.construction for f in fs)):
            match += 1
        else:
            mismatch += 1
        if n_doc % 50 == 0:
            print(f"  {n_doc} documents, {n_words:,} words, "
                  f"{time.monotonic() - t0:.0f}s", file=sys.stderr,
                  flush=True)
    try:
        (OUT / "tmp").rmdir()
    except OSError:
        pass
    secs = round(time.monotonic() - t0, 1)
    meta = {"meta": {"corpus": args.corpus, "tf_sha256": ver["sha256"],
                     "tf_commit": ver["commit"], "rates": src,
                     "generated": time.strftime("%Y-%m-%d"),
                     "documents": n_doc, "paragraphs": len(rows),
                     "words": n_words, "orphan_findings": orphans,
                     "stored_check": {"match": match, "mismatch": mismatch,
                                      "not_stored": unstored},
                     "load_average_start": [round(x, 2) for x in load0],
                     "seconds": secs,
                     "ids": "sha16 of the path relative to WRITING_SAMPLES"
                     if args.corpus == "author" else "corpus record id"}}
    OUT.mkdir(parents=True, exist_ok=True)
    table_path(args.corpus).write_text(
        "".join(json.dumps(r) + "\n" for r in [meta] + rows),
        encoding="utf-8")
    write_sums()
    m = meta["meta"]
    print(f"{args.corpus}: {n_doc} documents, {len(rows):,} paragraphs, "
          f"{n_words:,} words, {orphans} findings outside a paragraph; "
          f"stored tables match {match}, differ {mismatch}, absent "
          f"{unstored}; load {m['load_average_start'][0]} at start, "
          f"{secs:.0f} s", file=sys.stderr)
    return 0


# -------------------------------------------------------------- report

def load_table(corpus):
    p = table_path(corpus)
    if not p.exists():
        return None, None
    lines = p.read_text(encoding="utf-8").splitlines()
    meta = json.loads(lines[0])["meta"]
    docs = defaultdict(list)
    for line in lines[1:]:
        r = json.loads(line)
        docs[(r["source"], r["doc"])].append(r)
    for v in docs.values():
        v.sort(key=lambda r: r["para"])
    return meta, docs


def doc_summary(paras, rates):
    """Per document: paragraphs, findings per construction, and per
    reading the paragraphs with a dense finding (any key) and per key."""
    out = {"paras": len(paras), "findings": Counter(), "any": {},
           "per": {}, "fdense": {}}
    for p in paras:
        out["findings"].update(p["counts"])
    for rd in READINGS:
        flags = dense_flags(paras, rates, rd)
        out["any"][rd] = sum(1 for f in flags if f)
        per = Counter()
        fd = Counter()
        for p, f in zip(paras, flags):
            for c in f:
                per[c] += 1
            for c, k in p["counts"].items():
                if c in f or (ALL in f and c in rates):
                    fd[c] += k
        out["per"][rd] = per
        out["fdense"][rd] = fd
    return out


class DocBoot:
    """Bootstrap over documents: ratio of sums, percentile interval."""

    def __init__(self, n, draws=DRAWS, seed=BOOT_SEED):
        import numpy as np
        self.np = np
        self.idx = np.random.default_rng(seed).integers(0, n, (draws, n))

    def ratio(self, num, den, scale=100.0):
        np = self.np
        num = np.asarray(num, dtype=float)
        den = np.asarray(den, dtype=float)
        v = num.sum() / den.sum() * scale if den.sum() else math.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            b = num[self.idx].sum(1) / den[self.idx].sum(1) * scale
        b = b[~np.isnan(b)]
        lo, hi = (np.percentile(b, [2.5, 97.5]) if len(b) else
                  (math.nan, math.nan))
        return {"value": round(float(v), 4), "lo": round(float(lo), 4),
                "hi": round(float(hi), 4)}


SOURCE_NAMES = {"peps": "PEPs", "ietf": "IETF RFCs", "rust": "Rust RFCs",
                "riscv": "RISC-V", "opentitan": "OpenTitan"}


def h2_groups():
    """(group key, label, corpus, source filter) for H2."""
    g = [("pool", "spec pool", "pool", None)]
    g += [(f"pool:{s}", f"pool: {n}", "pool", s)
          for s, n in SOURCE_NAMES.items()]
    g += [("author", "author's specs", "author", None),
          ("llm", "LLM corpus", "llm", None)]
    return g


def h2_rows(rates):
    rows, metas, unrated = [], {}, {}
    tables = {c: load_table(c) for c in CORPORA}
    for gkey, label, corpus, srcf in h2_groups():
        meta, docs = tables[corpus]
        if meta is None:
            continue
        metas[corpus] = meta
        sums = [doc_summary(v, rates) for (s, _), v in sorted(docs.items())
                if srcf is None or s == srcf]
        sums = [x for x in sums if x["paras"]]
        B = DocBoot(len(sums))
        P = [x["paras"] for x in sums]
        fall = Counter()
        for x in sums:
            fall.update(x["findings"])
        if srcf is None:
            unrated[corpus] = {c: n for c, n in sorted(fall.items())
                               if c not in rates}
        base = {"group": gkey, "label": label, "documents": len(sums),
                "paragraphs": sum(P)}
        for rd in READINGS:
            rows.append({"table": "H2: any construction", "key": gkey,
                         "reading": rd, **base,
                         "share": B.ratio([x["any"][rd] for x in sums], P)})
        for c in sorted(fall, key=lambda c: (-fall[c], c)):
            if c not in rates or fall[c] < MIN_FINDINGS:
                continue
            r = {"table": "H2: per construction", "key": f"{gkey}|{c}",
                 "construction": c, **base, "findings": fall[c],
                 "rate": rates[c]}
            for rd in ("primary", "p05", "window3"):
                r[rd] = B.ratio([x["per"][rd][c] for x in sums], P)
                r[rd + "_findings"] = B.ratio(
                    [x["fdense"][rd][c] for x in sums],
                    [x["findings"][c] for x in sums])
            rows.append(r)
    return rows, metas, unrated


def fmt(x, nd=2):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) \
        else f"{x:.{nd}f}"


def ci(d):
    return f"{fmt(d['value'])} ({fmt(d['lo'])} to {fmt(d['hi'])})"


def h2_verdict(rows):
    get = {(r["key"], r["reading"]): r["share"]["value"]
           for r in rows if r["table"] == "H2: any construction"}
    pool, auth, llm = (get.get((g, "primary")) for g in
                       ("pool", "author", "llm"))
    lim = 2 * ALPHA * 100
    parts = []
    ok = True
    for name, v in (("spec pool", pool), ("author's specs", auth)):
        if v is None:
            parts.append(f"{name}: no table")
            ok = False
            continue
        parts.append(f"{name} {v:.2f}% {'<=' if v <= lim else '>'} "
                     f"{lim:.0f}%")
        ok &= v <= lim
    if pool is not None and llm is not None:
        parts.append(f"LLM corpus {llm:.2f}% {'>=' if llm >= 2 * pool else '<'}"
                     f" 2 x pool ({2 * pool:.2f}%)")
        ok &= llm >= 2 * pool
    else:
        ok = False
    return ok, parts


def report_lines(rates, src, rows, metas, unrated):
    L = []
    L.append(f"Null rates: `{src['file']}` ({src['generated']}), table "
             f"\"{src['table']}\", field `{src['field']}`, "
             f"{src['constructions']} constructions; written at ticfinder "
             f"{src['tf_commit']} (sha256 {src['tf_sha256']}).")
    for c, m in metas.items():
        L.append(f"- `{c}` table: ticfinder {m['tf_commit']} (sha256 "
                 f"{m['tf_sha256']}), {m['documents']} documents, "
                 f"{m['paragraphs']:,} paragraphs, {m['words']:,} words, "
                 f"{m['orphan_findings']} findings outside a paragraph.")
    L.append("")
    L.append("### H2: paragraphs with a dense construction (%)")
    L.append("")
    L.append(f"Rates: `{src['file']}`; tables at ticfinder "
             + ", ".join(sorted({m['tf_sha256'] for m in metas.values()}))
             + f". Bootstrap over documents, seed {BOOT_SEED}, {DRAWS} "
             "draws.")
    L.append("")
    L.append("| corpus | documents | paragraphs | primary | p05 | window3 "
             "| all |")
    L.append("|---|---|---|---|---|---|---|")
    by = defaultdict(dict)
    for r in rows:
        if r["table"] == "H2: any construction":
            by[r["key"]][r["reading"]] = r
    for g, d in by.items():
        r0 = d["primary"]
        L.append(f"| {r0['label']} | {r0['documents']} | "
                 f"{r0['paragraphs']:,} | "
                 + " | ".join(ci(d[rd]["share"]) for rd in READINGS) + " |")
    L.append("")
    ok, parts = h2_verdict(rows)
    L.append(f"H2 {'holds' if ok else 'fails'}: " + "; ".join(parts) + ".")
    L.append("")
    L.append("### H2 per construction")
    L.append("")
    L.append(f"Constructions with {MIN_FINDINGS} or more findings in the "
             "group. Paragraphs dense for the construction (%), then the "
             "share of its findings in such a paragraph (%).")
    L.append("")
    L.append("| group / construction | findings | rate | primary | p05 | "
             "window3 | findings dense, primary | findings dense, window3 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["table"] != "H2: per construction":
            continue
        L.append(f"| {r['group']} / `{r['construction']}` | {r['findings']} "
                 f"| {fmt(r['rate'], 3)} | {ci(r['primary'])} | "
                 f"{ci(r['p05'])} | {ci(r['window3'])} | "
                 f"{ci(r['primary_findings'])} | "
                 f"{ci(r['window3_findings'])} |")
    L.append("")
    L.append("Constructions without a pool rate (left out), findings:")
    L.append("")
    for c, d in unrated.items():
        L.append(f"- {c}: " + (", ".join(f"`{k}` {n}" for k, n in d.items())
                              or "none"))
    return L


def cmd_report(args):
    rates, src = load_rates()
    rows, metas, unrated = h2_rows(rates)
    L = report_lines(rates, src, rows, metas, unrated)
    text = "\n".join(L) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"schema": 1, "kind": "density", "rates": src, "tables": metas,
             "unrated": unrated, "rows": rows}, indent=1) + "\n",
            encoding="utf-8")
    return 0


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("selftest", help="synthetic rows")
    s.add_argument("-v", "--verbose", action="store_true")
    a = sub.add_parser("analyse", help="ticfinder over one corpus and its "
                       "paragraph table")
    a.add_argument("corpus", choices=CORPORA)
    a.add_argument("--any-version", action="store_true",
                   help=f"run when ticfinder is not at {TF_PIN}")
    sub.add_parser("harvest", help="(phase 2) the harvested blogs")
    r = sub.add_parser("report", help="the report from the stored tables")
    r.add_argument("--out", metavar="PATH", help="also write the text")
    r.add_argument("--json", metavar="PATH", help="also write the rows")
    args = ap.parse_args()
    if args.cmd == "harvest":
        sys.exit("harvest is built in phase 2")
    if args.cmd != "selftest" and \
            "private/" not in (ROOT / ".gitignore").read_text():
        sys.exit("private/ is not in .gitignore; refusing to write there")
    rc = {"selftest": cmd_selftest, "analyse": cmd_analyse,
          "report": cmd_report}[args.cmd](args)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
