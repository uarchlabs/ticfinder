#!/usr/bin/env python3
"""Check a JSON summary against its text report.

Usage: python3 eval/jsoncheck.py SUMMARY.json REPORT.md

Renders every JSON row in the report's cell format (2 decimals, intervals
as "v (lo to hi)") and compares the multiset of rendered rows with the
report's table rows. The setup, sample, words and sanity tables are
skipped. Also checks that no numeric field holds a string other than
"inf". Prints MATCH and exits 0 when the two agree, or prints up to 5
rows from each side and exits 1.

Handles the "arxiv-rates" (TF-004), "arxiv-bodies" (TF-005 pilot and
TF-008 full run), "spec-baseline" (TF-009), "llm-lr" (TF-012),
"density" (TF-019) and "mine" (TF-020) kinds,
and in any of them the TF-015 rows: the zero to `that` ratio, its ratio
of ratios, and the LR rows for object relatives and light verbs, and
the TF-021 held-out LR rows, which render the same way, and the
TF-022 held-out against whole-corpus rows. The
harvest summary has a different row shape and is not covered.
"""
import json
import sys
from collections import Counter


def f(x):
    if x is None:
        return "-"
    if x == "inf":
        return "inf"
    return f"{x:.2f}"


def ci(v, lo, hi):
    return f"{f(v)} ({f(lo)} to {f(hi)})"


def c(d):
    return ci(d["value"], d["lo"], d["hi"])


def key(r):
    return r["key"].replace("|", " / ")


SPEC_SOURCES = (("peps", "PEPs"), ("ietf", "IETF RFCs"),
                ("rust", "Rust RFCs"), ("riscv", "RISC-V"),
                ("opentitan", "OpenTitan"))


def rr(d):
    return ci(d["rate"], d["rate_lo"], d["rate_hi"])


def render_spec(r):
    """Rows of the "spec-baseline" kind (TF-009)."""
    t = r["table"]
    if t.startswith("Rates: "):
        cells = " | ".join(f"{r['sources'][s]['n']}, {rr(r['sources'][s])}"
                           for s, _ in SPEC_SOURCES)
        return (f"| `{key(r)}` | {r['n']} | {r['documents']} | "
                f"{rr(r['pool_words'])} | {rr(r['pool_equal'])} | {cells} |")
    if "first" in r:
        a, b = r["first"], r["second"]
        return (f"| `{key(r)}` | {a['n']} | {rr(a)} | {b['n']} | {rr(b)} | "
                f"{c(r['ratio'])} | {r['interval']} |")
    names = dict(SPEC_SOURCES)
    outs = ", ".join(names[s] for s in r["outside"]) or "none"
    return (f"| `{key(r)}` | {rr(r['pool_equal'])} | "
            + " | ".join(rr(r["sources"][s]) for s, _ in SPEC_SOURCES)
            + f" | {outs} |")


def ci3(d, k):
    if d.get(k) is None:
        return "-"
    return ci(d[k], d[k + "_lo"], d[k + "_hi"])


def render_llm(r, bands):
    """Rows of the "llm-lr" kind (TF-012)."""
    t, k = r["table"], key(r)
    if t == "Sanity reading":
        return f"| `{k}` | {f(r['lr'])} | {r['real']} / {r['read']} |"
    if t == "Proposed bands":
        cur = r["current"] + (f" ({r['current_note']})"
                              if r["current_note"] else "")
        return (f"| `{k}` | {cur} | {ci3(r, 'lr')} | "
                + " | ".join(r["bands"][b["set"]] for b in bands)
                + f" | {r['flag'] or '-'} |")
    a = r["arxiv"]
    ax = "-" if a["ratio"] is None else ci(a["ratio"], a["lo"], a["hi"])
    head = (f"| `{k}` | {r['llm']['n']} | {rr(r['llm'])} | "
            f"{r['pool']['n']} | {rr(r['pool'])} | ")
    if t == "Rows without an LR":
        return head + f"{ax} |"
    return (head + f"{ci3(r, 'lr')} | {r['interval']} | {ax} | "
            f"{f(r['lr_shrunk'])} | {f(r['w'])} | {r['author']['n']} | "
            f"{ci3(r, 'lr_author')} | {r['flag'] or '-'} |")


def zt(d):
    """A TF-015 ratio cell: "too few" when either side is under 20."""
    return "too few" if d is None else c(d)


def render_zt(r):
    """TF-015: the zero to `that` ratio of one corpus, or a ratio of two
    corpora's ratios."""
    if r["table"] == "Zero to that ratio":
        return (f"| {r['corpus']} | {r['zero_n']} | {r['that_n']} | "
                f"{zt(r['ratio'])} | {r['interval'] or '-'} |")
    return (f"| {r['first']} over {r['second']} | {zt(r['ratio'])} | "
            f"{r['interval'] or '-'} |")


def render_orc_llm(r):
    """TF-015: an LR row for object relatives and light verbs."""
    a = r["arxiv"]
    ax = "-" if a["ratio"] is None else ci(a["ratio"], a["lo"], a["hi"])
    lr = "too few" if r["lr"] is None else ci3(r, "lr")
    return (f"| `{key(r)}` | {r['llm']['n']} | {rr(r['llm'])} | "
            f"{r['pool']['n']} | {rr(r['pool'])} | {lr} | "
            f"{r['interval'] or '-'} | {ax} | {r['band_c'] or '-'} |")


def render_c6(r):
    """TF-022: a C6 pattern's held-out LR beside its whole-corpus LR."""
    h, w = r["heldout"], r["whole"]
    hl = "too few" if h["lr"] is None else ci(h["lr"], h["lr_lo"], h["lr_hi"])
    return (f"| `{key(r)}` | {h['llm_n']} | {h['pool_n']} | {hl} | "
            f"{w['llm_n']} | {w['pool_n']} | "
            f"{ci(w['lr'], w['lr_lo'], w['lr_hi'])} | {r['outcome']} | "
            f"{r['flag'] or '-'} |")


READINGS = ("primary", "p05", "window3", "all")


def render_density(r):
    """Rows of the "density" kind (TF-019)."""
    t = r["table"]

    def f3(x):
        return "-" if x is None else f"{x:.3f}"

    def three(s):
        return f"{s['rewritten']} / {s['deleted']} / {s['accepted']}"
    if t == "H2: any construction":
        return (f"| {r['label']} | {r['documents']} | {r['paragraphs']} | "
                + " | ".join(c(r["share"][x]) for x in READINGS) + " |")
    if t == "H2: per construction":
        return (f"| {r['group']} / `{r['construction']}` | {r['findings']} "
                f"| {f3(r['rate'])} | {c(r['primary'])} | {c(r['p05'])} | "
                f"{c(r['window3'])} | {c(r['primary_findings'])} | "
                f"{c(r['window3_findings'])} |")
    if t == "H1: prec* by density":
        d, n = r["dense"], r["not_dense"]
        return (f"| `{r['construction']}` | {r['reading']} | {three(d)} | "
                f"{f(d['prec'])} | {three(n)} | {f(n['prec'])} | "
                f"{c(r['diff_prec'])} | {r['verdict']} | {f(d['removed'])} "
                f"| {f(n['removed'])} | {c(r['diff_removed'])} |")
    if t == "H3: dense paragraphs, draft and final":
        a, b = r["draft"], r["final"]
        return (f"| {r['blog']} | {r['reading']} | {a['paragraphs']} | "
                f"{a['dense']} | {f(a['share'])} | {b['paragraphs']} | "
                f"{b['dense']} | {f(b['share'])} | "
                f"{'yes' if r['lower'] else 'no'} |")
    a, b = r["draft"], r["final"]
    return (f"| `{r['construction']}` | {f3(r['pool_rate'])} | {a['n']} | "
            f"{f3(a['rate'])} | {b['n']} | {f3(b['rate'])} | "
            f"{f(r['draft_over_pool'])} |")


def render_mine(r):
    """Rows of the "mine" kind (TF-020)."""
    t = r["table"]

    def code(s):
        s = s.replace("|", "\\|")
        return f"`` {s} ``" if "`" in s else f"`{s}`"

    def f3(x):
        return "-" if x is None else ("inf" if x == "inf" else f"{x:.3f}")

    def yn(b):
        return "yes" if b else "no"
    if t.startswith("Candidates"):
        rec = ", ".join(code(k) for k in r["recovers"]) or "-"
        return (f"| {r['rank']} | {code(r['subtree'])} | {r['llm_n']} "
                f"({r['llm_docs']}) | {r['pool_n']} | {f(r['ratio'])} | "
                f"{f(r['g2'])} | {c(r['heldout'])} | {yn(r['replicates'])} | "
                f"{f3(r['llm_rate'])} | {f3(r['author_rate'])} | "
                f"{yn(r['domain'])} | {rec} |")
    if t.startswith("H3"):
        a = r["arxiv"]
        return (f"| {r['rank']} | {code(r['subtree'])} | {a['pre_n']} | "
                f"{f3(a['pre_rate'])} | {a['post_n']} | {f3(a['post_rate'])}"
                f" | {c(a)} | {yn(r['rose'])} |")
    if t == "H1: best rank per pattern":
        return (f"| {code(r['pattern'])} | {r['findings']} | "
                + " | ".join("-" if r[x] is None else str(r[x])
                             for x in ("primary", "abstract")) + " |")
    return (f"| {r['hypothesis']} | {r['reading']} | {r['measure']} | "
            f"{r['result']} | {r['verdict']} |")


def render(kind, r, j=None):
    t = r["table"]
    if kind == "density":
        return render_density(r)
    if kind == "mine":
        return render_mine(r)
    if t.startswith("Zero to that ratio"):
        return render_zt(r)
    if t in ("Object relatives and light verbs: LRs",
             "Held-out LRs for the mined constructions",   # TF-021
             "Held-out LRs"):                              # TF-022
        return render_orc_llm(r)
    if t == "Held-out against whole-corpus LRs":           # TF-022
        return render_c6(r)
    if kind == "llm-lr":
        return render_llm(r, j["bands"])
    if kind == "spec-baseline":
        return render_spec(r)
    if kind == "arxiv-rates":
        a, b = r["pre"], r["post"]
        return (f"| `{key(r)}` | {a['n']} | {a['papers']} | "
                f"{ci(a['rate'], a['rate_lo'], a['rate_hi'])} | {b['n']} | "
                f"{b['papers']} | {ci(b['rate'], b['rate_lo'], b['rate_hi'])}"
                f" | {ci(r['ratio'], r['ratio_lo'], r['ratio_hi'])} | "
                f"{r['verdict']} |")
    if t == "EM_DASH per text type":
        a, b = r["pre"], r["post"]
        return (f"| {r['text_type']} | {a['n']} | "
                f"{ci(a['rate'], a['rate_lo'], a['rate_hi'])} | {b['n']} | "
                f"{ci(b['rate'], b['rate_lo'], b['rate_hi'])} | "
                f"{ci(r['ratio'], r['ratio_lo'], r['ratio_hi'])} | "
                f"{r['verdict']} |")
    if t == "Check against TF-004":
        x = r["tf004"]
        return (f"| `{key(r)}` | {ci(x['value'], x['lo'], x['hi'])} | "
                f"{r['n_pre']} / {r['n_post']} | {c(r['sample_ratio'])} | "
                f"{'yes' if r['sample_inside_tf004'] else 'no'} | "
                f"{'yes' if r['tf004_inside_sample'] else 'no'} |")
    if t == "ALTERNATIVE_FRAMING by pattern":
        return (f"| {r['text_type']} | `{r['pattern']}` | {r['pre']['n']} | "
                f"{r['post']['n']} | "
                f"{ci(r['ratio'], r['ratio_lo'], r['ratio_hi'])} | "
                f"{r['verdict']} |")
    if "text_type_b" in r:
        return (f"| `{key(r)}` | {r['n_a']['pre']} / {r['n_a']['post']} | "
                f"{c(r['ratio_a'])} | {r['n_b']['pre']} / {r['n_b']['post']}"
                f" | {c(r['ratio_b'])} | {c(r['ratio_of_ratios'])} | "
                f"{'yes' if r['inside'] else 'no'} |")
    a, b = r["pre"], r["post"]
    return (f"| `{key(r)}` | {a['n']} | "
            f"{ci(a['rate'], a['rate_lo'], a['rate_hi'])}"
            f" | {ci(a['mean'], a['mean_lo'], a['mean_hi'])} | {b['n']} | "
            f"{ci(b['rate'], b['rate_lo'], b['rate_hi'])} | "
            f"{ci(b['mean'], b['mean_lo'], b['mean_hi'])} | "
            f"{ci(r['ratio'], r['ratio_lo'], r['ratio_hi'])} | "
            f"{r['verdict']} |")


SKIP = ("## Setup", "## Sample and masking", "## Words per text type",
        "## Sanity measures")


def report_rows(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    out, skip = [], False
    for i, line in enumerate(lines):
        if line.startswith("## "):
            skip = line.startswith(SKIP)
        if skip or not line.startswith("|") or line.startswith("|---"):
            continue
        if i + 1 < len(lines) and lines[i + 1].startswith("|---"):
            continue            # header row
        out.append(line)
    return out


def walk(x):
    """Exit if a numeric field holds a string other than "inf"."""
    if isinstance(x, dict):
        for k, v in x.items():
            if (k in ("n", "papers", "rate", "ratio", "mean", "lr",
                      "lr_shrunk", "lr_author", "g2", "llm_rate",
                      "author_rate", "pre_rate", "post_rate")
                    and isinstance(v, str) and v != "inf"):
                sys.exit(f"string number {k}={v}")
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.split("\n\n")[1])
    j = json.load(open(sys.argv[1], encoding="utf-8"))
    R = Counter(render(j["kind"], r, j) for r in j["rows"])
    T = Counter(report_rows(sys.argv[2]))
    print(f"{sys.argv[1]}: {sum(R.values())} JSON rows, "
          f"{sum(T.values())} report rows")
    miss, extra = T - R, R - T
    for line in list(miss)[:5]:
        print("  in report only:", line)
    for line in list(extra)[:5]:
        print("  in JSON only:  ", line)
    walk(j)
    print("  MATCH" if not miss and not extra else "  DIFFER")
    sys.exit(0 if not miss and not extra else 1)


if __name__ == "__main__":
    main()
