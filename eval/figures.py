#!/usr/bin/env python3
"""Figures for the article (TF-023, labels TF-024 and TF-025).

  draw [FIGURE ...]
             draw the figures (all by default) to images/paper/ as .svg,
             .png (300 dpi) and .pdf (TrueType fonts embedded, pdf.fonttype
             42, no CreationDate, so a redraw is byte-identical), each with a small .json of the values it
             plots and the report row each value came from. Prints the
             figure width and the smallest text size (H2).
             --preview DIR also writes a grayscale copy of each .png there.
  check      re-read every plotted value from its source row and compare
             (H1). A value matches when it prints the same as the source
             at the report's precision (2 decimals; counts and yes/no
             exactly), and the source row, rendered as eval/jsoncheck.py
             renders it, is a row of the markdown report and holds that
             printed value. Prints MATCH or the differing rows per figure.
             Then compares each figure's recorded text (axis titles,
             legend entries, group names, row labels with their font,
             marker fills and marker shapes) with the labelling rule of
             images/paper/README.md (H3), and prints MATCH or the labels
             that differ.
  selftest   synthetic rows for the readers and for check, including
             mismatches that check must catch. Does not import matplotlib.

Sources. Every value comes from a committed report's JSON, except F5,
which reads the two ticfinder --density --json runs under private/tf023/
(one blog from $PACINO, as first committed and as published). No figure
holds a sentence of any corpus.

  F1  LRs of the draft's Table 1 rows        eval/llm-lr-2026-12-03
  F2  whole-corpus and held-out LRs           eval/llm-lr-2026-12-03
  F3  arXiv change, abstracts and bodies      eval/arxiv-bodies-full-2026-11-30
  F4  LR against arXiv change                 eval/llm-lr-2026-12-03
                                              (arXiv side also compared with
                                              eval/arxiv-bodies-full-2026-11-30)
  F5  density heat strip, one blog            private/tf023/{draft,final}.json,
                                              counts against eval/density-2026-11-29
  F6  the 13 mined subtrees of the four      eval/mine-2026-11-30
      chosen groups
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import jsoncheck as JC                                    # noqa: E402

OUT = ROOT / "images" / "paper"
PRIVATE = ROOT / "private" / "tf023"

REPORTS = {
    "llm": "eval/llm-lr-2026-12-03",
    "arxiv": "eval/arxiv-bodies-full-2026-11-30",
    "mine": "eval/mine-2026-11-30",
    "density": "eval/density-2026-11-29",
}

# Table 1 of the draft (section 5.1), in its order. Keys of the llm-lr
# report's "LRs: construction" and "LRs: pattern" tables.
TABLE1 = (
    "CORRECTIVE_CONTRAST|cc_negated_apposition",
    "OBJECT_RELATIVE|zero_object_relative",
    "CORRECTIVE_CONTRAST|cc_parallel_sibling",
    "OBJECT_RELATIVE",
    "CORRECTIVE_CONTRAST",
    "BORROWED_RIGOUR",
    "ALTERNATIVE_FRAMING|af_rather_than",
    "TRICOLON",
    "ALTERNATIVE_FRAMING",
    "EMPHATIC_REFLEXIVE",
    "PARTICIPIAL_TAIL",
    "ABSTRACT_ADVERB",
    "LLM_DICTION",
)

# F2: (group, whole-corpus table and key, held-out key). SEMICOLON_JOIN
# has one pattern, so the report leaves the pattern out of "LRs: pattern"
# (rows rule) and its whole-corpus LR is the construction row.
F2_ROWS = (
    ("hand-written", "LRs: pattern", "CORRECTIVE_CONTRAST|cc_negated_apposition"),
    ("hand-written", "LRs: pattern", "OBJECT_RELATIVE|zero_object_relative"),
    ("hand-written", "LRs: pattern", "CORRECTIVE_CONTRAST|cc_parallel_sibling"),
    ("mined", "LRs: pattern", "ABSOLUTE_QUANTIFIER|every_subject"),
    ("mined", "LRs: construction", "SEMICOLON_JOIN"),
    ("mined", "LRs: pattern", "ABSOLUTE_QUANTIFIER|no_subject"),
    ("mined", "LRs: pattern", "PRONOUN_REFERENCE|its_subject"),
    ("mined", "LRs: pattern", "ABSOLUTE_QUANTIFIER|no_object"),
    ("mined", "LRs: pattern", "ABSOLUTE_QUANTIFIER|every_object"),
)
F2_HELDOUT = {"SEMICOLON_JOIN": "SEMICOLON_JOIN|semicolon_join"}

# F5: the harvested blog whose dense paragraph count fell most (primary
# reading, density-2026-11-29 "H3: dense paragraphs, draft and final").
F5_BLOG = "BLOG_bpu_14_directed_validation.md"
F5_READING = "primary"
F5_CAP = 6.0            # shading saturates at this load

# F6: the four groups the user chose from the replicated top 50 (roadmap
# section 27, "Review and the user's choice"), by primary rank, with the
# plain names of the article (section 8.2). F6 draws these 13 rows only.
F6_GROUPS = (
    ("S", "semicolon clause join", (2, 23)),
    ("Q", "\"every\" and \"no\" quantifiers", (11, 26, 27, 28)),
    ("P", "pronoun at a clause edge", (25, 42)),
    ("C", "stacked clauses", (3, 32, 39, 41, 50)),
)
# A mined rank with no ticfinder pattern (group C, the stacked clauses) is
# labelled by its rank alone, under its group's header (labelling rule,
# TF-025).
# The ticfinder pattern each mined rank became (TF-021). Source: the
# docstrings of the detectors in tools/ticfinder.py, which cite the TF-020
# rank and subtree, and the article's section 8.3 table. The stacked
# clauses (group C) have no pattern.
F6_PATTERN = {
    2: "SEMICOLON_JOIN|semicolon_join",
    23: "SEMICOLON_JOIN|semicolon_join",
    11: "ABSOLUTE_QUANTIFIER|every_object",
    26: "ABSOLUTE_QUANTIFIER|no_object",
    27: "ABSOLUTE_QUANTIFIER|every_subject",
    28: "ABSOLUTE_QUANTIFIER|no_subject",
    25: "PRONOUN_REFERENCE|closing_it",
    42: "PRONOUN_REFERENCE|its_subject",
}

FIGURES = ("F1", "F2", "F3", "F4", "F5", "F6")


# ------------------------------------------------------------- readers

class Report:
    """One report: its JSON and the rows of its markdown tables."""

    def __init__(self, name, j, md_rows):
        self.name, self.j, self.md = name, j, set(md_rows)

    @classmethod
    def load(cls, name, stem):
        p = ROOT / stem
        j = json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
        return cls(name, j, JC.report_rows(p.with_suffix(".md")))

    def row(self, table, match):
        """The one row of TABLE whose fields equal MATCH."""
        got = [r for r in self.j["rows"] if r["table"] == table
               and all(r.get(k) == v for k, v in match.items())]
        if len(got) != 1:
            raise KeyError(f"{self.name}: {len(got)} rows in {table!r} "
                           f"for {match}")
        return got[0]

    def line(self, row):
        """The row as the markdown report prints it, or None when the
        rendered row is not in the report."""
        s = JC.render(self.j["kind"], row, self.j)
        return s if s in self.md else None


class Plain:
    """A ticfinder --json output: no markdown, rows are its paragraphs."""

    def __init__(self, name, j):
        self.name = name
        (path, d), = j.items()
        self.path, self.d = path, d

    @classmethod
    def load(cls, name, path):
        return cls(name, json.loads(Path(path).read_text(encoding="utf-8")))

    def row(self, table, match):
        if table != "paragraphs":
            raise KeyError(table)
        got = [p for p in self.d["paragraphs"]
               if all(p.get(k) == v for k, v in match.items())]
        if len(got) != 1:
            raise KeyError(f"{self.name}: {len(got)} paragraphs for {match}")
        return got[0]

    def line(self, row):
        return None


def get(row, path):
    x = row
    for k in path.split("."):
        x = x[k]
    return x


def src(report, table, match, fields):
    return {"report": report, "table": table, "match": match,
            "fields": fields}


def item(label, plot, sources, **extra):
    """A plotted row: its label, the values drawn, and for each value the
    source row and field it came from."""
    return {"label": label, "plot": plot, "sources": sources, **extra}


def lr_fields(prefix=""):
    return {prefix + "lr": "lr", prefix + "lr_lo": "lr_lo",
            prefix + "lr_hi": "lr_hi"}


def from_sources(reports, sources):
    """The plot values read from their sources."""
    out = {}
    for s in sources:
        row = reports[s["report"]].row(s["table"], s["match"])
        for k, path in s["fields"].items():
            out[k] = get(row, path)
    return out


def short(key):
    """Table 1 names: the pattern for a pattern row, else the id."""
    return key.split("|")[-1]


def llm_table(r, key):
    t = "LRs: pattern" if "|" in key else "LRs: construction"
    r.row(t, {"key": key})                       # raises when absent
    return t


# A pattern whose LLM and pool counts are each within this fraction of its
# construction's holds all but a handful of its findings (labelling rule,
# TF-025). Only tricolon passes: 805 of 806 and 4,563 of 4,569.
NEAR_ONLY = 0.01


def pattern_shares(r):
    """Each pattern row of "LRs: pattern" in the llm-lr report R: its LLM
    and pool counts as shares of its construction's counts."""
    con = {x["key"]: x for x in r.j["rows"]
           if x["table"] == "LRs: construction"}
    out = {}
    for x in r.j["rows"]:
        if x["table"] != "LRs: pattern":
            continue
        c = con.get(x["key"].split("|")[0])
        if c is None:
            continue
        out[x["key"]] = tuple(x[k]["n"] / c[k]["n"] if c[k]["n"] else 0.0
                              for k in ("llm", "pool"))
    return out


def near_only(shares, key):
    """True when pattern KEY is its construction's only pattern (the report
    has no row for it) or holds all but a handful of its findings."""
    if "|" not in key:
        return False
    if key not in shares:
        return True
    return all(x >= 1 - NEAR_ONLY for x in shares[key])


def keep(shares, keys):
    """KEYS without the patterns left out beside their construction."""
    ks = set(keys)
    return [k for k in keys if not (k.split("|")[0] in ks and "|" in k
                                    and near_only(shares, k))]


def data_f1(reports):
    r, items = reports["llm"], []
    for key in keep(pattern_shares(r), TABLE1):
        t = llm_table(r, key)
        s = [src("llm", t, {"key": key}, lr_fields())]
        items.append(item(short(key), from_sources(reports, s), s, key=key))
    items.sort(key=lambda x: -x["plot"]["lr"])
    return {"figure": "F1", "items": items}


def data_f2(reports):
    items = []
    for group, table, key in F2_ROWS:
        hkey = F2_HELDOUT.get(key, key)
        s = [src("llm", table, {"key": key}, lr_fields("whole_")),
             src("llm", "Held-out LRs", {"key": hkey}, lr_fields("held_"))]
        items.append(item(short(hkey), from_sources(reports, s), s,
                          group=group, key=hkey))
    order = {"hand-written": 0, "mined": 1}
    items.sort(key=lambda x: (order[x["group"]], -x["plot"]["whole_lr"]))
    return {"figure": "F2", "items": items}


def data_f3(reports):
    items = []
    rows = [x for x in reports["arxiv"].j["rows"]
            if x["table"] == "Abstract against body"]
    kept = set(keep(pattern_shares(reports["llm"]), [x["key"] for x in rows]))
    for row in rows:
        if row["key"] not in kept:
            continue
        s = [src("arxiv", "Abstract against body", {"key": row["key"]}, {
            "abstract": "ratio_a.value", "abstract_lo": "ratio_a.lo",
            "abstract_hi": "ratio_a.hi", "body": "ratio_b.value",
            "body_lo": "ratio_b.lo", "body_hi": "ratio_b.hi",
            "inside": "inside", "n_abstract_pre": "n_a.pre",
            "n_abstract_post": "n_a.post"})]
        items.append(item(short(row["key"]), from_sources(reports, s), s,
                          key=row["key"]))
    items.sort(key=lambda x: -x["plot"]["body"])
    return {"figure": "F3", "items": items}


ARXIV_ALL = {"construction": "Rates per text type: all, construction",
             "pattern": "Rates per text type: all, pattern"}


def data_f4(reports):
    items = []
    for key in keep(pattern_shares(reports["llm"]), TABLE1):
        t = llm_table(reports["llm"], key)
        s = [src("llm", t, {"key": key},
                 {**lr_fields(), "arxiv": "arxiv.ratio",
                  "arxiv_lo": "arxiv.lo", "arxiv_hi": "arxiv.hi"}),
             src("arxiv", ARXIV_ALL["pattern" if "|" in key
                                    else "construction"], {"key": key},
                 {"arxiv": "ratio", "arxiv_lo": "ratio_lo",
                  "arxiv_hi": "ratio_hi"})]
        v = from_sources(reports, s[:1])
        items.append(item(short(key), v, s, key=key))
    return {"figure": "F4", "items": items}


def data_f5(reports):
    items = []
    for v in ("draft", "final"):
        for p in reports[f"f5{v}"].d["paragraphs"]:
            s = [src(f"f5{v}", "paragraphs", {"index": p["index"]},
                     {"load": "load", "dense": "dense", "words": "words"})]
            items.append(item(f"{v} {p['index']}",
                              from_sources(reports, s), s, version=v,
                              index=p["index"]))
    key = f"{F5_BLOG}|{F5_READING}"
    s = [src("density", "H3: dense paragraphs, draft and final",
             {"key": key}, {"draft.paragraphs": "draft.paragraphs",
                            "draft.dense": "draft.dense",
                            "final.paragraphs": "final.paragraphs",
                            "final.dense": "final.dense"})]
    counts = f5_counts(items)
    return {"figure": "F5", "blog": F5_BLOG, "reading": F5_READING,
            "items": items, "counts": item("counts", counts, s)}


def f5_counts(items):
    """Cells and outlined cells per version, as drawn."""
    out = {}
    for v in ("draft", "final"):
        cells = [x for x in items if x["version"] == v]
        out[f"{v}.paragraphs"] = len(cells)
        out[f"{v}.dense"] = sum(1 for x in cells if x["plot"]["dense"])
    return out


def group_of(rank):
    for tag, _, ranks in F6_GROUPS:
        if rank in ranks:
            return tag
    return ""


def data_f6(reports):
    items = []
    m = reports["mine"]
    ranks = [r for _, _, rs in F6_GROUPS for r in sorted(rs)]
    for rank in ranks:
        s = [src("mine", "Candidates: primary", {"rank": rank},
                 {"held": "heldout.value", "held_lo": "heldout.lo",
                  "held_hi": "heldout.hi", "replicates": "replicates"})]
        row = m.row("Candidates: primary", {"rank": rank})
        # The report prints the arXiv ratio only for replicated
        # candidates (table "H3: arXiv, primary").
        if row["replicates"]:
            s.append(src("mine", "H3: arXiv, primary", {"rank": rank},
                         {"arxiv": "arxiv.value", "arxiv_lo": "arxiv.lo",
                          "arxiv_hi": "arxiv.hi"}))
        key = F6_PATTERN.get(rank)
        label = short(key) if key else ""
        items.append(item(label, from_sources(reports, s), s, rank=rank,
                          group=group_of(rank), key=key,
                          subtree=row["subtree"]))
    return {"figure": "F6", "items": items}


DATA = {"F1": data_f1, "F2": data_f2, "F3": data_f3, "F4": data_f4,
        "F5": data_f5, "F6": data_f6}


def load_reports(need_f5=True):
    out = {k: Report.load(k, v) for k, v in REPORTS.items()}
    if need_f5:
        for v in ("draft", "final"):
            p = PRIVATE / f"{v}.json"
            if not p.exists():
                raise FileNotFoundError(
                    f"{p} is missing: run ticfinder --density --json on "
                    f"the {v} of {F5_BLOG} (see images/paper/README.md)")
            out[f"f5{v}"] = Plain.load(f"f5{v}", p)
    return out


# --------------------------------------------------------------- check

def printed(x):
    """A value as the reports print it."""
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float) or x == "inf":
        return JC.f(x)
    if isinstance(x, list):
        return ", ".join(x)
    if x == "" or x is None:
        return "-"
    return str(x)


def check_item(reports, it):
    """Differences between one plotted item and its sources."""
    bad = []
    for s in it["sources"]:
        rep = reports[s["report"]]
        try:
            row = rep.row(s["table"], s["match"])
        except KeyError as e:
            bad.append(f"{it['label']}: {e}")
            continue
        line = rep.line(row)
        if isinstance(rep, Report) and line is None:
            bad.append(f"{it['label']}: {s['report']} row {s['match']} in "
                       f"{s['table']!r} is not a row of the markdown report")
        for k, path in s["fields"].items():
            want, got = get(row, path), it["plot"].get(k)
            if printed(want) != printed(got):
                bad.append(f"{it['label']}: {k} plotted {printed(got)}, "
                           f"{s['report']} {s['table']!r} {path} is "
                           f"{printed(want)}")
            elif line is not None and isinstance(want, (int, float)) \
                    and not isinstance(want, bool) \
                    and printed(want) not in line:
                bad.append(f"{it['label']}: {k} {printed(want)} not in the "
                           f"printed row")
    return bad


def check_figure(reports, d):
    bad = []
    for it in d["items"]:
        bad += check_item(reports, it)
    if d["figure"] == "F5":
        c = d["counts"]
        drawn = f5_counts(d["items"])
        if drawn != c["plot"]:
            bad.append(f"counts: stored {c['plot']}, cells give {drawn}")
        bad += check_item(reports, c)
    return bad


def cmd_check(args):
    try:
        reports = load_reports()
    except FileNotFoundError as e:
        print(f"F5 source: {e}")
        reports = load_reports(need_f5=False)
    fails = 0
    for fig in FIGURES:
        p = OUT / f"{fig}.json"
        if not p.exists():
            print(f"{fig}: {p.relative_to(ROOT)} missing (run draw)")
            fails += 1
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if fig == "F5" and "f5draft" not in reports:
            print(f"{fig}: source missing, not checked")
            fails += 1
            continue
        bad = check_figure(reports, d)
        n = sum(len(s["fields"]) for it in d["items"] for s in it["sources"])
        if fig == "F5":
            n += len(d["counts"]["sources"][0]["fields"])
        print(f"{fig}: {len(d['items'])} plotted rows, {n} values: "
              + ("MATCH" if not bad else f"{len(bad)} DIFFER"))
        for b in bad[:10]:
            print("  " + b)
        fails += bool(bad)
        lab = check_labels(d, pattern_shares(reports["llm"]))
        nt = sum(len(v) for v in d.get("text", {}).values())
        print(f"{fig}: labels, {nt} texts: "
              + ("MATCH" if not lab else f"{len(lab)} DIFFER"))
        for b in lab[:10]:
            print("  " + b)
        fails += bool(lab)
    return 1 if fails else 0


# ---------------------------------------------------------- labels (H3)

AXIS_HEADS = ("LR (95% CI)", "Held-out LR (95% CI)", "arXiv change (95% CI)")
# The quantity axes of each figure, in drawing order (x then y, left
# panel first). Titles of other axes (F5's paragraph axis and colour bar)
# name no quantity of the rule.
AXES_RULE = {
    "F1": ["LR (95% CI)"],
    "F2": ["LR (95% CI)"],
    "F3": ["arXiv change (95% CI)"],
    "F4": ["arXiv change (95% CI)", "LR (95% CI)"],
    "F5": [],
    "F6": ["Held-out LR (95% CI)", "arXiv change (95% CI)"],
}
QUANTITY_WORDS = ("LR", "ratio", "arxiv", "held-out", "change")
LEGEND_WORDS = {"whole corpus", "held-out half", "abstracts", "bodies",
                "construction", "pattern"}
# Figures whose markers carry only construction or pattern: every marker
# is a circle, so no shape codes the report's flag (TF-025).
CIRCLE_ONLY = ("F1", "F4")
GROUP_RULE = {"F2": ["hand-written", "mined"],
              "F6": [name for _, name, _ in F6_GROUPS]}
ID_RE = r"[A-Z][A-Z_]*[A-Z]"
PAT_RE = r"[a-z][a-z_]*[a-z]"


def norm(t):
    return " ".join(t.split())


def is_quantity(t):
    low = t.lower()
    return any((w in t) if w == "LR" else (w in low) for w in QUANTITY_WORDS)


def expected_row(fig, it, parent):
    """The label lines an item must carry under the rule, built from its
    key, rank and group (not from its stored label)."""
    if fig == "F6":
        name = short(it["key"]) if it.get("key") else ""
        return [f"{it['rank']} {name}".rstrip()]
    lines = [short(it["key"]) if it.get("key") else it["label"]]
    if parent and kind(it) == "pattern":
        lines.append(PARENT + it["key"].split("|")[0])
    return lines


def check_labels(d, shares=None):
    """Differences between a figure's recorded text and the labelling
    rule. d["text"] is what draw found in the drawn figure. SHARES, from
    pattern_shares, tests the patterns plotted beside their construction."""
    import re
    fig, t, bad = d["figure"], d.get("text"), []
    if t is None:
        return ["no recorded text (run draw)"]
    its = d["items"]
    mix = mixed(its)
    # a pattern beside its construction that holds nearly all its findings
    if shares is not None:
        cons = {it["key"] for it in its if it.get("key")
                and kind(it) == "construction"}
        for it in its:
            k = it.get("key") or ""
            if "|" in k and k.split("|")[0] in cons and near_only(shares, k):
                bad.append(f"{short(k)!r}: holds all but a handful of "
                           f"{k.split('|')[0]}'s findings; leave it out")
    # rows: spelling, case, font, parent line, marker fill
    if fig != "F5":
        if len(t["rows"]) != len(its):
            bad.append(f"{len(t['rows'])} row labels for {len(its)} rows")
        for it, r in zip(its, t["rows"]):
            lines = [x.rstrip(" *") for x in r["text"].split("\n")]
            if fig == "F6":
                lines = [norm(lines[0])]
            key = it.get("key")
            name = it["label"]
            if key:
                want = short(key)
                rx = PAT_RE if kind(it) == "pattern" else ID_RE
                if name != want or not re.fullmatch(rx, name):
                    bad.append(f"{r['text']!r}: name is not the "
                               f"{kind(it)} {want!r} in its case")
            if (key or fig == "F6") and r["family"] != MONO:
                bad.append(f"{r['text']!r}: set in {r['family']}, "
                           f"not {MONO}")
            if fig in CIRCLE_ONLY and key and (
                    not r.get("shapes")
                    or any(x != "o" for x in r["shapes"])):
                bad.append(f"{r['text']!r}: marker {r.get('shapes')}, "
                           f"want circles only")
            exp = expected_row(fig, it, parent=mix or fig == "F2")
            if fig == "F6":
                exp = [norm(exp[0])]
            if lines != exp:
                bad.append(f"{r['text']!r}: want {chr(10).join(exp)!r}")
            if mix and key:
                want_fill = "open" if kind(it) == "pattern" else "filled"
                if any(f != want_fill for f in r["fills"]) or not r["fills"]:
                    bad.append(f"{r['text']!r}: {kind(it)} marker "
                               f"{r['fills']}, want {want_fill}")
    for w in ("construction", "pattern"):
        if mix and w not in t["legend"]:
            bad.append(f"legend has no {w!r} entry")
        elif not mix and w in t["legend"]:
            bad.append(f"legend has a {w!r} entry, and the figure holds "
                       f"one kind of row")
    # axis titles
    q = [norm(x) for x in t["titles"] if is_quantity(norm(x))]
    want = AXES_RULE.get(fig, [])
    if len(q) != len(want) or any(not a.startswith(w)
                                  for a, w in zip(q, want)):
        bad.append(f"axis titles {q}, want {want}")
    # legend entries
    for e in t["legend"]:
        if norm(e) not in LEGEND_WORDS:
            bad.append(f"legend entry {e!r} is not in the article's words")
    # group names
    g = [norm(x) for x in t["groups"]]
    if g != GROUP_RULE.get(fig, []):
        bad.append(f"group names {g}, want {GROUP_RULE.get(fig, [])}")
    return bad


def record_text(fig, d):
    """The text of a drawn figure that the rule covers: axis titles,
    legend entries, group names, and one label per plotted row with its
    font and marker fills."""
    from matplotlib.text import Text
    from matplotlib.colors import to_rgba
    out = {"titles": [], "legend": [], "groups": [], "rows": []}
    axes = [a for a in fig.axes if a.get_label() != "<colorbar>"]
    for a in fig.axes:
        for lab in (a.get_xlabel(), a.get_ylabel()):
            if lab:
                out["titles"].append(lab)
    legs = list(fig.legends) + [a.get_legend() for a in axes
                                if a.get_legend()]
    for lg in legs:
        out["legend"] += [x.get_text() for x in lg.get_texts()]
    texts = [x for x in fig.findobj(Text) if x.get_visible()]
    out["groups"] = [x.get_text() for x in texts if x.get_gid() == "group"]
    rows = {x.get_gid(): x for x in texts
            if (x.get_gid() or "").startswith("row")}
    if not rows and d["figure"] != "F5":
        ticks = [x for x in axes[0].get_yticklabels() if x.get_text()]
        rows = {f"row{i}": x for i, x in enumerate(ticks)}
    fills, shapes = {}, {}
    for ln in fig.findobj(lambda o: (getattr(o, "get_gid", lambda: None)()
                                     or "").startswith("mark")):
        open_ = to_rgba(ln.get_markerfacecolor()) == (1, 1, 1, 1)
        fills.setdefault(ln.get_gid(), []).append(
            "open" if open_ else "filled")
        shapes.setdefault(ln.get_gid(), []).append(ln.get_marker())
    for i in range(len(rows)):
        x = rows[f"row{i}"]
        out["rows"].append({"text": x.get_text(),
                            "family": x.get_fontfamily()[0],
                            "fills": fills.get(f"mark{i}", []),
                            "shapes": shapes.get(f"mark{i}", [])})
    return out


# ---------------------------------------------------------------- draw

WIDTH = 3.5             # inches, one column
MIN_PT = 7
SANS = "DejaVu Sans"
MONO = "DejaVu Sans Mono"
GRAY = "0.55"
LIGHT = "0.8"


def mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams.update({
        "font.family": SANS, "font.size": MIN_PT,
        "axes.titlesize": MIN_PT, "axes.labelsize": MIN_PT,
        "xtick.labelsize": MIN_PT, "ytick.labelsize": MIN_PT,
        "legend.fontsize": MIN_PT, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "lines.linewidth": 0.8, "svg.fonttype": "path", "pdf.fonttype": 42,
        "svg.hashsalt": "tf023", "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False,
    })
    return matplotlib, plt


# Fill carries construction (filled) or pattern (open), labelling rule
# item 2. No marker codes the report's flag (TF-025): F1 and F4 draw
# circles only, F3's shape carries the text type and F2's the corpus half.
FILL = {"construction": "black", "pattern": "white"}
DOT = dict(marker="o", mfc="black", mec="black")
OPEN_SQUARE = dict(marker="s", mfc="white", mec="black")
PARENT = "in "          # second line of a pattern label: "in TRICOLON"


def kind(it):
    return "pattern" if "|" in (it.get("key") or "") else "construction"


def mixed(items):
    """True when the items hold both constructions and patterns."""
    return len({kind(it) for it in items if it.get("key")}) == 2


def row_label(it, parent=True):
    """A row's label: the id or pattern name, and for a pattern a second
    line naming its parent construction."""
#    if parent and kind(it) == "pattern":
#        return f"{it['label']}\n{PARENT}{it['key'].split('|')[0]}"
    return it["label"]


def mark(shape, k):
    return dict(marker=shape, mfc=FILL[k], mec="black")


def pair(shapes, fills, **kw):
    """A legend handle of several markers side by side."""
    from matplotlib.lines import Line2D
    return tuple(Line2D([], [], linestyle="none", ms=3.6, mew=0.8,
                        marker=sh, mfc=fc, mec="black")
                 for sh, fc in zip(shapes, fills))


def tuple_legend(ax, handles, texts, **kw):
    from matplotlib.legend_handler import HandlerTuple
    lg = ax.legend(handles, texts, handletextpad=0.4, borderaxespad=0.2,
                   handlelength=2.0, labelspacing=0.35, frameon=True,
                   framealpha=1, facecolor="white", edgecolor="none",
                   handler_map={tuple: HandlerTuple(ndivide=None, pad=0.4)},
                   **kw)
    lg.set_zorder(5)
    return lg


def kind_legend(ax, **kw):
    """Filled circle for a construction, open circle for a pattern."""
    h = [pair("o", (FILL["construction"],)), pair("o", (FILL["pattern"],))]
    return tuple_legend(ax, h, ["construction", "pattern"], **kw)


def log_ticks(ax, axis, ticks):
    from matplotlib.ticker import FixedLocator, NullFormatter
    a = ax.xaxis if axis == "x" else ax.yaxis
    a.set_major_locator(FixedLocator(ticks))
    a.set_major_formatter(
        __import__("matplotlib.ticker", fromlist=["FuncFormatter"])
        .FuncFormatter(lambda v, _: f"{v:g}"))
    a.set_minor_formatter(NullFormatter())


def errbar(ax, x, y, lo, hi, axis="x", **kw):
    """A point with its interval; lo and hi are interval ends."""
    m = dict(DOT)
    m.update({k: kw.pop(k) for k in list(kw) if k in ("marker", "mfc",
                                                      "mec")})
    if axis == "x":
        ax.errorbar([x], [y], xerr=[[x - lo], [hi - x]], fmt="none",
                    ecolor=kw.get("ecolor", "black"), elinewidth=0.8,
                    capsize=0, zorder=2)
    else:
        ax.errorbar([x], [y], yerr=[[y - lo], [hi - y]], fmt="none",
                    ecolor=kw.get("ecolor", "black"), elinewidth=0.8,
                    capsize=0, zorder=2)
    ax.plot([x], [y], linestyle="none", ms=kw.get("ms", 3.6), zorder=3,
            mew=0.8, gid=kw.get("gid"), **m)


def ylabels(ax, labels, family=MONO, fontsize=MIN_PT):
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, family=family, fontsize=fontsize)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0, pad=2)


def cut_lines(ax, top_text=True):
    ax.axvline(1, color=GRAY, lw=0.7, zorder=1)
    ax.axvline(3, color=GRAY, lw=0.7, ls=(0, (3, 2)), zorder=1)
    if top_text:
        for x, t, ha, dx in ((1, "med", "right", -2), (3, "high", "left", 2)):
            ax.annotate(t, (x, 1), xycoords=("data", "axes fraction"),
                        xytext=(dx, 1), textcoords="offset points",
                        ha=ha, va="bottom", fontsize=MIN_PT)


def draw_f1(plt, d):
    its = d["items"]
    fig, ax = plt.subplots(figsize=(WIDTH, 3.6), layout="constrained")
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(ax, p["lr"], i, p["lr_lo"], p["lr_hi"], gid=f"mark{i}",
               **mark("o", kind(it)))
    ax.set_xscale("log")
    ax.set_xlim(0.05, 40)
    log_ticks(ax, "x", [0.1, 0.3, 1, 3, 10, 30])
    cut_lines(ax)
    ylabels(ax, [row_label(it) for it in its])
    ax.set_xlabel("LR (95% CI)")
    kind_legend(ax, loc="lower right")
    return fig


def draw_f2(plt, d):
    from matplotlib.lines import Line2D
    its = d["items"]
    fig, ax = plt.subplots(figsize=(WIDTH, 3.2), layout="constrained")
    off = 0.17
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(ax, p["whole_lr"], i - off, p["whole_lr_lo"],
               p["whole_lr_hi"], gid=f"mark{i}")
        errbar(ax, p["held_lr"], i + off, p["held_lr_lo"], p["held_lr_hi"],
               **OPEN_SQUARE, ecolor=GRAY,
               gid=f"mark{i}")
    ax.set_xscale("log")
    ax.set_xlim(0.45, 40)
    log_ticks(ax, "x", [1, 3, 10, 30])
    cut_lines(ax)
    ylabels(ax, [row_label(it) for it in its])
    split = sum(1 for it in its if it["group"] == "hand-written")
    ax.axhline(split - 0.5, color=LIGHT, lw=0.6)
    for y, t in ((-0.4, "hand-written"), (split - 0.4, "mined")):
        ax.text(0.5, y, t, ha="left", va="top", fontsize=MIN_PT,
                style="italic", gid="group")
    ax.set_xlabel("LR (95% CI)")
    h = [Line2D([], [], linestyle="none", ms=3.6, mew=0.8, **DOT),
         Line2D([], [], linestyle="none", ms=3.6, mew=0.8, **OPEN_SQUARE)]
    lg = ax.legend(h, ["whole corpus", "held-out half"], loc="lower left",
                   bbox_to_anchor=(0.0, 0), handletextpad=0.2,
                   borderaxespad=0.2, frameon=True, framealpha=1,
                   facecolor="white", edgecolor="none")
    lg.set_zorder(5)
    return fig


def draw_f3(plt, d):
    its = d["items"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.9), layout="constrained")
    off = 0.17
    for i, it in enumerate(its):
        p, k = it["plot"], kind(it)
        errbar(ax, p["abstract"], i - off, p["abstract_lo"],
               p["abstract_hi"], ecolor=GRAY, gid=f"mark{i}",
               **mark("s", k))
        errbar(ax, p["body"], i + off, p["body_lo"], p["body_hi"],
               gid=f"mark{i}", **mark("o", k))
    ax.set_xscale("log")
    ax.set_xlim(0.6, 4.5)
    log_ticks(ax, "x", [0.7, 1, 1.5, 2, 3, 4])
    ax.axvline(1, color=GRAY, lw=0.7, zorder=1)
    labels = [row_label(it).replace(
        "\n", " *\n" if not it["plot"]["inside"] else "\n", 1)
        if "\n" in row_label(it) else
        row_label(it) + (" *" if not it["plot"]["inside"] else "")
        for it in its]
    ylabels(ax, labels)
    for t, it in zip(ax.get_yticklabels(), its):
        if not it["plot"]["inside"]:
            t.set_fontweight("bold")
    ax.set_xlabel("arXiv change (95% CI)")
    b, w = FILL["construction"], FILL["pattern"]
    if mixed(its):
        h = [pair("ss", (b, w)), pair("oo", (b, w)),
             pair("so", (b, b)), pair("so", (w, w))]
        t, up = ["abstracts", "bodies", "construction", "pattern"], 0.27
    else:
        h, t, up = [pair("s", (b,)), pair("o", (b,))], \
            ["abstracts", "bodies"], 0.14
    tuple_legend(ax, h, t, loc="lower right")
    ax.text(0.99, 0.02 + up, "* body outside\nabstract interval",
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=MIN_PT)
    return fig


# F4 label placement (TF-025): offset in points (dx, dy), alignment, and
# for a label away from its point the corner of the label its leader line
# starts from, as a fraction of its box (None: no leader). Chosen by measuring
# every label against the interval bars, markers, other labels, the
# legend and the axes edges (f4_clashes); draw prints the clashes left.
F4_LABEL = {
    "cc_negated_apposition": (20, 28, "right", "bottom", (0.8, 0)),
    "zero_object_relative": (-32, 26, "right", "bottom", (1, 0)),
    "cc_parallel_sibling": (-31, 5, "right", "bottom", (1, 0)),
    "OBJECT_RELATIVE": (-2, -8, "right", "center", None),
    "CORRECTIVE_CONTRAST": (2, -14, "left", "bottom", None),
    "BORROWED_RIGOUR": (-2, -8, "right", "center", None),
    "af_rather_than": (26, -100, "right", "bottom", (1, 1)),
    "TRICOLON": (6, 0, "left", "center", None),
    "ALTERNATIVE_FRAMING": (-33, 33, "left", "top", (0.75, 0)),
    "EMPHATIC_REFLEXIVE": (-2, -8, "right", "center", None),
    "PARTICIPIAL_TAIL": (0, -15, "center", "top", None),
    "ABSTRACT_ADVERB": (3, -23, "left", "top", (0.1, 1)),
    "LLM_DICTION": (-25, -8, "center", "center", None),
}


F4_LIMITS = ((0.3, 8), (0.05, 100))
F4_HEIGHT = 3.8
F4_LEGEND_TOP = True    # legend in one row above the plot


def draw_f4(plt, d, place=None):
    place = F4_LABEL if place is None else place
    fig, ax = plt.subplots(figsize=(WIDTH, F4_HEIGHT), layout="constrained")
    for i, it in enumerate(d["items"]):
        p = it["plot"]
        x, y = p["arxiv"], p["lr"]
        ax.errorbar([x], [y], xerr=[[x - p["arxiv_lo"]],
                                    [p["arxiv_hi"] - x]],
                    yerr=[[y - p["lr_lo"]], [p["lr_hi"] - y]], fmt="none",
                    ecolor=LIGHT, elinewidth=0.7, capsize=0, zorder=2,
                    gid=f"bar{i}")
        ax.plot([x], [y], linestyle="none", ms=3.6, mew=0.8, zorder=3,
                gid=f"mark{i}", **mark("o", kind(it)))
        if it["label"] not in place:
            continue
        dx, dy, ha, va, lead = place[it["label"]]
        arrow = dict(arrowstyle="-", color=GRAY, lw=0.5, shrinkA=0,
                     shrinkB=2.5, relpos=lead) if lead else None
        ax.annotate(row_label(it), (x, y), xytext=(dx, dy),
                    textcoords="offset points", ha=ha, va=va,
                    family=MONO, fontsize=MIN_PT, zorder=4, gid=f"row{i}",
                    linespacing=1.0, arrowprops=arrow,
                    bbox=dict(boxstyle="square,pad=0.05", fc="white",
                              ec="none"))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*F4_LIMITS[0])
    ax.set_ylim(*F4_LIMITS[1])
    log_ticks(ax, "x", [0.5, 1, 2, 3, 5])
    log_ticks(ax, "y", [0.1, 0.3, 1, 3, 10, 30])
    ax.axhline(1, color=GRAY, lw=0.7, zorder=1)
    ax.axvline(1, color=GRAY, lw=0.7, zorder=1)
    ax.set_xlabel("arXiv change (95% CI)")
    ax.set_ylabel("LR (95% CI)")
    if F4_LEGEND_TOP:
        kind_legend(ax, loc="lower center", bbox_to_anchor=(0.5, 1.0),
                    ncol=2, columnspacing=1.5)
    else:
        kind_legend(ax, loc="lower right")
    return fig


def _seg_hits_box(a, b, box, n=40):
    """True when the segment A-B passes through BOX (x0, y0, x1, y1)."""
    for k in range(n + 1):
        x = a[0] + (b[0] - a[0]) * k / n
        y = a[1] + (b[1] - a[1]) * k / n
        if box[0] < x < box[2] and box[1] < y < box[3]:
            return True
    return False


def f4_clashes(fig):
    """Point labels of F4 that touch an interval bar, a marker, another
    label, a leader line or the legend, or reach past the axes."""
    from matplotlib.text import Annotation
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    ax = fig.axes[0]
    px = fig.dpi / 72
    tr = ax.transData
    labels = {}
    for t in ax.findobj(Annotation):
        g = t.get_gid() or ""
        if g.startswith("row"):
            e = t.get_bbox_patch().get_window_extent(r)
            labels[int(g[3:])] = (t, (e.x0 - px, e.y0 - px,
                                      e.x1 + px, e.y1 + px))
    bars = {}
    for c in ax.collections:
        g = c.get_gid() or ""
        if g.startswith("bar"):
            bars.setdefault(int(g[3:]), []).extend(
                [tr.transform(s) for s in c.get_segments()])
    marks = {}
    for ln in ax.get_lines():
        g = ln.get_gid() or ""
        if g.startswith("mark"):
            marks[int(g[4:])] = tr.transform(
                (ln.get_xdata()[0], ln.get_ydata()[0]))
    leaders = {}
    for i, (t, _) in labels.items():
        ap = t.arrow_patch
        if ap is not None:
            v = ap.get_path().vertices
            leaders[i] = (v[0], v[-1])
    rad = (3.6 / 2 + 0.8) * px
    ab = ax.bbox
    lg = ax.get_legend().get_window_extent(r)
    out = []
    name = {i: t.get_text().split("\n")[0] for i, (t, _) in labels.items()}
    for i, (t, box) in labels.items():
        n = name[i]
        if box[0] < ab.x0 or box[1] < ab.y0 or box[2] > ab.x1 \
                or box[3] > ab.y1:
            out.append(f"{n}: reaches past the axes")
        if box[0] < lg.x1 and box[2] > lg.x0 and box[1] < lg.y1 \
                and box[3] > lg.y0:
            out.append(f"{n}: overlaps the legend")
        for j, segs in bars.items():
            if any(_seg_hits_box(a, b, box) for a, b in segs):
                out.append(f"{n}: crossed by the interval bar of {name[j]}")
        for j, (mx, my) in marks.items():
            if box[0] - rad < mx < box[2] + rad and \
                    box[1] - rad < my < box[3] + rad:
                out.append(f"{n}: covers the marker of {name[j]}")
        for j, (_, b2) in labels.items():
            if j > i and box[0] < b2[2] and box[2] > b2[0] \
                    and box[1] < b2[3] and box[3] > b2[1]:
                out.append(f"{n}: overlaps the label {name[j]}")
        for j, (a, b) in leaders.items():
            if j != i and _seg_hits_box(a, b, box):
                out.append(f"{n}: crossed by the leader of {name[j]}")
    for i, (a, b) in leaders.items():
        for j, segs in bars.items():
            if j == i:
                continue
            for s0, s1 in segs:
                if _cross(a, b, s0, s1):
                    out.append(f"leader of {name[i]}: crosses the "
                               f"interval bar of {name[j]}")
                    break
        for j, (mx, my) in marks.items():
            if j != i and _seg_hits_box(a, b, (mx - rad, my - rad,
                                               mx + rad, my + rad)):
                out.append(f"leader of {name[i]}: crosses the marker "
                           f"of {name[j]}")
    return out


def _cross(p1, p2, q1, q2):
    """True when segments P1-P2 and Q1-Q2 cross."""
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (o(p1, p2, q1) * o(p1, p2, q2) < 0
            and o(q1, q2, p1) * o(q1, q2, p2) < 0)


def draw_f5(plt, d):
    import matplotlib as M
    from matplotlib.patches import Rectangle
    cmap = M.colormaps["Greys"]
    norm = M.colors.Normalize(0, F5_CAP)
    its = d["items"]
    n = max(x["index"] for x in its) + 1
    fig, ax = plt.subplots(figsize=(WIDTH, 1.15), layout="constrained")
    rows = (("draft", "first commit"), ("final", "published"))
    for r, (v, _) in enumerate(rows):
        for it in (x for x in its if x["version"] == v):
            p, i = it["plot"], it["index"]
            load = p["load"] if p["load"] is not None else 0.0
            ax.add_patch(Rectangle((i, r), 1, 0.8, lw=0,
                                   fc=cmap(norm(min(load, F5_CAP)))))
        for it in (x for x in its if x["version"] == v
                   and x["plot"]["dense"]):
            ax.add_patch(Rectangle((it["index"] - 0.25, r - 0.12), 1.5,
                                   1.04, lw=0.9, ec="black", fc="none",
                                   zorder=3))
    ax.set_xlim(-1, n + 1)
    ax.set_ylim(1.95, -0.2)
    ax.set_yticks([0.4, 1.4])
    ax.set_yticklabels([t for _, t in rows])
    ax.tick_params(axis="y", length=0, pad=2)
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_xlabel("paragraph, in document order")
    sm = M.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=ax, orientation="vertical", fraction=0.05,
                      pad=0.02, aspect=8)
    cb.set_ticks([0, 2, 4, 6])
    cb.set_ticklabels(["0", "2", "4", "6+"])
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(width=0.5, length=2)
    cb.set_label("findings over\nexpected", fontsize=MIN_PT)
    return fig


def f6_rows(its):
    """Y positions: a header row before each group, then its rows."""
    ys, heads, y = [], [], 0
    for tag, name, _ in F6_GROUPS:
        heads.append((y, name))
        y += 1
        for it in its:
            if it["group"] == tag:
                ys.append(y)
                y += 1
    return ys, heads, y


def f6_label(it):
    """Rank and pattern name; the rank alone for a subtree without one."""
    name = short(it["key"]) if it.get("key") else ""
    return f"{it['rank']:>2} {name}".rstrip()


def draw_f6(plt, d):
    from matplotlib.transforms import blended_transform_factory
    its = d["items"]
    ys, heads, n = f6_rows(its)
    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(WIDTH, 3.1), sharey=True, layout="constrained",
        gridspec_kw={"width_ratios": [1.1, 1]})
    for i, (y, it) in enumerate(zip(ys, its)):
        p = it["plot"]
        errbar(a1, p["held"], y, p["held_lo"], p["held_hi"], gid=f"mark{i}")
        errbar(a2, p["arxiv"], y, p["arxiv_lo"], p["arxiv_hi"],
               gid=f"mark{i}")
    a1.set_xscale("log")
    a1.set_xlim(0.8, 40)
    log_ticks(a1, "x", [1, 3, 10, 30])
    a2.set_xscale("log")
    a2.set_xlim(0.7, 3.6)
    log_ticks(a2, "x", [1, 2, 3])
    for a in (a1, a2):
        a.axvline(1, color=GRAY, lw=0.7, zorder=1)
        for y, _ in heads[1:]:
            a.axhline(y - 0.5, color=LIGHT, lw=0.6, zorder=0)
    a1.set_yticks(ys)
    # Monospace, so trailing spaces put a rank without a pattern name in
    # the same column as the other ranks.
    labs = [f6_label(it) for it in its]
    w = max(len(x) for x in labs)
    a1.set_yticklabels([x.ljust(w) for x in labs], family=MONO,
                       fontsize=MIN_PT)
    a1.tick_params(axis="y", length=0, pad=2)
    a2.tick_params(axis="y", length=0)
    a1.set_ylim(n - 0.5, -0.5)
    tr = blended_transform_factory(fig.transFigure, a1.transData)
    for y, name in heads:
        a1.text(0.012, y, name, transform=tr, ha="left", va="center",
                fontsize=MIN_PT, style="italic", gid="group",
                in_layout=False, clip_on=False)
    a1.set_xlabel("Held-out LR\n(95% CI)")
    a2.set_xlabel("arXiv change\n(95% CI)")
    clear_headers(fig, a1)
    return fig


def clear_headers(fig, ax, pad_pt=3):
    """Move the panels right until the group headers, which sit outside
    the layout, end before the left panel's axis (TF-025: the row labels
    are now narrower than the widest header)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    right = max(t.get_window_extent(r).x1 for t in ax.texts
                if t.get_gid() == "group")
    need = right + pad_pt * fig.dpi / 72 - ax.get_window_extent(r).x0
    if need > 0:
        # Rounded, so float noise in the measured extents cannot change
        # the layout and a redraw stays byte-identical.
        left = round(need / fig.bbox.width + 0.0005, 3)
        fig.get_layout_engine().set(rect=(left, 0, 1 - left, 1))
        fig.canvas.draw()


DRAW = {"F1": draw_f1, "F2": draw_f2, "F3": draw_f3, "F4": draw_f4,
        "F5": draw_f5, "F6": draw_f6}


def text_sizes(fig):
    """Sizes of every visible text in the figure, in points."""
    from matplotlib.text import Text
    out = []
    for t in fig.findobj(Text):
        if t.get_visible() and t.get_text().strip():
            out.append((t.get_fontsize(), t.get_text()[:30]))
    return out


def overflow(fig):
    """Texts that reach outside the figure (they would be cut off)."""
    from matplotlib.text import Text
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    out = []
    for t in fig.findobj(Text):
        if not (t.get_visible() and t.get_text().strip()):
            continue
        b = t.get_window_extent(r)
        if b.x0 < -0.5 or b.y0 < -0.5 or b.x1 > W + 0.5 or b.y1 > H + 0.5:
            out.append(t.get_text()[:30])
    return out


def cmd_draw(args):
    matplotlib, plt = mpl()
    figs = args.figures or list(FIGURES)
    bad = [f for f in figs if f not in FIGURES]
    if bad:
        sys.exit(f"unknown figure {bad}; choose from {FIGURES}")
    reports = load_reports(need_f5="F5" in figs)
    OUT.mkdir(parents=True, exist_ok=True)
    prev = Path(args.preview) if args.preview else None
    if prev:
        prev.mkdir(parents=True, exist_ok=True)
    for name in figs:
        d = DATA[name](reports)
        fig = DRAW[name](plt, d)
        fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})
        fig.savefig(OUT / f"{name}.png", dpi=300)
        fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
        fig.canvas.draw()
        clash = f4_clashes(fig) if name == "F4" else []
        over = overflow(fig)
        fig.canvas.draw()
        sizes = text_sizes(fig)
        small = [s for s in sizes if s[0] < MIN_PT]
        d["text"] = record_text(fig, d)
        (OUT / f"{name}.json").write_text(
            json.dumps(d, indent=1) + "\n", encoding="utf-8")
        from PIL import Image
        im = Image.open(OUT / f"{name}.png")
        w_in = im.size[0] / 300
        print(f"{name}: {len(d['items'])} rows, width {w_in:.2f} in "
              f"(figure {fig.get_figwidth():.2f}), smallest text "
              f"{min(s for s, _ in sizes):g} pt"
              + (f", {len(small)} under {MIN_PT} pt: {small[:3]}"
                 if small else "")
              + (f", text outside the figure: {over[:3]}" if over else "")
              + (f", label clashes: {len(clash)}" if name == "F4" else ""))
        for c in clash:
            print("  " + c)
        if prev:
            im.convert("L").save(prev / f"{name}-gray.png")
            # The page size: the same pixels at 3.5 in wide, 150 dpi.
            g = im.convert("L")
            g.resize((int(WIDTH * 150), int(g.size[1] * WIDTH * 150
                                            / g.size[0]))).save(
                prev / f"{name}-gray-150dpi.png")
        plt.close(fig)
    return 0


# ------------------------------------------------------------ selftest

def synth_reports():
    """Two synthetic reports: an llm-lr one and a mine one, each with its
    markdown rows rendered as jsoncheck renders them."""
    def lrrow(table, key, lr, lo, hi, flag="", ax=(1.5, 1.2, 1.9),
              n=(40, 30)):
        c = key.split("|")[0]
        r = {"table": table, "key": key, "construction": c,
             "llm": {"n": n[0], "rate": 0.5, "rate_lo": 0.4,
                     "rate_hi": 0.6},
             "pool": {"n": n[1], "rate": 0.1, "rate_lo": 0.08,
                      "rate_hi": 0.12},
             "lr": lr, "lr_lo": lo, "lr_hi": hi, "interval": "above 1",
             "arxiv": {"ratio": ax[0], "lo": ax[1], "hi": ax[2]},
             "lr_shrunk": lr, "w": 1.0, "author": {"n": 0},
             "lr_author": None, "lr_author_lo": None, "lr_author_hi": None,
             "flag": flag}
        return r
    llm = {"kind": "llm-lr", "bands": [], "rows": [
        lrrow("LRs: construction", "A_CON", 6.604, 5.26, 8.24, "precision"),
        lrrow("LRs: pattern", "A_CON|a_pat", 19.57, 14.676, 26.18,
              "precision"),
        lrrow("LRs: construction", "B_CON", 0.37, 0.07, 0.94, "vocabulary"),
        lrrow("LRs: construction", "C_CON", 2.03, 1.84, 2.25,
              n=(806, 4569)),
        lrrow("LRs: pattern", "C_CON|c_pat", 2.04, 1.84, 2.26,
              n=(805, 4563)),
        lrrow("LRs: pattern", "C_CON|c_two", 2.0, 1.5, 2.6, n=(760, 2300)),
    ]}
    held = dict(lrrow("Held-out LRs", "A_CON|a_pat", 16.58, 10.99, 24.91))
    held["band_c"] = "high"
    llm["rows"].append(held)
    md = [JC.render("llm-lr", r, llm) for r in llm["rows"]]
    mine = {"kind": "mine", "rows": [{
        "table": "Candidates: primary", "rank": 1,
        "subtree": "ROOT:NOUN(>punct:PUNCT:.)", "llm_n": 5, "llm_docs": 2,
        "pool_n": 9, "ratio": 3.5844, "g2": 474.28,
        "heldout": {"value": 4.2459, "lo": 3.2807, "hi": 5.3251},
        "replicates": True, "llm_rate": 8.9, "author_rate": 4.1,
        "domain": False, "recovers": []}]}
    mine["rows"].append(dict(mine["rows"][0], table="H3: arXiv, primary",
                             arxiv={"pre_n": 7, "pre_rate": 1.5,
                                    "post_n": 8, "post_rate": 2.27,
                                    "value": 1.512, "lo": 1.41,
                                    "hi": 1.62}, rose=True))
    mmd = [JC.render("mine", r, mine) for r in mine["rows"]]
    tf = {"doc.md": {"paragraphs": [
        {"index": 0, "words": 10, "load": 0.0, "dense": []},
        {"index": 1, "words": 50, "load": 4.51, "dense": ["EM_DASH"]}]}}
    return {"llm": Report("llm", llm, md), "mine": Report("mine", mine, mmd),
            "f5draft": Plain("f5draft", tf)}


def cmd_selftest(args):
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

    def raises(fn):
        try:
            fn()
        except KeyError:
            return True
        return False

    R = synth_reports()
    # readers
    check("get dotted path", get({"a": {"b": 3}}, "a.b"), 3)
    check("row by key", R["llm"].row("LRs: construction",
                                     {"key": "B_CON"})["lr"], 0.37)
    check("row absent raises", raises(lambda: R["llm"].row(
        "LRs: construction", {"key": "NONE"})), True)
    check("row in another table raises", raises(lambda: R["llm"].row(
        "LRs: pattern", {"key": "B_CON"})), True)
    check("short name of a pattern", short("A_CON|a_pat"), "a_pat")
    check("short name of a construction", short("A_CON"), "A_CON")
    check("table of a pattern key", llm_table(R["llm"], "A_CON|a_pat"),
          "LRs: pattern")
    check("rendered row is in the report", R["llm"].line(
        R["llm"].row("LRs: construction", {"key": "A_CON"})) is not None,
        True)
    check("paragraph row", R["f5draft"].row("paragraphs",
                                            {"index": 1})["load"], 4.51)
    check("printed float", printed(14.676), "14.68")
    check("printed bool", printed(False), "no")
    check("printed empty flag", printed(""), "-")
    check("printed list", printed(["EM_DASH"]), "EM_DASH")
    check("group of rank 27", group_of(27), "Q")
    check("group of rank 1", group_of(1), "")

    # check: a figure read from the synthetic reports matches
    s1 = [src("llm", "LRs: pattern", {"key": "A_CON|a_pat"},
              {**lr_fields(), "flag": "flag", "arxiv": "arxiv.ratio"})]
    s2 = [src("llm", "LRs: construction", {"key": "B_CON"}, lr_fields())]
    s3 = [src("mine", "Candidates: primary", {"rank": 1},
              {"held": "heldout.value", "held_lo": "heldout.lo",
               "replicates": "replicates"}),
          src("mine", "H3: arXiv, primary", {"rank": 1},
              {"arxiv": "arxiv.value"})]
    s4 = [src("f5draft", "paragraphs", {"index": 1},
              {"load": "load", "dense": "dense"})]
    fig = {"figure": "X", "items": [
        item("a_pat", from_sources(R, s1), s1),
        item("B_CON", from_sources(R, s2), s2),
        item("sub", from_sources(R, s3), s3),
        item("p1", from_sources(R, s4), s4)]}
    check("check: read values match", check_figure(R, fig), [])

    # a plotted value that rounds the same is still a match
    f2 = json.loads(json.dumps(fig))
    f2["items"][0]["plot"]["lr_lo"] = 14.6801
    check("check: same at 2 decimals", check_figure(R, f2), [])

    # the mismatch check must catch: a plotted interval end off by 0.01
    f3 = json.loads(json.dumps(fig))
    f3["items"][1]["plot"]["lr_hi"] = 0.95
    got = check_figure(R, f3)
    check("check: catches a changed interval end",
          len(got) == 1 and "lr_hi plotted 0.95" in got[0], True)

    # a changed flag, a changed count-like bool and a paragraph load
    f4 = json.loads(json.dumps(fig))
    f4["items"][0]["plot"]["flag"] = ""
    f4["items"][2]["plot"]["replicates"] = False
    f4["items"][3]["plot"]["load"] = 4.5
    check("check: catches flag, yes/no and load", len(check_figure(R, f4)),
          3)

    # the JSON row no longer prints as a markdown row (report edited)
    R2 = synth_reports()
    R2["llm"].md = {x.replace("0.07", "0.08") for x in R2["llm"].md}
    got = check_figure(R2, fig)
    check("check: catches a row missing from the markdown",
          any("not a row of the markdown" in b for b in got), True)

    # a source row that has gone
    f5 = json.loads(json.dumps(fig))
    f5["items"][1]["sources"][0]["match"] = {"key": "GONE"}
    check("check: catches a missing source row",
          any("0 rows" in b for b in check_figure(R, f5)), True)

    # F5 counts against the cells drawn
    cells = [item("draft 0", {"dense": []}, [], version="draft", index=0),
             item("draft 1", {"dense": ["X"]}, [], version="draft", index=1),
             item("final 0", {"dense": []}, [], version="final", index=0)]
    check("F5 counts", f5_counts(cells),
          {"draft.paragraphs": 2, "draft.dense": 1,
           "final.paragraphs": 1, "final.dense": 0})

    # labels (H3): a mixed figure that follows the rule, then breaks
    def lab_fig():
        its = [item("A_CON", {}, [], key="A_CON"),
               item("a_pat", {}, [], key="A_CON|a_pat")]
        return {"figure": "F1", "items": its, "text": {
            "titles": ["LR (95% CI)"],
            "legend": ["construction", "pattern"],
            "groups": [],
            "rows": [{"text": "A_CON", "family": MONO, "fills": ["filled"],
                      "shapes": ["o"]},
                     {"text": "a_pat\nin A_CON", "family": MONO,
                      "fills": ["open"], "shapes": ["o"]}]}}
    check("labels: rule followed", check_labels(lab_fig()), [])

    def broken(fn):
        f = lab_fig()
        fn(f)
        return check_labels(f)
    got = broken(lambda f: f["text"]["rows"][1].update(text="a_pat"))
    check("labels: catches a pattern without its parent",
          len(got) == 1 and "in A_CON" in got[0], True)
    got = broken(lambda f: f["text"]["rows"][1].update(
        text="a_pat\nin B_CON"))
    check("labels: catches a wrong parent", len(got), 1)
    got = broken(lambda f: f["text"]["rows"][0].update(fills=["open"]))
    check("labels: catches an open construction marker",
          len(got) == 1 and "want filled" in got[0], True)
    got = broken(lambda f: f["text"]["rows"][0].update(family=SANS))
    check("labels: catches an id not in monospace", len(got), 1)
    got = broken(lambda f: f["items"][0].update(label="a_con"))
    check("labels: catches an id in lower case",
          any("in its case" in b for b in got), True)
    got = broken(lambda f: f["text"].update(
        titles=["LR, LLM corpus over spec pool (95% CI)"]))
    check("labels: catches an axis title off the table header",
          len(got) == 1 and "axis titles" in got[0], True)
    f6 = {"figure": "F6", "items": [], "text": {
        "titles": ["held-out ratio\n(95% CI)", "arXiv change\n(95% CI)"],
        "legend": [], "rows": [],
        "groups": [name for _, name, _ in F6_GROUPS]}}
    check("labels: catches 'held-out ratio'",
          any("axis titles" in b for b in check_labels(f6)), True)
    f6["text"]["titles"][0] = "Held-out LR\n(95% CI)"
    check("labels: Held-out LR title over two lines", check_labels(f6), [])
    f6["text"]["groups"][2] = "closing \"verb it.\" and \"its\" subject"
    check("labels: catches a group name off the binding list",
          len(check_labels(f6)), 1)
    got = broken(lambda f: f["text"].update(
        legend=["construction", "pattern", "held-out"]))
    check("labels: catches a legend entry off the article's words",
          len(got) == 1 and "'held-out'" in got[0], True)
    got = broken(lambda f: f["text"].update(legend=[]))
    check("labels: catches a mixed figure without kind entries",
          len(got), 2)
    got = broken(lambda f: f.pop("text"))
    check("labels: catches a figure without recorded text", got,
          ["no recorded text (run draw)"])

    # TF-025: no flag coding
    got = broken(lambda f: f["text"].update(
        legend=["construction", "pattern", "precision flag"]))
    check("labels: catches a flag legend entry in F1",
          len(got) == 1 and "'precision flag'" in got[0], True)
    got = broken(lambda f: f["text"]["rows"][0].update(shapes=["s"]))
    check("labels: catches a square marker in F1",
          len(got) == 1 and "circles only" in got[0], True)
    f4x = lab_fig()
    f4x["figure"] = "F4"
    f4x["text"]["titles"] = ["arXiv change (95% CI)", "LR (95% CI)"]
    f4x["text"]["rows"][1]["shapes"] = ["^"]
    check("labels: catches a triangle marker in F4",
          len(check_labels(f4x)), 1)

    # TF-025: a pattern that holds all but a handful of its findings
    sh = pattern_shares(R["llm"])
    check("near-only: 805 of 806 and 4563 of 4569",
          near_only(sh, "C_CON|c_pat"), True)
    check("near-only: 94 percent is kept", near_only(sh, "C_CON|c_two"),
          False)
    check("near-only: a pattern without a row is the only pattern",
          near_only(sh, "D_CON|d_only"), True)
    check("near-only: a construction is never left out",
          near_only(sh, "C_CON"), False)
    check("keep: drops the pattern beside its construction",
          keep(sh, ["C_CON", "C_CON|c_pat", "C_CON|c_two"]),
          ["C_CON", "C_CON|c_two"])
    check("keep: a pattern without its construction stays",
          keep(sh, ["D_CON|d_only", "C_CON|c_pat"]),
          ["D_CON|d_only", "C_CON|c_pat"])

    def f3_fig(keys):
        its = [item(short(k), {}, [], key=k) for k in keys]
        rows = [{"text": row_label(it, parent=mixed(its)), "family": MONO,
                 "fills": ["open" if kind(it) == "pattern" else "filled"] * 2,
                 "shapes": ["s", "o"]} for it in its]
        leg = ["abstracts", "bodies"] + (["construction", "pattern"]
                                          if mixed(its) else [])
        return {"figure": "F3", "items": its, "text": {
            "titles": ["arXiv change (95% CI)"], "legend": leg,
            "groups": [], "rows": rows}}
    check("labels: F3 of constructions only follows the rule",
          check_labels(f3_fig(["C_CON", "B_CON"]), sh), [])
    got = check_labels(f3_fig(["C_CON", "C_CON|c_pat"]), sh)
    check("labels: catches a construction's only pattern beside it in F3",
          len(got) == 1 and "leave it out" in got[0], True)
    check("labels: a pattern that is not near-only may stand beside it",
          check_labels(f3_fig(["C_CON", "C_CON|c_two"]), sh), [])
    f3k = f3_fig(["C_CON", "B_CON"])
    f3k["text"]["legend"] += ["construction", "pattern"]
    check("labels: catches kind entries in a one-kind legend",
          len(check_labels(f3k, sh)), 2)

    # TF-025: an F6 row without a pattern reads its rank alone
    def f6_fig(text, family=MONO):
        its = [item("", {}, [], rank=3, group="C", key=None,
                    subtree="ROOT:VERB(<ccomp:VERB)")]
        return {"figure": "F6", "items": its, "text": {
            "titles": ["Held-out LR\n(95% CI)", "arXiv change\n(95% CI)"],
            "legend": [], "groups": [name for _, name, _ in F6_GROUPS],
            "rows": [{"text": text, "family": family, "fills": ["filled"],
                      "shapes": ["o"]}]}}
    check("labels: F6 rank alone (' 3') follows the rule",
          check_labels(f6_fig(" 3")), [])
    got = check_labels(f6_fig(" 3 VERB(<ccomp:VERB)"))
    check("labels: catches a short subtree string as an F6 label",
          len(got) == 1 and "want '3'" in got[0], True)
    check("labels: catches '3 stacked clause' as an F6 label",
          len(check_labels(f6_fig(" 3 stacked clause"))), 1)
    f6s = f6_fig(" 3 ROOT:VERB(<ccomp:VERB)")
    f6s["items"][0]["label"] = "ROOT:VERB(<ccomp:VERB)"
    check("labels: catches a full subtree string as an F6 label",
          len(check_labels(f6s)), 1)
    check("labels: catches an F6 row not in monospace",
          len(check_labels(f6_fig(" 3", family=SANS))), 1)
    check("F6 rank 27 maps to every_subject", short(F6_PATTERN[27]),
          "every_subject")
    check("F6 ranks without a pattern are all stacked clauses",
          {group_of(r) for _, _, rs in F6_GROUPS for r in rs
           if r not in F6_PATTERN}, {"C"})
    check("F6 rows: 13 ranks, a header per group",
          f6_rows([{"group": group_of(r)} for _, _, rs in F6_GROUPS
                   for r in rs])[2], 13 + 4)

    print(f"selftest: {rows - len(fails)}/{rows} rows pass")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw")
    d.add_argument("figures", nargs="*")
    d.add_argument("--preview", help="also write grayscale copies here")
    sub.add_parser("check")
    s = sub.add_parser("selftest")
    s.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    return {"draw": cmd_draw, "check": cmd_check,
            "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
