#!/usr/bin/env python3
"""External editor labels: LAMP and Beemo (roadmap step 25, TF-026).

Each dataset item is an LLM draft and a human-edited version of it. This
script runs ticfinder on both and labels every draft finding the way
eval/harvest.py labels blog findings:

  kept       the finding's fingerprint is in the edited version
  rewritten  it is gone, and some edited sentence has a difflib ratio of
             0.6 or more with the finding's sentence
  deleted    it is gone, and no edited sentence is that similar

Every draft sentence with no finding gets the same three labels, by the
same cut, as the base. "kept" is not "accepted": these datasets have no
waivers, so the editor may have kept a finding on purpose or never looked
at it.

Subcommands:
  fetch     download both datasets at pinned revisions to
            private/external/, repair LAMP.json, write manifest.json
  label     DATASET: run ticfinder and write
            private/external/DATASET-labels.jsonl (holds dataset text;
            it stays under private/)
  draw      DATASET: print N random findings with draft and edited text
            to the console, for the H1 reading. Writes nothing.
  analyse   rewrite ratios with bootstrap intervals, H2 to H4; writes
            eval/external-DATE.md and .json (aggregates only)
  selftest  constructed pairs, no dataset text and no spaCy model

Measures (fixed in prompts/TF-026.md before any label was counted):
  rewrite rate   rewritten / (rewritten + kept); deleted left out
  base rate      the same for draft sentences with no finding
  rewrite ratio  row rate / base rate
  interval       95% bootstrap over items, 2,000 resamples, SEED
  secondary      the same with deleted counted as rewritten
  rows           constructions and patterns with at least MIN_ROW
                 findings, counted as rewritten + kept
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import random
import statistics
import subprocess
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = ROOT / "private" / "external"

SIM_CUT = 0.6          # harvest.py's cut, unchanged
SEED = 20026
RESAMPLES = 2000
MIN_ROW = 20
H4_MIN = 10
MODEL = "en_core_web_md"

LAMP_REPO = "salesforce/creativity_eval"
LAMP_REV = "3d029879df6878f611363db88cc02d465699bc51"
LAMP_PATH = "Writing_Alignment/LAMP/LAMP.json"
BEEMO_REPO = "toloka/beemo"
BEEMO_REV = "9c014107fe9b85c4c784c1ce3a43b0b7b0a6d162"
BEEMO_PARQUET = "data/train-00000-of-00001.parquet"
BEEMO_FIELDS = ("id", "category", "model", "prompt_id", "model_output",
                "human_edits")

# H1 reading (TF-026 phase 1, console only): agreements out of 20
H1 = {"lamp": {"seed": 2602601, "harvest": 12, "fixed": 16},
      "beemo": {"seed": 2602602, "harvest": 13, "fixed": 14}}

H2_ROWS = [("CORRECTIVE_CONTRAST", "*"), ("OBJECT_RELATIVE", "*"),
           ("CORRECTIVE_CONTRAST", "cc_negated_apposition"),
           ("OBJECT_RELATIVE", "zero_object_relative")]
H3_ROWS = [("SEMICOLON_JOIN", "*"), ("ABSOLUTE_QUANTIFIER", "*"),
           ("PRONOUN_REFERENCE", "*")]

hv = None   # harvest.py, imported on demand


def load_harvest():
    global hv
    spec = importlib.util.spec_from_file_location("harvest",
                                                  HERE / "harvest.py")
    hv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hv)
    return hv


def norm(s):
    """Whitespace and case, as harvest.py normalises sentences."""
    return " ".join(s.split()).lower()


def sha256(path, n=None):
    h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return h[:n] if n else h


# ---------------------------------------------------------------- fetch

def get(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "ticfinder-eval"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    Path(dest).write_bytes(data)
    return len(data)


def repair_lamp(text):
    """Insert the missing commas between array members, nothing else.

    Returns (repaired text, list of character offsets where a comma was
    inserted). Only the JSON error "Expecting ',' delimiter" between a
    closing '}' or ']' and an opening '{' is repaired; anything else
    raises.
    """
    fixes = []
    while True:
        try:
            json.loads(text)
            return text, fixes
        except json.JSONDecodeError as e:
            before = text[:e.pos].rstrip()
            if e.msg != "Expecting ',' delimiter" or not before or \
                    before[-1] not in "}]" or text[e.pos] != "{":
                raise
            at = len(before)
            text = text[:at] + "," + text[at:]
            fixes.append(at)
            if len(fixes) > 100:
                raise RuntimeError("more than 100 repairs; not narrow")


def cmd_fetch(args):
    out = Path(args.out)
    (out / "lamp").mkdir(parents=True, exist_ok=True)
    (out / "beemo").mkdir(parents=True, exist_ok=True)
    man = {"fetched": datetime.date.today().isoformat(), "files": {}}

    def rec(key, url, path, n):
        man["files"][key] = {"url": url, "bytes": n,
                             "sha256": sha256(path)}
        print(f"{key}: {n} bytes", file=sys.stderr)

    raw = f"https://raw.githubusercontent.com/{LAMP_REPO}/{LAMP_REV}"
    for key, rel, dest in [("lamp_json", LAMP_PATH, "lamp/LAMP.json"),
                           ("lamp_license", "LICENSE", "lamp/LICENSE"),
                           ("lamp_readme", "Writing_Alignment/README.md",
                            "lamp/README.md")]:
        url = f"{raw}/{rel}"
        rec(key, url, out / dest, get(url, out / dest))
    man["lamp"] = {"repo": LAMP_REPO, "commit": LAMP_REV,
                   "license": "BSD-3-Clause (repo LICENSE); no separate "
                              "data license"}

    text = (out / "lamp/LAMP.json").read_text(encoding="utf-8")
    try:
        before = len(json.loads(text))
    except json.JSONDecodeError as e:
        before = 0
        man["lamp"]["load_error"] = f"{e.msg} at line {e.lineno} col {e.colno}"
    fixed, fixes = repair_lamp(text)
    (out / "lamp/LAMP.repaired.json").write_text(fixed, encoding="utf-8")
    man["lamp"].update({"items_before": before,
                        "items_after": len(json.loads(fixed)),
                        "repair": f"inserted {len(fixes)} comma(s) between "
                                  "array members at offsets "
                                  f"{fixes} of the original",
                        "repaired_sha256": sha256(
                            out / "lamp/LAMP.repaired.json")})

    hf = f"https://huggingface.co/datasets/{BEEMO_REPO}/resolve/{BEEMO_REV}"
    for key, rel, dest in [("beemo_parquet", BEEMO_PARQUET,
                            "beemo/train.parquet"),
                           ("beemo_readme", "README.md", "beemo/README.md")]:
        url = f"{hf}/{rel}"
        rec(key, url, out / dest, get(url, out / dest))
    # No parquet reader is installed; the datasets-server serves the same
    # parquet file (checked by size) as JSON rows.
    api = ("https://datasets-server.huggingface.co/rows?dataset="
           f"{BEEMO_REPO}&config=default&split=train")
    rows, off = [], 0
    while True:
        req = urllib.request.Request(f"{api}&offset={off}&length=100",
                                     headers={"User-Agent": "ticfinder-eval"})
        with urllib.request.urlopen(req, timeout=120) as r:
            page = json.load(r)
        rows += [{k: x["row"][k] for k in BEEMO_FIELDS} for x in page["rows"]]
        off += 100
        if off >= page["num_rows_total"]:
            break
    dest = out / "beemo/beemo.jsonl"
    dest.write_text("".join(json.dumps(r) + "\n" for r in rows),
                    encoding="utf-8")
    man["files"]["beemo_rows"] = {"url": api, "rows": len(rows),
                                  "fields": list(BEEMO_FIELDS),
                                  "sha256": sha256(dest)}
    man["beemo"] = {"repo": BEEMO_REPO, "revision": BEEMO_REV,
                    "license": "MIT for human_edits; model_output under "
                               "each model's license; prompts CC-BY-NC-4.0 "
                               "(prompts not kept)"}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps({k: man[k] for k in ("lamp", "beemo")}, indent=1))


# ---------------------------------------------------------------- items

def locate_edits(draft, edits):
    """Character spans of LAMP span edits in the draft.

    Edits are listed in reading order; each originalText is found from
    the end of the previous one, falling back to the first occurrence.
    Returns [(start, end, category)], skipping any not found.
    """
    out, pos = [], 0
    for e in edits:
        orig = e["originalText"]
        j = draft.find(orig, pos)
        if j < 0:
            j = draft.find(orig)
        if j < 0 or not orig:
            continue
        out.append((j, j + len(orig), e["categorization"]))
        pos = j + len(orig)
    return out


def load_items(dataset):
    if dataset == "lamp":
        data = json.loads((CACHE / "lamp/LAMP.repaired.json")
                          .read_text(encoding="utf-8"))
        for i, x in enumerate(data):
            yield {"item": str(i), "group": x["id"].split("_")[0],
                   "draft": x["preedit"], "final": x["postedit"],
                   "edits": locate_edits(x["preedit"],
                                         x["fine_grained_edits"])}
    elif dataset == "beemo":
        for line in (CACHE / "beemo/beemo.jsonl").read_text(
                encoding="utf-8").splitlines():
            x = json.loads(line)
            yield {"item": str(x["id"]), "group": x["model"],
                   "draft": x["model_output"], "final": x["human_edits"],
                   "edits": None}
    else:
        raise SystemExit(f"unknown dataset {dataset}")


# ---------------------------------------------------------------- labels

def best_match(ctx, sentences):
    """Highest difflib ratio of ctx against any sentence.

    harvest.py's best_match assigns the full ratio whenever the quick
    ratio beats the running best, even when the full ratio is lower, so a
    later sentence can overwrite a better earlier match (TF-026). This
    keeps the maximum. The quick-ratio pruning, the 0.5 floor and
    difflib's autojunk default are as in harvest.py.
    """
    import difflib
    best = 0.0
    for s in sentences:
        sm = difflib.SequenceMatcher(None, ctx, s)
        r = sm.quick_ratio()
        if r > best and r > 0.5:
            best = max(best, sm.ratio())
    return best


def label_one(ctx, final_set, final_sents, best_match):
    """(label, similarity) for a sentence absent from the edited text."""
    sim = best_match(norm(ctx), final_sents)
    return ("rewritten" if sim >= SIM_CUT else "deleted"), round(sim, 3)


def label_item(findings, sentences, final_fps, final_sents, edits,
               best_match):
    """Label one item. Pure: no spaCy, no ticfinder.

    findings     draft findings: dicts with construction, pattern, fp,
                 start, end, text, context
    sentences    draft sentences: (start, end, text)
    final_fps    fingerprints of the edited version's findings
    final_sents  edited sentences, normalised with norm()
    edits        LAMP span edits [(start, end, category)] or None
    Returns (finding rows, base rows).
    """
    fsents = set(final_sents)
    frows, brows = [], []
    for f in findings:
        if f["fp"] in final_fps:
            lab, sim = "kept", None
        else:
            lab, sim = label_one(f["context"], fsents, final_sents,
                                 best_match)
        r = {"kind": "finding", "construction": f["construction"],
             "pattern": f["pattern"] or "-", "label": lab,
             "similarity": sim, "text": f["text"], "context": f["context"],
             "chars": len(norm(f["context"]))}
        if edits is not None:
            r["categories"] = sorted({c for a, b, c in edits
                                      if a < f["end"] and f["start"] < b})
        frows.append(r)
    for a, b, text in sentences:
        if not any(ch.isalpha() for ch in text):
            continue
        if any(f["start"] < b and a < f["end"] for f in findings):
            continue
        if norm(text) in fsents:
            lab, sim = "kept", None
        else:
            lab, sim = label_one(text, fsents, final_sents, best_match)
        r = {"kind": "base", "construction": None, "pattern": None,
             "label": lab, "similarity": sim, "context": text.strip(),
             "chars": len(norm(text))}
        if edits is not None:
            r["categories"] = sorted({c for s, e, c in edits
                                      if s < b and a < e})
        brows.append(r)
    return frows, brows


_W = {}


def _init_worker():
    load_harvest()
    hv.load_tf()
    nlp = hv.tf.load_model(MODEL)
    extra = []
    for f in hv.tf.discover_phrase_files(None):
        extra.extend(hv.tf.load_phrase_file(f))
    _W.update(nlp=nlp, extra=extra)


def _sents(text):
    tf, nlp = hv.tf, _W["nlp"]
    doc = nlp(tf.mask_markdown(text, None, tf.CODE_MASK))
    return [(s.start_char, s.end_char, s.text) for s in doc.sents]


def _label_worker(item):
    nlp, extra = _W["nlp"], _W["extra"]
    fd = hv.run(nlp, item["draft"], extra)
    ff = hv.run(nlp, item["final"], extra)
    finds = [{"construction": f.construction, "pattern": f.pattern,
              "fp": f.fp, "start": f.start, "end": f.end, "text": f.text,
              "context": f.context} for f in fd]
    final_sents = [norm(t) for _, _, t in _sents(item["final"])]
    frows, brows = label_item(finds, _sents(item["draft"]),
                              {f.fp for f in ff}, final_sents,
                              item["edits"], best_match)
    words = len(item["draft"].split())
    return item["item"], item["group"], words, frows, brows


def cmd_label(args):
    import multiprocessing as mp
    items = list(load_items(args.dataset))
    if args.limit:
        items = items[:args.limit]
    out = CACHE / f"{args.dataset}-labels.jsonl"
    n = 0
    with mp.get_context("fork").Pool(args.jobs, _init_worker) as pool, \
            out.open("w", encoding="utf-8") as fh:
        for item, group, words, frows, brows in pool.imap(
                _label_worker, items, chunksize=4):
            fh.write(json.dumps({"kind": "item", "dataset": args.dataset,
                                 "item": item, "group": group,
                                 "words": words}) + "\n")
            for r in frows + brows:
                r = {"dataset": args.dataset, "item": item, **r}
                fh.write(json.dumps(r) + "\n")
            n += 1
            if n % 100 == 0:
                print(f"{n}/{len(items)}", file=sys.stderr)
    meta = {"dataset": args.dataset, "items": n,
            "tf_sha256": sha256(ROOT / "tools/ticfinder.py", 12),
            "model": MODEL, "code_mask": True, "sim_cut": SIM_CUT,
            "labels_sha256": sha256(out, 12),
            "date": datetime.date.today().isoformat()}
    (CACHE / f"{args.dataset}-labels.meta.json").write_text(
        json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta), file=sys.stderr)


def read_labels(dataset):
    rows = [json.loads(x) for x in (CACHE / f"{dataset}-labels.jsonl")
            .read_text(encoding="utf-8").splitlines() if x.strip()]
    return rows


def cmd_draw(args):
    """Print a seeded random draw of findings for reading. Console only."""
    rows = read_labels(args.dataset)
    finds = [r for r in rows if r["kind"] == "finding"]
    items = {x["item"]: x for x in load_items(args.dataset)}
    import difflib
    import re
    rng = random.Random(args.seed)
    pick = rng.sample(range(len(finds)), args.n)
    print(f"draw: {args.dataset}, seed {args.seed}, {args.n} of "
          f"{len(finds)} findings")
    for k, i in enumerate(pick, 1):
        r = finds[i]
        it = items[r["item"]]
        print(f"=== {k}. item {r['item']} {r['construction']} / "
              f"{r['pattern']}  adapter: {r['label']} "
              f"(sim {r['similarity']})")
        print(f"finding: {r['text']}")
        print(f"draft sentence: {r['context']}")
        # rough split, for display only; labels use the spaCy split
        rough = [s for s in re.split(r"(?<=[.!?])\s+|\n+", it["final"])
                 if s.strip()]
        near = sorted(rough, key=lambda s: -difflib.SequenceMatcher(
            None, norm(r["context"]), norm(s)).ratio())[:2]
        for s in near:
            print(f"  near: {s}")
        if r["label"] == "deleted":
            print(f"--- edited text:\n{it['final']}")
        print()


# ---------------------------------------------------------------- analyse

def rate(rw, kept):
    return rw / (rw + kept) if rw + kept else None


def ratio(rw, kept, brw, bkept):
    r, b = rate(rw, kept), rate(brw, bkept)
    return r / b if r is not None and b else None


def tally(rows):
    """Per-item counts.

    Returns (items, counts) where counts[key][item] is a Counter of
    labels; key is (construction, '*'), (construction, pattern) or
    ('BASE', '*').
    """
    items, counts = [], defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        if r["kind"] == "item":
            items.append(r["item"])
        elif r["kind"] == "base":
            counts[("BASE", "*")][r["item"]][r["label"]] += 1
        else:
            for key in [(r["construction"], "*"),
                        (r["construction"], r["pattern"])]:
                counts[key][r["item"]][r["label"]] += 1
    return items, counts


def bootstrap(items, counts, keys, seed=SEED, n=RESAMPLES):
    """95% intervals of the rewrite ratio, primary and secondary.

    Resamples items with replacement; one draw of items serves every
    row, so rows share resamples. Returns {key: (lo, hi, lo2, hi2,
    dropped)}; a resample whose ratio is undefined is dropped.
    """
    import numpy as np
    idx = {it: i for i, it in enumerate(items)}
    m = len(items)

    def mat(key):
        a = np.zeros((3, m))
        for it, c in counts[key].items():
            a[:, idx[it]] = (c["rewritten"], c["kept"], c["deleted"])
        return a
    base = mat(("BASE", "*"))
    rng = np.random.default_rng(seed)
    W = np.stack([np.bincount(rng.integers(0, m, m), minlength=m)
                  for _ in range(n)]).astype(float)       # n x m
    b = W @ base.T                                      # n x 3
    out = {}
    for key in keys:
        a = W @ mat(key).T
        with np.errstate(divide="ignore", invalid="ignore"):
            r1 = (a[:, 0] / (a[:, 0] + a[:, 1])) / \
                (b[:, 0] / (b[:, 0] + b[:, 1]))
            r2 = ((a[:, 0] + a[:, 2]) / a.sum(1)) / \
                ((b[:, 0] + b[:, 2]) / b.sum(1))
        ok1, ok2 = np.isfinite(r1), np.isfinite(r2)
        q = (lambda r, ok: tuple(np.percentile(r[ok], [2.5, 97.5]))
             if ok.any() else (None, None))
        out[key] = (*q(r1, ok1), *q(r2, ok2), int(n - ok1.sum()))
    return out


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else None


def harvest_prec(path=HERE / "labels.jsonl"):
    """{construction: (rewritten, accepted)} from the TF-019 harvest."""
    agg = defaultdict(Counter)
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["label"] == "accepted":
            agg[r["construction"]]["accepted"] += 1
        elif r["label"] == "removed" and r.get("removal") == "rewritten":
            agg[r["construction"]]["rewritten"] += 1
    return {c: (n["rewritten"], n["accepted"]) for c, n in agg.items()}


CATS = ["Awkward Word Choice and Phrasing", "Poor Sentence Structure",
        "Unnecessary/Redundant Exposition", "Cliche",
        "Lack of Specificity and Detail",
        "Purple Prose (Unnecessary ornamental and overly verbose)",
        "Tense Inconsistency"]
CAT_SHORT = ["awkward", "structure", "redundant", "cliche", "specificity",
             "purple", "tense"]


def analyse_dataset(ds, rows, hprec):
    items, counts = tally(rows)
    words = sum(r["words"] for r in rows if r["kind"] == "item")
    tot = {k: Counter() for k in counts}
    for k, per in counts.items():
        for c in per.values():
            tot[k].update(c)
    keys = [k for k in tot if k != ("BASE", "*")]
    big = [k for k in keys if tot[k]["rewritten"] + tot[k]["kept"] >= MIN_ROW]
    ci = bootstrap(items, counts, big)
    bt = tot[("BASE", "*")]
    # descriptive, added after H1: median draft-sentence length
    lens = defaultdict(list)
    for r in rows:
        if r["kind"] == "base":
            lens[("BASE", "*")].append(r["chars"])
        elif r["kind"] == "finding":
            lens[(r["construction"], "*")].append(r["chars"])
            lens[(r["construction"], r["pattern"])].append(r["chars"])
    med = {k: statistics.median(v) for k, v in lens.items()}
    out = {"items": len(items), "draft_words": words,
           "findings": sum(1 for r in rows if r["kind"] == "finding"),
           "base": {"rewritten": bt["rewritten"], "kept": bt["kept"],
                    "deleted": bt["deleted"],
                    "rate": rate(bt["rewritten"], bt["kept"]),
                    "rate_secondary": rate(bt["rewritten"] + bt["deleted"],
                                           bt["kept"]),
                    "median_chars": med[("BASE", "*")]},
           "rows": [], "too_few": []}
    for k in sorted(keys, key=lambda k: (k[0], k[1] != "*", k[1])):
        t = tot[k]
        d = {"construction": k[0], "pattern": k[1],
             "rewritten": t["rewritten"], "kept": t["kept"],
             "deleted": t["deleted"], "median_chars": med[k]}
        if k not in big:
            out["too_few"].append(d)
            continue
        lo, hi, lo2, hi2, dropped = ci[k]
        d.update({"rate": rate(t["rewritten"], t["kept"]),
                  "ratio": ratio(t["rewritten"], t["kept"], bt["rewritten"],
                                 bt["kept"]),
                  "lo": lo, "hi": hi,
                  "ratio_secondary": ratio(t["rewritten"] + t["deleted"],
                                           t["kept"],
                                           bt["rewritten"] + bt["deleted"],
                                           bt["kept"]),
                  "lo_secondary": lo2, "hi_secondary": hi2,
                  "dropped_resamples": dropped})
        out["rows"].append(d)
    byk = {(d["construction"], d["pattern"]): d for d in out["rows"]}

    def hyp(keylist, threshold):
        res = []
        for k in keylist:
            d = byk.get(k)
            if d is None:
                t = tot.get(k, Counter())
                res.append({"row": "/".join(k), "status": "too few",
                            "n": t["rewritten"] + t["kept"]})
            else:
                res.append({"row": "/".join(k), "ratio": d["ratio"],
                            "lo": d["lo"], "hi": d["hi"],
                            "status": ("holds" if d["lo"] > 1 else "fails")
                            if threshold else "reported"})
        return res
    out["H2"] = hyp(H2_ROWS, True)
    out["H3"] = hyp(H3_ROWS, False)
    # H4: construction rows only
    q = []
    for k, t in tot.items():
        if k[1] != "*" or k[0] == "BASE":
            continue
        hr = hprec.get(k[0], (0, 0))
        if t["rewritten"] >= H4_MIN and t["kept"] >= H4_MIN and \
                sum(hr) >= H4_MIN:
            q.append({"construction": k[0],
                      "ratio": ratio(t["rewritten"], t["kept"],
                                     bt["rewritten"], bt["kept"]),
                      "harvest_rewritten": hr[0], "harvest_accepted": hr[1],
                      "prec": hr[0] / sum(hr)})
    q.sort(key=lambda d: -d["ratio"])
    h4 = {"qualifying": q}
    if len(q) >= 4:
        rho = spearman([d["ratio"] for d in q], [d["prec"] for d in q])
        h4.update({"spearman": rho,
                   "status": "holds" if rho is not None and rho > 0
                   else "fails"})
    else:
        h4["status"] = "no test (fewer than 4 constructions)"
    out["H4"] = h4
    if ds == "lamp":
        cats = {}
        for k in [("BASE", "*")] + [k for k in big if k[1] == "*"]:
            rw = [r for r in rows if r.get("label") == "rewritten" and (
                (k[0] == "BASE" and r["kind"] == "base") or
                (r["kind"] == "finding" and r["construction"] == k[0]))]
            if not rw:
                continue
            d = {"rewritten": len(rw),
                 "no_edit": sum(1 for r in rw if not r["categories"]) /
                 len(rw)}
            for full, short in zip(CATS, CAT_SHORT):
                d[short] = sum(1 for r in rw if full in r["categories"]) / \
                    len(rw)
            d["other"] = sum(1 for r in rw if any(
                c not in CATS for c in r["categories"])) / len(rw)
            cats[k[0]] = d
        out["lamp_categories"] = cats
    return out


def fmt(x, nd=2):
    return "-" if x is None else f"{x:.{nd}f}"


def write_md(path, res):
    L = []
    a = L.append
    m = res["meta"]
    a(f"# External editor labels ({m['date']})")
    a("")
    a("Roadmap step 25, TF-026. Generated by `eval/external.py analyse`. "
      "Aggregates only: no dataset text.")
    a("")
    a(f"- ticfinder sha256 {m['tf_sha256']}, `{m['model']}`, default "
      "phrase files, code-line masker on")
    a(f"- LAMP: `{LAMP_REPO}` commit {LAMP_REV[:12]}, `{LAMP_PATH}`, "
      "repaired (one comma)")
    a(f"- Beemo: `{BEEMO_REPO}` revision {BEEMO_REV[:12]}")
    a(f"- similarity cut {SIM_CUT}; bootstrap over items, {RESAMPLES} "
      f"resamples, seed {SEED}; rows need {MIN_ROW} findings counted as "
      "rewritten plus kept")
    a(f"- labels: " + ", ".join(f"{ds} {m['labels_sha256'][ds]}"
                                 for ds in m["labels_sha256"]))
    a("")
    a("Rewrite rate is rewritten / (rewritten + kept). The rewrite ratio is "
      "a row's rate over the base rate of draft sentences with no finding "
      "in the same dataset. The secondary ratio counts deleted findings "
      "with rewritten ones. Kept is not accepted: the editor may never "
      "have looked at a kept finding.")
    a("")
    a("The matching follows `harvest.py` with one fix. In `harvest.py`, "
      "`best_match` can replace a good match with a worse later one: a "
      "sentence whose quick ratio beats the running best sets the best to "
      "its full ratio, even when that is lower. This can only move a "
      "rewritten finding to deleted. `external.py` keeps the highest "
      "ratio. The 0.6 cut and difflib's autojunk default are unchanged.")
    a("")
    a("**H1 failed.** On 20 findings drawn per dataset (seeds "
      f"{H1['lamp']['seed']} and {H1['beemo']['seed']}), a reading of the "
      "draft and the edited text agreed with the adapter's label in "
      f"{H1['lamp']['harvest']} of 20 for LAMP and {H1['beemo']['harvest']} "
      "of 20 for Beemo with `harvest.py`'s function, under the bar of 18. "
      f"With the fix the same draws agree in {H1['lamp']['fixed']} and "
      f"{H1['beemo']['fixed']} of 20. In all 15 disagreements the reader "
      "saw a rewrite where the adapter labelled the finding deleted. The "
      "sample "
      "was not redrawn and the cut was not retuned.")
    a("")
    a("Limits:")
    a("")
    a("- A heavy rewrite whose best ratio is under 0.6 is labelled "
      "deleted. The primary rate leaves it out, and the secondary rate "
      "counts it with rewritten.")
    a("- For an edited sentence of 200 or more characters, difflib's "
      "autojunk treats common characters as junk. That lowers the ratio, "
      "so long sentences lean toward deleted.")
    a("")
    a("The rewrite ratio cancels these only if they affect every row "
      "equally. They depend on sentence length and on how heavily the "
      "sentence was edited, and rows differ in both. The median "
      "draft-sentence length column is descriptive and was added after "
      "H1, to show how far rows differ from the base.")
    a("")
    a("## Counts")
    a("")
    a("| dataset | items | draft words | findings | base sentences | "
      "base rewritten / kept / deleted | base rate | secondary | "
      "median chars |")
    a("|---|---|---|---|---|---|---|---|---|")
    for ds, d in res["datasets"].items():
        b = d["base"]
        a(f"| {ds} | {d['items']:,} | {d['draft_words']:,} | "
          f"{d['findings']:,} | "
          f"{b['rewritten'] + b['kept'] + b['deleted']:,} | "
          f"{b['rewritten']:,} / {b['kept']:,} / {b['deleted']:,} | "
          f"{fmt(b['rate'])} | {fmt(b['rate_secondary'])} | "
          f"{b['median_chars']:.0f} |")
    for ds, d in res["datasets"].items():
        a("")
        a(f"## {ds}: rewrite ratios")
        a("")
        a("Construction rows have pattern `*`.")
        a("")
        a("| construction | pattern | rewritten | kept | deleted | rate | "
          "ratio | 95% interval | secondary | 95% interval | "
          "median chars |")
        a("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in d["rows"]:
            a(f"| `{r['construction']}` | `{r['pattern']}` | {r['rewritten']} "
              f"| {r['kept']} | {r['deleted']} | {fmt(r['rate'])} | "
              f"{fmt(r['ratio'])} | {fmt(r['lo'])} to {fmt(r['hi'])} | "
              f"{fmt(r['ratio_secondary'])} | {fmt(r['lo_secondary'])} to "
              f"{fmt(r['hi_secondary'])} | {r['median_chars']:.0f} |")
        a("")
        a(f"Too few ({len(d['too_few'])} rows, rewritten / kept / "
          "deleted): " + "; ".join(
              f"`{r['construction']}`/`{r['pattern']}` {r['rewritten']} / "
              f"{r['kept']} / {r['deleted']}" for r in d["too_few"]) + ".")
    if "lamp" in res["datasets"]:
        a("")
        a("## LAMP edit categories")
        a("")
        a("Share of each row's rewritten findings that overlap a span edit "
          "of the category. A finding can overlap several edits, so a row "
          "can sum past 1. `BASE` is rewritten sentences with no finding. A "
          "finding row counts edits that overlap the flagged words. The "
          "`BASE` row counts edits that overlap the whole sentence, so "
          "the `none` share of `BASE` is not comparable with the finding "
          "rows'. A finding with `none` sat in a sentence changed by the "
          "editor outside the flagged words.")
        a("")
        a("| row | rewritten | none | " + " | ".join(CAT_SHORT) +
          " | other |")
        a("|---|---|---|" + "---|" * (len(CAT_SHORT) + 1))
        for k, d in res["datasets"]["lamp"]["lamp_categories"].items():
            a(f"| `{k}` | {d['rewritten']} | {fmt(d['no_edit'])} | " +
              " | ".join(fmt(d[s]) for s in CAT_SHORT) +
              f" | {fmt(d['other'])} |")
        a("")
        a("Columns:")
        a("")
        for sh, c in zip(CAT_SHORT, CATS):
            a(f"- `{sh}`: {c}")
        a("- `other`: the 4 categories outside these 7")
    a("")
    a("## Hypotheses")
    for ds, d in res["datasets"].items():
        a("")
        a(f"### {ds}")
        a("")
        for h in ("H2", "H3"):
            a(f"{h}: " + "; ".join(
                f"`{x['row']}` " + (f"too few ({x['n']})" if
                                    x["status"] == "too few" else
                                    f"{fmt(x['ratio'])} ({fmt(x['lo'])} to "
                                    f"{fmt(x['hi'])}), {x['status']}")
                for x in d[h]) + ".")
            a("")
        h4 = d["H4"]
        a("H4 compares with the committed blog prec* "
          "(`eval/labels.jsonl`). Those labels were made with the unfixed "
          "`best_match`, which undercounts rewritten blog findings, so the "
          "H4 result is provisional until the blogs are re-harvested.")
        a("")
        a(f"H4: {len(h4['qualifying'])} constructions qualify."
          + (f" Spearman {fmt(h4['spearman'])}, {h4['status']}."
             if "spearman" in h4 else f" Result: {h4['status']}."))
        if h4["qualifying"]:
            a("")
            a("| construction | ratio | harvest rewritten | harvest "
              "accepted | prec* |")
            a("|---|---|---|---|---|")
            for q in h4["qualifying"]:
                a(f"| `{q['construction']}` | {fmt(q['ratio'])} | "
                  f"{q['harvest_rewritten']} | {q['harvest_accepted']} | "
                  f"{fmt(q['prec'])} |")
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def cmd_analyse(args):
    hprec = harvest_prec()
    res = {"schema": 1, "kind": "external-labels",
           "meta": {"date": args.date, "seed": SEED, "resamples": RESAMPLES,
                    "min_row": MIN_ROW, "sim_cut": SIM_CUT, "model": MODEL,
                    "tf_sha256": sha256(ROOT / "tools/ticfinder.py", 12),
                    "lamp": {"repo": LAMP_REPO, "commit": LAMP_REV},
                    "beemo": {"repo": BEEMO_REPO, "revision": BEEMO_REV},
                    "harvest_labels_sha256": sha256(HERE / "labels.jsonl",
                                                    12),
                    "match": "highest difflib ratio (harvest.py best_match "
                             "fixed); autojunk default",
                    "H1": H1,
                    "harvest_note": "blog labels made with the unfixed "
                                    "best_match; H4 provisional",
                    "labels_sha256": {}},
           "datasets": {}}
    for ds in args.datasets:
        meta = json.loads((CACHE / f"{ds}-labels.meta.json").read_text())
        if meta["tf_sha256"] != res["meta"]["tf_sha256"]:
            raise SystemExit(f"{ds} labels made at {meta['tf_sha256']}")
        res["meta"]["labels_sha256"][ds] = sha256(
            CACHE / f"{ds}-labels.jsonl", 12)
        res["datasets"][ds] = analyse_dataset(ds, read_labels(ds), hprec)
    base = HERE / f"external-{args.date}"
    Path(f"{base}.json").write_text(json.dumps(res, indent=1) + "\n")
    write_md(f"{base}.md", res)
    print(f"wrote {base}.md and .json", file=sys.stderr)
    for ds, d in res["datasets"].items():
        print(f"\n{ds}: base rate {fmt(d['base']['rate'])}")
        for h in ("H2", "H3"):
            for x in d[h]:
                print(f"  {h} {x['row']:<45} " + (
                    f"too few ({x['n']})" if x["status"] == "too few" else
                    f"{fmt(x['ratio'])} ({fmt(x['lo'])} to {fmt(x['hi'])}) "
                    f"{x['status']}"))
        print(f"  H4 {d['H4'].get('spearman')} {d['H4']['status']}")


# ---------------------------------------------------------------- selftest

def _ratio_sim(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


def _best(ctx, sents):
    return max((_ratio_sim(ctx, s) for s in sents), default=0.0)


def _f(cid, pat, fp, start, end, ctx):
    return {"construction": cid, "pattern": pat, "fp": fp, "start": start,
            "end": end, "text": ctx[:5], "context": ctx}


def cmd_selftest(args):
    fails, rows = [], 0

    def check(name, got, want):
        nonlocal rows
        rows += 1
        if got != want:
            fails.append(name)
            print(f"FAIL {name}: got {got!r}, want {want!r}")

    s1 = "The cache is warm and the line is valid."
    s2 = "Every request goes through the arbiter before it reaches memory."
    s3 = "The decoder stalls when the queue fills."
    s3r = "The decoder stalls once the queue is full."
    s4 = "This sentence is removed entirely by the editor."
    s5 = ("The fetch unit reads two lines per cycle, and the predictor "
          "picks the next address from the table.")
    s5a = "The fetch unit reads two lines per cycle."
    s5b = "The predictor picks the next address from the table."
    draft = " ".join([s1, s2, s3, s4, s5])
    off, sents = 0, []
    for s in [s1, s2, s3, s4, s5]:
        sents.append((off, off + len(s), s))
        off += len(s) + 1
    (a1, b1, _), (a2, b2, _), (a3, b3, _), (a4, b4, _), (a5, b5, _) = sents
    finds = [_f("A", "a1", "fp_kept", a2, a2 + 5, s2),
             _f("B", "b1", "fp_rw", a3, a3 + 5, s3),
             _f("C", "c1", "fp_del", a4, a4 + 5, s4),
             _f("D", "d1", "fp_split", a5, a5 + 10, s5)]
    final = [s1, s2, s3r, s5a, s5b]
    fr, br = label_item(finds, sents, {"fp_kept"},
                        [norm(s) for s in final], None, _best)
    got = {r["construction"]: r["label"] for r in fr}
    check("finding kept", got.get("A"), "kept")
    check("finding rewritten", got.get("B"), "rewritten")
    check("finding deleted", got.get("C"), "deleted")
    check("finding in a sentence split in two", got.get("D"), "rewritten")
    check("base: only sentences with no finding", len(br), 1)
    check("base kept", br[0]["label"] if br else None, "kept")
    check("kept similarity is None", fr[0]["similarity"], None)
    check("rewritten similarity at or above the cut",
          fr[1]["similarity"] >= SIM_CUT, True)
    # base sentences in each state, no findings
    fr, br = label_item([], sents, set(), [norm(s) for s in final], None,
                        _best)
    check("no findings: no finding rows", fr, [])
    check("base states", [r["label"] for r in br],
          ["kept", "kept", "rewritten", "deleted", "rewritten"])
    # case and whitespace do not count as an edit
    fr, br = label_item([], [(0, len(s1), s1)], set(),
                        [norm("the  CACHE is warm and the line is valid.")],
                        None, _best)
    check("case and whitespace normalised", br[0]["label"], "kept")
    # an item with no edits: everything kept
    fr, br = label_item(finds, sents, {f["fp"] for f in finds},
                        [norm(s) for _, _, s in sents], [], _best)
    check("no edits: findings kept", {r["label"] for r in fr}, {"kept"})
    check("no edits: base kept", [r["label"] for r in br], ["kept"])
    check("no edits: no categories", [r["categories"] for r in fr],
          [[], [], [], []])
    # LAMP categories by overlap
    edits = locate_edits(draft, [
        {"originalText": "stalls when", "categorization": "Cliche"},
        {"originalText": "removed entirely", "categorization":
         "Poor Sentence Structure"}])
    check("edits located", [(a, c) for a, _, c in edits],
          [(a3 + len("The decoder "), "Cliche"),
           (a4 + len("This sentence is "), "Poor Sentence Structure")])
    fr, br = label_item(
        [_f("B", "b1", "x", a3 + 12, a3 + 22, s3)], sents, set(),
        [norm(s) for s in final], edits, _best)
    check("category on overlapping finding", fr[0]["categories"],
          ["Cliche"])
    check("category on base sentence", [r["categories"] for r in br],
          [[], [], ["Poor Sentence Structure"], []])   # s3 has the finding
    fr, _ = label_item([_f("B", "b1", "x", a3, a3 + 11, s3)], sents, set(),
                       [norm(s) for s in final], edits, _best)
    check("touching span is not overlap", fr[0]["categories"], [])
    check("punctuation-only sentence skipped",
          label_item([], [(0, 3, "...")], set(), [], None, _best)[1], [])
    # best_match: an early near-verbatim match, then a sentence with the
    # same characters reversed (quick ratio 1.0, low true ratio)
    import difflib
    ctx = norm(s3)
    near = norm(s3r)
    trap = ctx[::-1]
    early = difflib.SequenceMatcher(None, ctx, near).ratio()
    check("trap has high quick ratio and low ratio",
          (difflib.SequenceMatcher(None, ctx, trap).quick_ratio() > early,
           difflib.SequenceMatcher(None, ctx, trap).ratio() < SIM_CUT),
          (True, True))
    check("best_match keeps the early score",
          best_match(ctx, [near, trap]), early)
    check("best_match order does not matter",
          best_match(ctx, [trap, near]), early)
    check("best_match below the 0.5 quick floor is 0",
          best_match("abc", ["xyz"]), 0.0)
    load_harvest()
    check("harvest.py best_match has the bug this fixes",
          hv.best_match(ctx, [near, trap]) < early, True)
    # repair
    bad ='[{"a": [{"x": 1}\n {"x": 2}]}, {"a": []}]'
    fixed, fixes = repair_lamp(bad)
    check("repair inserts one comma", (len(fixes), len(json.loads(fixed)),
                                       len(json.loads(fixed)[0]["a"])),
          (1, 2, 2))
    check("repair leaves good json alone", repair_lamp('[1, 2]'),
          ('[1, 2]', []))
    try:
        repair_lamp('[{"a": 1,}]')
        got = "no error"
    except json.JSONDecodeError:
        got = "raises"
    check("repair refuses other errors", got, "raises")
    # measures
    check("rate", rate(3, 1), 0.75)
    check("rate empty", rate(0, 0), None)
    check("ratio", ratio(3, 1, 1, 1), 1.5)
    check("ratio zero base", ratio(3, 1, 0, 5), None)
    check("spearman perfect", round(spearman([1, 2, 3, 4], [10, 20, 30, 40]),
                                    9), 1.0)
    check("spearman reversed", round(spearman([1, 2, 3, 4], [4, 3, 2, 1]),
                                     9), -1.0)
    check("spearman ties", round(spearman([1, 1, 2, 3], [1, 2, 3, 4]), 4),
          0.9487)
    check("ranks ties", ranks([5, 1, 5, 3]), [3.5, 1.0, 3.5, 2.0])
    # tally and bootstrap
    lab = [{"kind": "item", "item": "1", "words": 10},
           {"kind": "item", "item": "2", "words": 10},
           {"kind": "finding", "item": "1", "construction": "X",
            "pattern": "x", "label": "rewritten"},
           {"kind": "finding", "item": "2", "construction": "X",
            "pattern": "x", "label": "kept"},
           {"kind": "base", "item": "1", "label": "kept"},
           {"kind": "base", "item": "2", "label": "rewritten"},
           {"kind": "base", "item": "2", "label": "deleted"}]
    items, counts = tally(lab)
    check("tally construction row", dict(sum(counts[("X", "*")].values(),
                                             Counter())),
          {"rewritten": 1, "kept": 1})
    check("tally pattern row", sorted(counts[("X", "x")]), ["1", "2"])
    check("tally base", dict(sum(counts[("BASE", "*")].values(), Counter())),
          {"kept": 1, "rewritten": 1, "deleted": 1})
    ci = bootstrap(items, counts, [("X", "*")], n=200)
    lo, hi = ci[("X", "*")][:2]
    check("bootstrap interval ordered", lo is not None and lo <= hi, True)
    same = {("X", "*"): counts[("BASE", "*")], ("BASE", "*"):
            counts[("BASE", "*")]}
    ci = bootstrap(items, same, [("X", "*")], n=200)
    check("bootstrap of base against itself is 1",
          (round(ci[("X", "*")][0], 9), round(ci[("X", "*")][1], 9)),
          (1.0, 1.0))
    print(f"selftest: {rows - len(fails)}/{rows} rows pass")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fetch")
    s.add_argument("--out", default=str(CACHE))
    s = sub.add_parser("label")
    s.add_argument("dataset", choices=["lamp", "beemo"])
    s.add_argument("--jobs", type=int, default=8)
    s.add_argument("--limit", type=int, default=0)
    s = sub.add_parser("draw")
    s.add_argument("dataset", choices=["lamp", "beemo"])
    s.add_argument("--seed", type=int, default=SEED)
    s.add_argument("-n", type=int, default=20)
    s = sub.add_parser("analyse")
    s.add_argument("--datasets", nargs="+", default=["lamp", "beemo"])
    s.add_argument("--date", default=datetime.date.today().isoformat())
    sub.add_parser("selftest")
    args = ap.parse_args()
    rc = {"fetch": cmd_fetch, "label": cmd_label, "draw": cmd_draw,
          "analyse": cmd_analyse, "selftest": cmd_selftest}[args.cmd](args)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
