#!/usr/bin/env python3
"""Figures for the article (TF-023).

  draw [FIGURE ...]
             draw the figures (all by default) to images/paper/ as .svg,
             .png (300 dpi) and .pdf (TrueType fonts embedded, pdf.fonttype
             42, no CreationDate, so a redraw is byte-identical), each with a small .json of the values it
             plots and the report row each value came from. Prints the
             figure width and the smallest text size (H2).
             --preview DIR also writes a grayscale copy of each .png there.
  check      re-read every plotted value from its source row and compare
             (H1). A value matches when it prints the same as the source
             at the report's precision (2 decimals; counts, flags and yes/no
             exactly), and the source row, rendered as eval/jsoncheck.py
             renders it, is a row of the markdown report and holds that
             printed value. Prints MATCH or the differing rows per figure.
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
  F6  top 50 mined subtrees                   eval/mine-2026-11-30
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
# section 27, "Review and the user's choice"), by primary rank.
F6_GROUPS = (
    ("S", "semicolon clause join", (2, 23)),
    ("Q", "\"every\" and \"no\" quantifiers", (11, 26, 27, 28)),
    ("P", "closing \"verb it.\" and \"its\" subject", (25, 42)),
    ("C", "stacked clauses", (3, 32, 39, 41, 50)),
)
F6_TOP = 50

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


def data_f1(reports):
    r, items = reports["llm"], []
    for key in TABLE1:
        t = llm_table(r, key)
        s = [src("llm", t, {"key": key}, {**lr_fields(), "flag": "flag"})]
        items.append(item(short(key), from_sources(reports, s), s))
    items.sort(key=lambda x: -x["plot"]["lr"])
    return {"figure": "F1", "items": items}


def data_f2(reports):
    items = []
    for group, table, key in F2_ROWS:
        hkey = F2_HELDOUT.get(key, key)
        s = [src("llm", table, {"key": key}, lr_fields("whole_")),
             src("llm", "Held-out LRs", {"key": hkey}, lr_fields("held_"))]
        items.append(item(short(hkey), from_sources(reports, s), s,
                          group=group))
    order = {"hand-written": 0, "mined": 1}
    items.sort(key=lambda x: (order[x["group"]], -x["plot"]["whole_lr"]))
    return {"figure": "F2", "items": items}


def data_f3(reports):
    items = []
    for row in reports["arxiv"].j["rows"]:
        if row["table"] != "Abstract against body":
            continue
        s = [src("arxiv", "Abstract against body", {"key": row["key"]}, {
            "abstract": "ratio_a.value", "abstract_lo": "ratio_a.lo",
            "abstract_hi": "ratio_a.hi", "body": "ratio_b.value",
            "body_lo": "ratio_b.lo", "body_hi": "ratio_b.hi",
            "inside": "inside", "n_abstract_pre": "n_a.pre",
            "n_abstract_post": "n_a.post"})]
        items.append(item(short(row["key"]), from_sources(reports, s), s))
    items.sort(key=lambda x: -x["plot"]["body"])
    return {"figure": "F3", "items": items}


ARXIV_ALL = {"construction": "Rates per text type: all, construction",
             "pattern": "Rates per text type: all, pattern"}


def data_f4(reports):
    items = []
    for key in TABLE1:
        t = llm_table(reports["llm"], key)
        s = [src("llm", t, {"key": key},
                 {**lr_fields(), "flag": "flag", "arxiv": "arxiv.ratio",
                  "arxiv_lo": "arxiv.lo", "arxiv_hi": "arxiv.hi"}),
             src("arxiv", ARXIV_ALL["pattern" if "|" in key
                                    else "construction"], {"key": key},
                 {"arxiv": "ratio", "arxiv_lo": "ratio_lo",
                  "arxiv_hi": "ratio_hi"})]
        v = from_sources(reports, s[:1])
        items.append(item(short(key), v, s))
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
    for rank in range(1, F6_TOP + 1):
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
        items.append(item(row["subtree"], from_sources(reports, s), s,
                          rank=rank, group=group_of(rank)))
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
    return 1 if fails else 0


# ---------------------------------------------------------------- draw

WIDTH = 3.5             # inches, one column
MIN_PT = 7
SANS = "DejaVu Sans"
MONO = "DejaVu Sans Mono"
COND = "Liberation Sans Narrow"   # F6 subtree strings: 7 pt, narrow, TrueType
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


MARK = {"": dict(marker="o", mfc="black", mec="black"),
        "precision": dict(marker="s", mfc="white", mec="black"),
        "vocabulary": dict(marker="^", mfc="white", mec="black")}
FLAG_TEXT = {"": "no flag", "precision": "precision flag",
             "vocabulary": "vocabulary flag"}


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
    m = dict(MARK[""])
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
            mew=0.8, **m)


def ylabels(ax, labels, family=MONO, fontsize=MIN_PT):
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, family=family, fontsize=fontsize)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0, pad=2)


def flag_legend(ax, flags, **kw):
    from matplotlib.lines import Line2D
    h = [Line2D([], [], linestyle="none", ms=3.6, mew=0.8, **MARK[f])
         for f in flags]
    return ax.legend(h, [FLAG_TEXT[f] for f in flags], handletextpad=0.2,
                     borderaxespad=0.2, **kw)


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
    fig, ax = plt.subplots(figsize=(WIDTH, 2.55), layout="constrained")
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(ax, p["lr"], i, p["lr_lo"], p["lr_hi"], **MARK[p["flag"]])
    ax.set_xscale("log")
    ax.set_xlim(0.05, 40)
    log_ticks(ax, "x", [0.1, 0.3, 1, 3, 10, 30])
    cut_lines(ax)
    ylabels(ax, [it["label"] for it in its])
    ax.set_xlabel("LR, LLM corpus over spec pool (95% CI)")
    flag_legend(ax, ["", "precision", "vocabulary"], loc="lower right")
    return fig


def draw_f2(plt, d):
    from matplotlib.lines import Line2D
    its = d["items"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.2), layout="constrained")
    off = 0.17
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(ax, p["whole_lr"], i - off, p["whole_lr_lo"],
               p["whole_lr_hi"])
        errbar(ax, p["held_lr"], i + off, p["held_lr_lo"], p["held_lr_hi"],
               marker="s", mfc="white", mec="black", ecolor=GRAY)
    ax.set_xscale("log")
    ax.set_xlim(0.45, 40)
    log_ticks(ax, "x", [1, 3, 10, 30])
    cut_lines(ax)
    ylabels(ax, [it["label"] for it in its])
    split = sum(1 for it in its if it["group"] == "hand-written")
    ax.axhline(split - 0.5, color=LIGHT, lw=0.6)
    for y, t in ((-0.4, "hand-written"), (split - 0.4, "mined")):
        ax.text(0.5, y, t, ha="left", va="top", fontsize=MIN_PT,
                style="italic")
    ax.set_xlabel("LR, LLM corpus over spec pool (95% CI)")
    h = [Line2D([], [], linestyle="none", ms=3.6, mew=0.8, **MARK[""]),
         Line2D([], [], linestyle="none", ms=3.6, mew=0.8,
                **MARK["precision"])]
    ax.legend(h, ["whole corpus", "held-out half"], loc="lower left",
              bbox_to_anchor=(0.0, 0), handletextpad=0.2,
              borderaxespad=0.2)
    return fig


def draw_f3(plt, d):
    from matplotlib.lines import Line2D
    its = d["items"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3), layout="constrained")
    off = 0.17
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(ax, p["abstract"], i - off, p["abstract_lo"],
               p["abstract_hi"], marker="s", mfc="white", mec="black",
               ecolor=GRAY)
        errbar(ax, p["body"], i + off, p["body_lo"], p["body_hi"])
    ax.set_xscale("log")
    ax.set_xlim(0.6, 4.5)
    log_ticks(ax, "x", [0.7, 1, 1.5, 2, 3, 4])
    ax.axvline(1, color=GRAY, lw=0.7, zorder=1)
    labels = [it["label"] + (" *" if not it["plot"]["inside"] else "")
              for it in its]
    ylabels(ax, labels)
    for t, it in zip(ax.get_yticklabels(), its):
        if not it["plot"]["inside"]:
            t.set_fontweight("bold")
    ax.set_xlabel("arXiv change, later over earlier rate (95% CI)")
    h = [Line2D([], [], linestyle="none", ms=3.6, mew=0.8,
                **MARK["precision"]),
         Line2D([], [], linestyle="none", ms=3.6, mew=0.8, **MARK[""])]
    ax.legend(h, ["abstracts", "bodies"], loc="lower right",
              handletextpad=0.2, borderaxespad=0.2)
    ax.text(0.99, 0.02 + 0.2, "* body outside\nabstract interval",
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=MIN_PT)
    return fig


# F4 label placement: offset in points (dx, dy) and alignment per label.
F4_LABEL = {
    "cc_negated_apposition": (-4, 3, "right", "bottom"),
    "zero_object_relative": (-4, 3, "right", "bottom"),
    "cc_parallel_sibling": (4, -2, "left", "top"),
    "OBJECT_RELATIVE": (-4, 1, "right", "bottom"),
    "CORRECTIVE_CONTRAST": (4, -3, "left", "top"),
    "BORROWED_RIGOUR": (-4, 3, "right", "bottom"),
    "af_rather_than": (-4, 3, "right", "bottom"),
    "TRICOLON": (4, -3, "left", "top"),
    "ALTERNATIVE_FRAMING": (4, 2, "left", "bottom"),
    "EMPHATIC_REFLEXIVE": (-4, -1, "right", "top"),
    "PARTICIPIAL_TAIL": (-4, 2, "right", "bottom"),
    "ABSTRACT_ADVERB": (4, 0, "left", "center"),
    "LLM_DICTION": (-4, -3, "right", "top"),
}


def draw_f4(plt, d):
    fig, ax = plt.subplots(figsize=(WIDTH, 3.3), layout="constrained")
    for it in d["items"]:
        p = it["plot"]
        x, y = p["arxiv"], p["lr"]
        ax.errorbar([x], [y], xerr=[[x - p["arxiv_lo"]],
                                    [p["arxiv_hi"] - x]],
                    yerr=[[y - p["lr_lo"]], [p["lr_hi"] - y]], fmt="none",
                    ecolor=LIGHT, elinewidth=0.7, capsize=0, zorder=2)
        ax.plot([x], [y], linestyle="none", ms=3.6, mew=0.8, zorder=3,
                **MARK[p["flag"]])
        dx, dy, ha, va = F4_LABEL.get(it["label"], (4, 0, "left", "center"))
        ax.annotate(it["label"], (x, y), xytext=(dx, dy),
                    textcoords="offset points", ha=ha, va=va,
                    family=MONO, fontsize=MIN_PT, zorder=4,
                    bbox=dict(boxstyle="square,pad=0.05", fc="white",
                              ec="none", alpha=0.85))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.38, 8)
    ax.set_ylim(0.05, 40)
    log_ticks(ax, "x", [0.5, 1, 2, 3, 5])
    log_ticks(ax, "y", [0.1, 0.3, 1, 3, 10, 30])
    ax.axhline(1, color=GRAY, lw=0.7, zorder=1)
    ax.axvline(1, color=GRAY, lw=0.7, zorder=1)
    ax.set_xlabel("arXiv change, later over earlier rate (95% CI)")
    ax.set_ylabel("LR, LLM corpus over spec pool (95% CI)")
    flag_legend(ax, ["", "precision", "vocabulary"], loc="lower right")
    return fig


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


def draw_f6(plt, d):
    its = d["items"]
    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(WIDTH, 6.9), sharey=True, layout="constrained",
        gridspec_kw={"width_ratios": [1.15, 1]})
    for i, it in enumerate(its):
        p = it["plot"]
        errbar(a1, p["held"], i, p["held_lo"], p["held_hi"], ms=2.8)
        if "arxiv" in p:
            errbar(a2, p["arxiv"], i, p["arxiv_lo"], p["arxiv_hi"], ms=2.8)
    a1.set_xscale("log")
    a1.set_xlim(0.6, 300)
    log_ticks(a1, "x", [1, 10, 100])
    a2.set_xscale("log")
    a2.set_xlim(0.18, 3.6)
    log_ticks(a2, "x", [0.3, 1, 3])
    for a in (a1, a2):
        a.axvline(1, color=GRAY, lw=0.7, zorder=1)
        for i, it in enumerate(its):
            if it["group"]:
                a.axhspan(i - 0.5, i + 0.5, color="0.9", lw=0, zorder=0)
    labels = [f"{it['group'] or ' '} {it['rank']:>2} {it['label']}"
              for it in its]
    ylabels(a1, labels, family=COND)
    a2.tick_params(axis="y", length=0)
    a1.set_xlabel("held-out ratio\n(95% CI)")
    a2.set_xlabel("arXiv change\n(95% CI)")
    a1.set_ylim(len(its) - 0.5, -0.5)
    from matplotlib.lines import Line2D
    fig.legend([Line2D([], [], ls="none")] * len(F6_GROUPS),
               [f"{t}  {name}" for t, name, _ in F6_GROUPS],
               loc="outside lower left", ncol=1, handlelength=0,
               handletextpad=0, labelspacing=0.2,
               title="shaded rows: groups chosen for detectors",
               title_fontsize=MIN_PT, alignment="left")
    return fig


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
        (OUT / f"{name}.json").write_text(
            json.dumps(d, indent=1) + "\n", encoding="utf-8")
        fig = DRAW[name](plt, d)
        fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})
        fig.savefig(OUT / f"{name}.png", dpi=300)
        fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
        fig.canvas.draw()
        over = overflow(fig)
        fig.canvas.draw()
        sizes = text_sizes(fig)
        small = [s for s in sizes if s[0] < MIN_PT]
        from PIL import Image
        im = Image.open(OUT / f"{name}.png")
        w_in = im.size[0] / 300
        print(f"{name}: {len(d['items'])} rows, width {w_in:.2f} in "
              f"(figure {fig.get_figwidth():.2f}), smallest text "
              f"{min(s for s, _ in sizes):g} pt"
              + (f", {len(small)} under {MIN_PT} pt: {small[:3]}"
                 if small else "")
              + (f", text outside the figure: {over[:3]}" if over else ""))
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
    def lrrow(table, key, lr, lo, hi, flag="", ax=(1.5, 1.2, 1.9)):
        c = key.split("|")[0]
        r = {"table": table, "key": key, "construction": c,
             "llm": {"n": 40, "rate": 0.5, "rate_lo": 0.4, "rate_hi": 0.6},
             "pool": {"n": 30, "rate": 0.1, "rate_lo": 0.08,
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
