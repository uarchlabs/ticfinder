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
  harvest    ticfinder on the draft (first commit, read with git show)
             and the final of each harvested blog, their paragraph
             tables, and the labelled findings matched to the draft by
             fingerprint (private/tf019/, with text).
  report     the tables of the report from the stored paragraph tables.
  rates      write tools/ticfinder-density-rates.json, the null rates
             ticfinder --density reads, from RATES_JSON.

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
        rows.append({"table": "H2: any construction", "key": gkey, **base,
                     "share": {rd: B.ratio([x["any"][rd] for x in sums], P)
                               for rd in READINGS}})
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


# ------------------------------------------------------------- harvest

TF019 = ROOT / "private" / "tf019"
LABELS = TF019 / "harvest-labels.jsonl"   # harvest.py --out, migrated copy
LABEL_ROWS = TF019 / "label-rows.jsonl"   # labelled findings, with text
PLACED = TF019 / "accepted-placed.jsonl"  # sensitivity: dropped accepted
PLACE_MIN = 0.6                           # harvest.py's rewrite threshold
BLOG_TABLE = {"draft": OUT / "blogs-draft.jsonl",
              "final": OUT / "blogs-final.jsonl"}
OUTCOMES = ("rewritten", "deleted", "accepted")
ALL_KEY = "all constructions"


def pacino():
    p = os.environ.get("PACINO")
    if not p or not Path(p).is_dir():
        sys.exit("PACINO is not set; source tools/setup.sh")
    return Path(p)


def git_read(repo, *a):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True).stdout


def finding_dense(c, flags, rated, reading):
    if reading == "all":
        return rated and ALL in flags
    return c in flags


def cmd_harvest(args):
    rates, src = load_rates()
    labels = Path(args.labels)
    rows = [json.loads(x) for x in labels.read_text(encoding="utf-8")
            .splitlines() if x.strip()]
    repo = pacino()
    load0 = os.getloadavg()
    t0 = time.monotonic()
    ver, tf, nlp, extra = tf_setup(args.any_version)
    tables = {"draft": [], "final": []}
    out, excl, placed = [], Counter(), []
    docs_meta = {}

    def place(r, fs, pof, flags):
        """Sensitivity only, not part of the cut: an accepted finding
        whose fingerprint is not in the draft, placed at the draft finding
        of the same construction whose sentence is most similar."""
        import difflib
        ctx = " ".join(r["context"].split()).lower()
        best, bi = 0.0, None
        for f, i in zip(fs, pof):
            if f.construction != r["construction"] or i is None:
                continue
            sim = difflib.SequenceMatcher(
                None, ctx, " ".join(f.context.split()).lower()).ratio()
            if sim > best:
                best, bi = sim, i
        rated = r["construction"] in rates
        return {"doc": Path(r["doc"]).name, "fp": r["fp"],
                "construction": r["construction"], "similarity":
                round(best, 2), "para": bi, "rated": rated,
                "dense": {rd: bi is not None and finding_dense(
                    r["construction"], flags[rd][bi], rated, rd)
                    for rd in READINGS}}
    for doc in sorted({r["doc"] for r in rows}):
        revs = git_read(repo, "log", "--follow", "--format=%h", "--",
                        doc).split()
        first = revs[-1]
        rrevs = {r["version"] for r in rows
                 if r["doc"] == doc and r["label"] == "removed"}
        if rrevs - {first}:
            sys.exit(f"{doc}: removed rows name {rrevs}, first commit "
                     f"{first}")
        texts = {"draft": (git_read(repo, "show", f"{first}:{doc}"), None),
                 "final": (None, repo / doc)}
        found = {}
        name = Path(doc).name
        for v, (text, path) in texts.items():
            if text is None:
                text = path.read_text(encoding="utf-8")
            fs, st, spans, words, counts, pof, orph = doc_paragraphs(
                tf, nlp, extra, text, ".md", path, OUT / "tmp")
            for f in fs:
                f.fp = tf.fingerprint(f)
            paras = [{"words": w, "counts": dict(sorted(c.items()))}
                     for w, c in zip(words, counts)]
            for i, p in enumerate(paras):
                tables[v].append({"doc": name, "source": v, "para": i, **p})
            flags = {rd: dense_flags(paras, rates, rd) for rd in READINGS}
            found[v] = (fs, pof, flags)
            excl[f"{v} findings outside a paragraph"] += orph
        docs_meta[name] = {"draft_commit": first}
        fs, pof, flags = found["draft"]
        by_fp = defaultdict(list)
        for f, i in zip(fs, pof):
            by_fp[f.fp].append([f, i, False])
        final_fps = {f.fp for f in found["final"][0]}
        for r in (r for r in rows if r["doc"] == doc):
            if r["label"] == "open":
                excl["open (left out)"] += 1
                continue
            outcome = r["removal"] if r["label"] == "removed" else "accepted"
            if outcome == "accepted" and r["fp"] not in final_fps:
                sys.exit(f"{doc}: accepted {r['fp']} not in the final")
            cands = [x for x in by_fp.get(r["fp"], []) if not x[2]]
            if not cands:
                excl["accepted, not in the draft (left out)"
                     if outcome == "accepted" else
                     "removed, not in the draft (error)"] += 1
                if outcome == "accepted":
                    placed.append(place(r, fs, pof, flags))
                continue
            if outcome != "accepted":
                same = [x for x in cands if x[0].line == r["line"]]
                cands = same or cands
            x = cands[0]
            x[2] = True
            f, i = x[0], x[1]
            if i is None:
                excl["in no draft paragraph (left out)"] += 1
                continue
            rated = f.construction in rates
            if not rated:
                excl[f"no pool rate: {f.construction} (left out)"] += 1
            out.append({"doc": name, "fp": r["fp"],
                        "construction": f.construction,
                        "pattern": f.pattern or "-", "outcome": outcome,
                        "para": i, "rated": rated,
                        "dense": {rd: finding_dense(f.construction,
                                                    flags[rd][i], rated, rd)
                                  for rd in READINGS},
                        "text": f.text, "context": f.context})
    if excl["removed, not in the draft (error)"]:
        sys.exit("a removed finding is not in its draft")
    secs = round(time.monotonic() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    TF019.mkdir(parents=True, exist_ok=True)
    try:
        (OUT / "tmp").rmdir()
    except OSError:
        pass
    for v, t in tables.items():
        meta = {"meta": {"corpus": f"blogs-{v}", "tf_sha256": ver["sha256"],
                         "tf_commit": ver["commit"], "rates": src,
                         "generated": time.strftime("%Y-%m-%d"),
                         "documents": len(docs_meta),
                         "paragraphs": len(t),
                         "words": sum(r["words"] for r in t),
                         "docs": docs_meta,
                         "labels": labels.name,
                         "labels_sha256": hashlib.sha256(
                             labels.read_bytes()).hexdigest()[:12],
                         "load_average_start": [round(x, 2) for x in load0],
                         "seconds": secs}}
        BLOG_TABLE[v].write_text("".join(json.dumps(r) + "\n"
                                         for r in [meta] + t),
                                 encoding="utf-8")
    LABEL_ROWS.write_text(json.dumps({"meta": {
        "tf_sha256": ver["sha256"], "rates": src, "excluded": dict(excl),
        "labels": labels.name}}) + "\n" + "".join(
        json.dumps(r) + "\n" for r in out), encoding="utf-8")
    PLACED.write_text("".join(json.dumps(r) + "\n" for r in placed),
                      encoding="utf-8")
    write_sums()
    print(f"blogs: {len(docs_meta)} documents, {len(out)} labelled "
          f"findings measured in the draft, {secs:.0f} s", file=sys.stderr)
    for k, n in sorted(excl.items()):
        print(f"  {k}: {n}", file=sys.stderr)
    return 0


# -------------------------------------------------------------- report

class Boot:
    """Bootstrap over units (documents or paragraphs): ratio of sums,
    percentile interval."""

    def __init__(self, n, draws=DRAWS, seed=BOOT_SEED):
        import numpy as np
        self.np = np
        self.idx = np.random.default_rng(seed).integers(0, n, (draws, n))

    def _pct(self, b):
        np = self.np
        b = b[~np.isnan(b)]
        if not len(b):
            return math.nan, math.nan
        lo, hi = np.percentile(b, [2.5, 97.5])
        return float(lo), float(hi)

    def ratio(self, num, den, scale=100.0):
        np = self.np
        num = np.asarray(num, dtype=float)
        den = np.asarray(den, dtype=float)
        v = num.sum() / den.sum() * scale if den.sum() else math.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            b = num[self.idx].sum(1) / den[self.idx].sum(1) * scale
        lo, hi = self._pct(b)
        return jci(v, lo, hi)

    def diff(self, n1, d1, n2, d2):
        """n1/d1 - n2/d2, each a ratio of sums over the same units."""
        np = self.np
        a = [np.asarray(x, dtype=float) for x in (n1, d1, n2, d2)]
        s = [x.sum() for x in a]
        v = (s[0] / s[1] - s[2] / s[3]) if s[1] and s[3] else math.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            b = [x[self.idx].sum(1) for x in a]
            bd = b[0] / b[1] - b[2] / b[3]
        lo, hi = self._pct(bd)
        return jci(v, lo, hi)


DocBoot = Boot


def jnum(x, nd=4):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) \
        else round(float(x), nd)


def jci(v, lo, hi):
    return {"value": jnum(v), "lo": jnum(lo), "hi": jnum(hi)}


def load_label_rows():
    if not LABEL_ROWS.exists():
        return None, []
    lines = LABEL_ROWS.read_text(encoding="utf-8").splitlines()
    return json.loads(lines[0])["meta"], [json.loads(x) for x in lines[1:]]


def side(rows):
    n = Counter(r["outcome"] for r in rows)
    rw, de, ac = n["rewritten"], n["deleted"], n["accepted"]
    return {"rewritten": rw, "deleted": de, "accepted": ac,
            "prec": jnum(rw / (rw + ac)) if rw + ac else None,
            "removed": jnum((rw + de) / (rw + de + ac))
            if rw + de + ac else None}


def h1_rows(label_rows):
    rated = [r for r in label_rows if r["rated"]]
    nrew = Counter(r["construction"] for r in rated
                   if r["outcome"] == "rewritten")
    keys = [ALL_KEY] + sorted((c for c, n in nrew.items() if n >= 10),
                              key=lambda c: (-nrew[c], c))
    out = []
    for key in keys:
        sel = rated if key == ALL_KEY else \
            [r for r in rated if r["construction"] == key]
        units = sorted({(r["doc"], r["para"]) for r in sel})
        ui = {u: j for j, u in enumerate(units)}
        for rd in READINGS:
            cnt = defaultdict(lambda: [0] * len(units))
            for r in sel:
                d = "d" if r["dense"][rd] else "n"
                cnt[d + r["outcome"]][ui[(r["doc"], r["para"])]] += 1
            g = {k: cnt[k] for k in [s + o for s in "dn" for o in OUTCOMES]}
            dn = side([r for r in sel if r["dense"][rd]])
            nd = side([r for r in sel if not r["dense"][rd]])
            B = Boot(len(units))

            def plus(*ks):
                return [sum(v) for v in zip(*(g[k] for k in ks))]
            dprec = B.diff(g["drewritten"], plus("drewritten", "daccepted"),
                           g["nrewritten"], plus("nrewritten", "naccepted"))
            drem = B.diff(plus("drewritten", "ddeleted"),
                          plus("drewritten", "ddeleted", "daccepted"),
                          plus("nrewritten", "ndeleted"),
                          plus("nrewritten", "ndeleted", "naccepted"))
            if dn["rewritten"] < 10 or nd["rewritten"] < 10:
                verdict = "too few"
            elif dprec["lo"] is not None and dprec["lo"] > 0:
                verdict = "holds"
            else:
                verdict = "fails"
            out.append({"table": "H1: prec* by density",
                        "key": f"{key}|{rd}", "construction": key,
                        "reading": rd, "paragraphs": len(units),
                        "dense": dn, "not_dense": nd,
                        "diff_prec": dprec, "diff_removed": drem,
                        "verdict": verdict})
    return out


def load_blog(v):
    p = BLOG_TABLE[v]
    if not p.exists():
        return None, None
    lines = p.read_text(encoding="utf-8").splitlines()
    docs = defaultdict(list)
    for x in lines[1:]:
        r = json.loads(x)
        docs[r["doc"]].append(r)
    for d in docs.values():
        d.sort(key=lambda r: r["para"])
    return json.loads(lines[0])["meta"], docs


def h3_rows(rates):
    (md, dd), (mf, df) = load_blog("draft"), load_blog("final")
    if md is None:
        return []
    out = []
    for rd in READINGS:
        tot = {"draft": [0, 0], "final": [0, 0]}
        for doc in sorted(md["docs"]):
            cell = {}
            for v, docs in (("draft", dd), ("final", df)):
                paras = docs.get(doc, [])
                n = sum(1 for f in dense_flags(paras, rates, rd) if f)
                tot[v][0] += n
                tot[v][1] += len(paras)
                cell[v] = {"paragraphs": len(paras), "dense": n,
                           "share": jnum(100 * n / len(paras))
                           if paras else None}
            out.append({"table": "H3: dense paragraphs, draft and final",
                        "key": f"{doc}|{rd}", "blog": doc, "reading": rd,
                        **cell, "lower": cell["final"]["share"]
                        < cell["draft"]["share"]})
        cell = {v: {"paragraphs": t[1], "dense": t[0],
                    "share": jnum(100 * t[0] / t[1])} for v, t in tot.items()}
        out.append({"table": "H3: dense paragraphs, draft and final",
                    "key": f"total|{rd}", "blog": "total", "reading": rd,
                    **cell,
                    "lower": cell["final"]["share"] < cell["draft"]["share"]})
    return out


def register_rows(rates):
    (md, dd), (mf, df) = load_blog("draft"), load_blog("final")
    if md is None:
        return []
    out = []
    agg = {}
    for v, docs in (("draft", dd), ("final", df)):
        n, w = Counter(), 0
        for paras in docs.values():
            for p in paras:
                n.update(p["counts"])
                w += p["words"]
        agg[v] = (n, w)
    cs = sorted(set(agg["draft"][0]) | set(agg["final"][0]) | set(rates),
                key=lambda c: (c not in rates, -rates.get(c, 0), c))
    for c in cs:
        row = {"table": "Register: blog and pool rates", "key": c,
               "construction": c, "pool_rate": rates.get(c)}
        for v, (n, w) in agg.items():
            row[v] = {"n": n[c], "words": w,
                      "rate": jnum(1000 * n[c] / w, 4) if w else None}
        row["draft_over_pool"] = jnum(row["draft"]["rate"] / rates[c]) \
            if c in rates and rates[c] else None
        out.append(row)
    return out


# Rendering. eval/jsoncheck.py renders the same rows independently.

def fmt(x, nd=2):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) \
        else f"{x:.{nd}f}"


def ci(d):
    return f"{fmt(d['value'])} ({fmt(d['lo'])} to {fmt(d['hi'])})"


def counts3(s):
    return f"{s['rewritten']} / {s['deleted']} / {s['accepted']}"


def render(r):
    t = r["table"]
    if t == "H2: any construction":
        return (f"| {r['label']} | {r['documents']} | {r['paragraphs']} | "
                + " | ".join(ci(r["share"][rd]) for rd in READINGS) + " |")
    if t == "H2: per construction":
        return (f"| {r['group']} / `{r['construction']}` | {r['findings']} "
                f"| {fmt(r['rate'], 3)} | {ci(r['primary'])} | "
                f"{ci(r['p05'])} | {ci(r['window3'])} | "
                f"{ci(r['primary_findings'])} | "
                f"{ci(r['window3_findings'])} |")
    if t == "H1: prec* by density":
        return (f"| `{r['construction']}` | {r['reading']} | "
                f"{counts3(r['dense'])} | {fmt(r['dense']['prec'])} | "
                f"{counts3(r['not_dense'])} | {fmt(r['not_dense']['prec'])} "
                f"| {ci(r['diff_prec'])} | {r['verdict']} | "
                f"{fmt(r['dense']['removed'])} | "
                f"{fmt(r['not_dense']['removed'])} | "
                f"{ci(r['diff_removed'])} |")
    if t == "H3: dense paragraphs, draft and final":
        a, b = r["draft"], r["final"]
        return (f"| {r['blog']} | {r['reading']} | {a['paragraphs']} | "
                f"{a['dense']} | {fmt(a['share'])} | {b['paragraphs']} | "
                f"{b['dense']} | {fmt(b['share'])} | "
                f"{'yes' if r['lower'] else 'no'} |")
    if t == "Register: blog and pool rates":
        a, b = r["draft"], r["final"]
        return (f"| `{r['construction']}` | {fmt(r['pool_rate'], 3)} | "
                f"{a['n']} | {fmt(a['rate'], 3)} | {b['n']} | "
                f"{fmt(b['rate'], 3)} | {fmt(r['draft_over_pool'])} |")
    raise ValueError(t)


def h2_verdict(rows):
    get = {r["key"]: r["share"]["primary"]["value"]
           for r in rows if r["table"] == "H2: any construction"}
    pool, auth, llm = (get.get(g) for g in ("pool", "author", "llm"))
    lim = 2 * ALPHA * 100
    parts, ok = [], True
    for name, v in (("spec pool", pool), ("author's specs", auth)):
        if v is None:
            parts.append(f"{name}: no table")
            ok = False
            continue
        parts.append(f"{name} {v:.2f}% {'<=' if v <= lim else '>'} "
                     f"{lim:.0f}%")
        ok &= v <= lim
    if pool is not None and llm is not None:
        parts.append(f"LLM corpus {llm:.2f}% "
                     f"{'>=' if llm >= 2 * pool else '<'} 2 x pool "
                     f"({2 * pool:.2f}%)")
        ok &= llm >= 2 * pool
    else:
        ok = False
    return ok, parts


def section(L, title, head, rows, table):
    L += ["", title, ""] if title else [""]
    L += head
    L += [render(r) for r in rows if r["table"] == table]


def report_lines(rates, src, ver, rows, metas, unrated, lmeta, bmeta):
    today = time.strftime("%Y-%m-%d")
    L = [f"# Construction density against a Poisson null (TF-019)", "",
         f"Generated {today} by `eval/density.py` at ticfinder "
         f"{ver['commit']} (sha256 {ver['sha256']}). Null rates: "
         f"`{src['file']}` ({src['generated']}, sha256 {src['sha256']}), "
         f"table \"{src['table']}\", field `{src['field']}`, "
         f"{src['constructions']} constructions, written at ticfinder "
         f"{src['tf_commit']} (sha256 {src['tf_sha256']}). Every table "
         "below uses these rates.", "",
         "Dense: k >= 2 findings of a construction in a paragraph of w "
         "words, with P(X >= k) <= 0.01 for X ~ Poisson(rate * w / 1000). "
         "Readings: `primary` (per construction, per paragraph, 0.01), "
         "`p05` (0.05), `window3` (3 consecutive paragraphs sliding by "
         "one), `all` (every rated construction together, rates summed). "
         "Only `primary` decides H1 to H3.", "",
         "## Setup", "",
         "| table | ticfinder sha256 | documents | paragraphs | words | "
         "findings outside a paragraph | load at start | seconds |",
         "|---|---|---|---|---|---|---|---|"]
    for c, m in metas.items():
        L.append(f"| {c} | {m['tf_sha256']} | {m['documents']} | "
                 f"{m['paragraphs']} | {m['words']} | "
                 f"{m['orphan_findings']} | {m['load_average_start'][0]} | "
                 f"{m['seconds']:.0f} |")
    for v, m in (bmeta or {}).items():
        out = (lmeta or {}).get("excluded", {}).get(
            f"{v} findings outside a paragraph", 0)
        L.append(f"| blogs, {v} | {m['tf_sha256']} | {m['documents']} | "
                 f"{m['paragraphs']} | {m['words']} | {out} | "
                 f"{m['load_average_start'][0]} | {m['seconds']:.0f} (both) |")
    L += ["", "Constructions without a pool rate (left out), findings:", ""]
    for c, d in unrated.items():
        L.append(f"- {c}: " + (", ".join(f"`{k}` {n}" for k, n in d.items())
                              or "none"))
    if lmeta:
        L += ["", f"Blog labels: `{bmeta['draft']['labels']}` (sha256 "
              f"{bmeta['draft']['labels_sha256']}), harvest on a migrated "
              "copy of `$PACINO/waivers`. Left out of H1:", ""]
        for k, n in sorted(lmeta["excluded"].items()):
            if "outside a paragraph" not in k:
                L.append(f"- {k}: {n}")
    # H2
    section(L, "## H2: paragraphs with a dense construction (%)",
            [f"Bootstrap over documents, seed {BOOT_SEED}, {DRAWS} draws.",
             "", "| corpus | documents | paragraphs | primary | p05 | "
             "window3 | all |", "|---|---|---|---|---|---|---|"],
            rows, "H2: any construction")
    ok, parts = h2_verdict(rows)
    L += ["", f"H2 {'holds' if ok else 'fails'}: " + "; ".join(parts) + "."]
    section(L, "### H2 per construction",
            [f"Constructions with {MIN_FINDINGS} or more findings in the "
             "group. Paragraphs dense for the construction (%), then the "
             "share of its findings in such a paragraph (%).", "",
             "| group / construction | findings | rate | primary | p05 | "
             "window3 | findings dense, primary | findings dense, window3 |",
             "|---|---|---|---|---|---|---|---|"],
            rows, "H2: per construction")
    if any(r["table"].startswith("H1") for r in rows):
        section(L, "## H1: prec* by density, measured in the draft",
                ["Counts are rewritten / deleted / accepted. prec* = "
                 "rewritten / (rewritten + accepted); removed = (rewritten "
                 "+ deleted) / all three. Differences are dense minus not "
                 f"dense, bootstrap over draft paragraphs, seed {BOOT_SEED},"
                 f" {DRAWS} draws. Too few: under 10 rewritten on a side.",
                 "", "| construction | reading | dense | prec* | not dense "
                 "| prec* | difference | H1 | removed, dense | removed, not "
                 "dense | difference |",
                 "|---|---|---|---|---|---|---|---|---|---|---|"],
                rows, "H1: prec* by density")
        h1 = {r["key"]: r for r in rows if r["table"].startswith("H1")}
        v = h1.get(f"{ALL_KEY}|primary")
        if v:
            L += ["", f"H1 (all constructions, primary): {v['verdict']}."]
    if any(r["table"].startswith("H3") for r in rows):
        section(L, "## H3: dense paragraphs, draft and final",
                ["| blog | reading | draft paragraphs | dense | % | final "
                 "paragraphs | dense | % | lower in final |",
                 "|---|---|---|---|---|---|---|---|---|"],
                rows, "H3: dense paragraphs, draft and final")
        t = {r["key"]: r for r in rows if r["table"].startswith("H3")}
        v = t["total|primary"]
        nl = sum(1 for k, r in t.items() if k.endswith("|primary")
                 and r["blog"] != "total" and r["lower"])
        L += ["", f"H3 {'holds' if v['lower'] else 'fails'}: "
              f"{fmt(v['draft']['share'])}% of draft paragraphs and "
              f"{fmt(v['final']['share'])}% of final paragraphs have a "
              f"dense construction (primary); lower in {nl} of "
              f"{len(t) // len(READINGS) - 1} blogs."]
    if PLACED.exists() and lmeta:
        pl = [json.loads(x) for x in PLACED.read_text(
            encoding="utf-8").splitlines()]
        ok = [p for p in pl if p["rated"] and p["similarity"] >= PLACE_MIN]
        h1 = {r["key"]: r for r in rows if r["table"].startswith("H1")}
        v = h1[f"{ALL_KEY}|primary"]
        nd = sum(p["dense"]["primary"] for p in ok)
        d, n = v["dense"], v["not_dense"]
        p1 = d["rewritten"] / (d["rewritten"] + d["accepted"] + nd)
        p0 = n["rewritten"] / (n["rewritten"] + n["accepted"] + len(ok)
                               - nd)
        be = d["rewritten"] / n["prec"] - d["rewritten"] - d["accepted"] \
            if n["prec"] else None
        L += ["", "### H1 sensitivity: accepted findings not in the draft",
              "", "Not part of the cut and not used to decide H1. Each "
              "accepted finding whose fingerprint is not in the draft is "
              "placed at the draft finding of the same construction with "
              f"the most similar sentence, when the similarity is "
              f"{PLACE_MIN} or more (harvest.py's rewrite threshold).", "",
              f"- Left out: {len(pl)}; placed: {len(ok)}; no similar draft "
              f"finding of the same construction: {len(pl) - len(ok)}.",
              "- Placed in a dense paragraph: " + ", ".join(
                  f"{rd} {sum(p['dense'][rd] for p in ok)}"
                  for rd in READINGS) + ".",
              f"- With the placed findings added (primary): prec* "
              f"{p1:.2f} dense, {p0:.2f} not dense.",
              f"- Accepted findings the dense side would need for its "
              f"prec* to fall to the not-dense {fmt(n['prec'])}: "
              f"{fmt(be, 1)}."]
    if any(r["table"].startswith("Register") for r in rows):
        section(L, "## Register mismatch: blog and pool rates",
                ["Findings per 1,000 words over the harvested blogs, against "
                 "the pool rate the null uses.", "",
                 "| construction | pool rate | draft findings | draft rate | "
                 "final findings | final rate | draft / pool |",
                 "|---|---|---|---|---|---|---|"],
                rows, "Register: blog and pool rates")
    return L


def cmd_report(args):
    import arxiv_rates as AR
    rates, src = load_rates()
    ver = AR.tf_version()
    rows, metas, unrated = h2_rows(rates)
    lmeta, lrows = load_label_rows()
    bmeta = None
    if lmeta:
        rows += h1_rows(lrows)
        rows += h3_rows(rates)
        rows += register_rows(rates)
        bmeta = {v: load_blog(v)[0] for v in BLOG_TABLE}
    L = report_lines(rates, src, ver, rows, metas, unrated, lmeta, bmeta)
    text = "\n".join(L) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"schema": 1, "kind": "density", "tf_commit": ver["commit"],
             "tf_sha256": ver["sha256"], "generated": time.strftime(
                 "%Y-%m-%d"), "rates": src, "tables": metas,
             "blog_tables": bmeta,
             "excluded": (lmeta or {}).get("excluded"),
             "unrated": unrated, "rows": rows}, indent=1) + "\n",
            encoding="utf-8")
        print(f"wrote {args.json}", file=sys.stderr)
    return 0


# --------------------------------------------------------------- rates

RATES_OUT = ROOT / "tools" / "ticfinder-density-rates.json"


def cmd_rates(args):
    rates, src = load_rates()
    out = {"schema": 1, "kind": "ticfinder-density-rates",
           "written_by": "eval/density.py rates (TF-019)",
           "source": f"eval/{src['file']}", "source_sha256": src["sha256"],
           "table": src["table"], "field": src["field"],
           "unit": "findings per 1,000 words",
           "source_tf_sha256": src["tf_sha256"], "alpha": ALPHA,
           "rates": {c: {"rate": r, "source": src["file"],
                         "date": src["generated"]}
                     for c, r in sorted(rates.items(),
                                        key=lambda kv: (-kv[1], kv[0]))}}
    RATES_OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {RATES_OUT.relative_to(ROOT)} ({len(rates)} "
          "constructions)", file=sys.stderr)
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
    h = sub.add_parser("harvest", help="the harvested blogs, draft and "
                       "final, and the labelled findings")
    h.add_argument("--labels", default=str(LABELS),
                   help=f"harvest.py --out file (default {LABELS})")
    h.add_argument("--any-version", action="store_true")
    r = sub.add_parser("report", help="the report from the stored tables")
    r.add_argument("--out", metavar="PATH", help="also write the text")
    r.add_argument("--json", metavar="PATH", help="also write the rows")
    sub.add_parser("rates", help="write the rates file ticfinder "
                   "--density reads")
    args = ap.parse_args()
    if args.cmd != "selftest" and \
            "private/" not in (ROOT / ".gitignore").read_text():
        sys.exit("private/ is not in .gitignore; refusing to write there")
    rc = {"selftest": cmd_selftest, "analyse": cmd_analyse,
          "harvest": cmd_harvest, "report": cmd_report,
          "rates": cmd_rates}[args.cmd](args)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
