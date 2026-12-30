"""Fill the write-up template with the tables and plots of a validation/solution campaign.

Usage (from experiments/thesis/):
    python3 <this> <run dir> <default-tolerance run dir> <template.tex> <out.tex>

The template holds <<NAME>> markers; every marker is replaced by a fragment built here
from the runs' metadata.txt, summary.csv, INFOSTEP and summary files (opm-common's
`summary` tool, through tools/compare_summary.py), and from the committed time-step lists.
The first run is the campaign (tight Newton tolerances); the second is its companion with
OPM's default Newton tolerances and everything else the same.
"""
import csv
import datetime
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "tools")
import compare_summary as cs  # noqa: E402

RUN, DEF, TEMPLATE, OUT = (Path(a) for a in sys.argv[1:5])
TS = Path("validation/solution/timesteps")
FREE = Path("../lab/results/validation/solution/20261218_151515")   # CPR's free steps: the first lists
PREV = Path("../lab/results/validation/solution/20261222_203617")   # the previous campaign: System-CPR with post_smooth 1
PREVDEF = Path("../lab/results/validation/solution_default_tol/20261223_200551")   # its companion
DECKS = ["norne", "msw1", "ml8s1", "x20"]
P, W = "_paroverilu0_amg_", "_gmres40_addwells_autodiag_ident"
CPR, CPRW = "cpr" + P + "gmres40", "cprw" + P + "gmres40"
WELLS = [("umfpack", "UMFPACK"), ("loopilu0m3", r"ILU0$\times$3"), ("loopilu0m10", r"ILU0$\times$10")]
SYS = {w: f"syscpr{P}{w}_gmres40_ps0" for w, _ in WELLS}
OLDSYS = {w: f"syscpr{P}{w}_gmres40" for w, _ in WELLS}    # in PREV and PREVDEF
SYSW = {w: f"syscpr{P}{w}{W}" for w, _ in WELLS}
CONFIGS = ([(CPR, "CPR")] + [(SYS[w], f"SysCPR {n}") for w, n in WELLS]
           + [(CPRW, "CPRW")] + [(SYSW[w], f"SysCPRW {n}") for w, n in WELLS])
PAIRS = ([(CPR, SYS[w], f"SysCPR {n} vs CPR") for w, n in WELLS]
         + [(CPRW, SYSW[w], f"SysCPRW {n} vs CPRW") for w, n in WELLS])
CROSS = [(CPRW, CPR, "CPR vs CPRW"), (SYSW["umfpack"], SYS["umfpack"], "SysCPR vs SysCPRW (UMFPACK)")]
SETTINGS = [(RUN, "tight", "Tight tolerances"), (DEF, "default", "Default tolerances")]
COLORS = ["s1", "s2", "s3"]                       # defined in the template
DASHES = ["solid", "dashed", "densely dotted"]
ULP = 100 * 2.0 ** -23                            # the largest float32 ulp of a value, relative, in %


def tex(v):
    if v == 0:
        return "0"
    m, e = f"{v:.1e}".split("e")
    return rf"${m}\cdot10^{{{int(e)}}}$"


def esc(s):
    return s.replace("_", r"\_")


def ulps(x, y):
    """How many float32 values apart two stored (non-negative) values are."""
    return abs(int(np.float32(x).view(np.int32)) - int(np.float32(y).view(np.int32)))


def run_dir(deck, config, root=RUN):
    return root / deck / f"{config}_cpu_r1"


def case(run):
    return next(run.glob("*.SMSPEC")).with_suffix("")


def accepted(run):
    rows = [line.split() for line in next(run.glob("*.INFOSTEP")).read_text().splitlines()[1:]]
    return [round(float(r[0]) + float(r[1]), 6) for r in rows if r and r[-1] == "1"]


def failed(run):
    rows = [line.split() for line in next(run.glob("*.INFOSTEP")).read_text().splitlines()[1:]]
    return sum(1 for r in rows if r and r[-1] == "0")


def listed(path):
    return [round(float(line.split()[0]), 6) for line in path.read_text().splitlines()
            if line.strip() and not line.startswith("-")]


_cum = {}


def cumulatives(deck, config, root=RUN):
    """{key: array over report steps} for TIME and the field and well cumulatives."""
    if (root, deck, config) not in _cum:
        p = case(run_dir(deck, config, root))
        keys = sorted(k for k in cs.vectors(p) if k[:1] in "FW" and k[1:4] in cs.CUMULATIVES)
        v = cs.summary(p, ["TIME"] + keys, report_only=True)
        # back to the stored float32 values: the tool's 9 digits identify them, and a
        # difference of two of them is then a whole number of ulps
        _cum[root, deck, config] = {k: a if k == "TIME" else a.astype(np.float32).astype(float)
                                    for k, a in v.items()}
    return _cum[root, deck, config]


def compare(deck, ref, c, root=RUN):
    """Final difference per field vector, largest final well difference, worst over all
    report steps (field and wells), and the per-report-step envelope; % of the field."""
    a, b = cumulatives(deck, ref, root), cumulatives(deck, c, root)
    keys = [k for k in a if k != "TIME" and k in b]
    env = np.zeros(len(a["TIME"]))
    field, wells = {}, 0.0
    for k in keys:
        f = a["F" + k[1:4]]
        if f[-1] == 0:
            continue
        with np.errstate(divide="ignore", invalid="ignore"):
            d = np.where(f > 0, 100 * np.abs(b[k] - a[k]) / f, 0.0)
        env = np.maximum(env, d)
        if k.startswith("F"):
            field[k] = d[-1]
        else:
            wells = max(wells, d[-1])
    return field, wells, env.max(), a["TIME"], env


_fpr = {}


def pressure(deck, ref, c, root=RUN):
    """Field pressure of c against ref at every report step: time, difference in % of the
    reference's pressure, difference in bar, ulps apart."""
    for x in (ref, c):
        if (root, deck, x) not in _fpr:
            v = cs.summary(case(run_dir(deck, x, root)), ["TIME", "FPR"], report_only=True)
            _fpr[root, deck, x] = v["TIME"], v["FPR"].astype(np.float32)
    (t, a), (_, b) = _fpr[root, deck, ref], _fpr[root, deck, c]
    d = np.abs(b.astype(float) - a.astype(float))
    return t, 100 * d / a.astype(float), d, np.array([ulps(x, y) for x, y in zip(a, b)])


def series(t, e):
    return " ".join(f"({x:g},{v:.4g})" if v > 0 else f"({x:g},nan)" for x, v in zip(t, e))


def metadata(root):
    meta = {}
    for line in (root / "metadata.txt").read_text().splitlines():
        if ":" in line and not line.startswith(("=", "-")):
            k, v = line.split(":", 1)
            meta.setdefault(k.strip(), v.strip())
    return meta


def wrap(opts, width=92):
    words, lines, cur = opts.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return "\n".join(lines + [cur])


frag = {}

# --- metadata of both runs ---------------------------------------------------------------
rows, by = {}, {}
for root, key, _ in SETTINGS:
    meta = metadata(root)
    X = "" if key == "tight" else "DEF"
    rows[key] = list(csv.DictReader((root / "summary.csv").open()))
    by.update({(key, r["deck"], r["config"]): r for r in rows[key]})
    frag[X + "RUNID"] = root.name
    frag[X + "RUNIDTT"] = esc(root.name)
    frag[X + "DATE"] = meta["date"][:16].replace("T", " ")
    for k in ["opm-common", "opm-grid", "opm-simulators", "opm-tests", "opm-syssolver"]:
        frag[X + "SHA_" + k.upper().replace("-", "_")] = esc(meta[k])
    start = datetime.datetime.fromisoformat(meta["date"]).timestamp()
    end = (root / "summary.csv").stat().st_mtime    # written when the last run ends
    frag[X + "WALL"] = f"{round((end - start) / 60)} minutes"
    frag[X + "FLOWOPTSV"] = wrap(meta["flow options"].replace(" (+ flow_opts() per case)", ""))
    frag[X + "NRUNS"] = str(len(rows[key]))
    frag[X + "NEXIT0"] = str(sum(r["exit"] == "0" for r in rows[key]))
    frag[X + "NFAILED"] = str(sum(failed(run_dir(r["deck"], r["config"], root)) for r in rows[key]))
    if key == "tight":
        frag["CPU"], frag["GPU"] = meta["cpu"], meta["gpu"]

# --- time-step lists ------------------------------------------------------------------
lists = {d: listed(TS / f"{d}.txt") for d in DECKS}
free = {d: accepted(FREE / d / f"{CPR}_cpu_r1") for d in DECKS}
lines = []
for d in DECKS:
    L, F = lists[d], free[d]
    dt = np.diff([0.0] + L)
    lines.append(f"{d} & {L[-1]:g} & {len(F)} & {len(L)} & {len(set(L) - set(F))} & "
                 f"{dt.min():.3g} & {dt.max():.3g} \\\\")
frag["STEPLISTS"] = "\n".join(lines)
panels = []
for i, d in enumerate(DECKS):
    L, F = lists[d], set(free[d])
    dt = np.diff([0.0] + L)
    old = " ".join(f"({t:g},{s:.6g})" for t, s in zip(L, dt) if t in F)
    new = " ".join(f"({t:g},{s:.6g})" for t, s in zip(L, dt) if t not in F)
    p = [rf"\nextgroupplot[title={{{d}}}{', ylabel={step length (d)}' if i % 2 == 0 else ''}"
         rf"{', xlabel={time (d)}' if i >= 2 else ''}]",
         rf"\addplot[only marks, mark=*, mark size=1.1pt, s1] coordinates {{{old}}};"]
    if new:
        p.append(rf"\addplot[only marks, mark=triangle*, mark size=2.2pt, s2] coordinates {{{new}}};")
    if i == 0:
        p[0] = p[0][:-1] + (", legend to name=stepsleg, legend columns=2, legend style={draw=none, "
                            "font=\\footnotesize, /tikz/every even column/.append style={column sep=10pt}}]")
        p.append(r"\legend{CPR's free steps, added by the union}")
    panels.append("\n".join(p))
frag["STEPPLOT"] = "\n".join(panels)

# --- per deck: runs, differences, plots ------------------------------------------------
allpairs = {"tight": [], "default": []}
overview, sections, repro, samesteps = [], [], [], {}
for d in DECKS:
    D = d.upper()
    nlist = len(lists[d])

    # runs: both settings side by side; a run that left the list is marked
    off = []
    out = []
    for c, name in CONFIGS:
        if c == CPRW:
            out.append(r"\midrule")
        cells = [name]
        for root, key, _ in SETTINGS:
            r = by[key, d, c]
            run = run_dir(d, c, root)
            mark = ""
            if accepted(run) != lists[d]:
                mark = r"$^\dagger$"
                off.append(f"{name} ({key}): {len(accepted(run))} steps, {failed(run)} failed")
            cells += [f"{r['newton']}{mark}", r["linear"], f"{float(r['linear_solve_s']):.0f}",
                      f"{float(r['simulation_s']):.0f}"]
        out.append(" & ".join(cells) + r" \\")
    for root, key, _ in SETTINGS:
        samesteps[key, d] = all(accepted(run_dir(d, c, root)) == lists[d] for c, _ in CONFIGS)
    runsnote = ("All 16 runs took exactly the " + str(nlist) + " listed steps." if not off else
                r"$^\dagger$ Not on the list: " + "; ".join(off) + ".")

    # differences: one block per setting
    fvec = [k for k in ["FOPT", "FWPT", "FGPT", "FWIT", "FGIT"]
            if cumulatives(d, CPR).get(k) is not None and cumulatives(d, CPR)[k][-1] > 0]
    ncol = len(fvec) + 4
    diff, env, best = [], {}, {}
    for root, key, label in SETTINGS:
        if diff:
            diff.append(r"\midrule")
        diff.append(rf"\multicolumn{{{ncol}}}{{l}}{{\textbf{{{label}}} (run \texttt{{{esc(root.name)}}})}} \\")
        for ref, c, name in PAIRS + CROSS:
            field, wells, worst, t, e = compare(d, ref, c, root)
            cross = (ref, c, name) in CROSS
            env[key, name if cross else c] = (t, e)
            if not cross:
                fin = max(list(field.values()) + [wells])
                allpairs[key].append(fin)
                g = "sys" if ref == CPR else "sysw"
                b = best.get((key, g), (0.0, 0.0))
                best[key, g] = (max(b[0], fin), max(b[1], worst))
            cells = [tex(field[k]) for k in fvec] + [tex(wells), tex(worst),
                                                         tex(pressure(d, ref, c, root)[1].max())]
            diff.append(" & ".join([rf"\quad\emph{{{name.replace(' (UMFPACK)', '')}}}" if cross else rf"\quad {name}"] + cells) + r" \\")
    head = " & ".join(["Comparison"] + fvec + ["Wells", "Worst", "FPR"]) + r" \\"

    # figure: one row per setting
    groups = [("System-CPR vs CPR", [(SYS[w], n) for w, n in WELLS]),
              ("System-CPRW vs CPRW", [(SYSW[w], n) for w, n in WELLS]),
              ("Cross comparisons", [(n, n) for _, _, n in CROSS])]
    plot = []
    for i, (root, key, label) in enumerate(SETTINGS):
        for j, (title, members) in enumerate(groups):
            opts = [f"title={{{title}}}"] if i == 0 else []
            if j == 0:
                opts.append(rf"ylabel={{\textbf{{{key}}}: difference (\%)}}")
            if i == len(SETTINGS) - 1:
                opts.append("xlabel={time (d)}")
            plot.append(r"\nextgroupplot[" + ", ".join(opts) + "]")
            for k, (mkey, mlabel) in enumerate(members):
                t, e = env[key, mkey]
                plot.append(rf"\addplot[{COLORS[k]}, {DASHES[k]}, thick] coordinates {{{series(t, e)}}};")
                if i == 0:  # the legend once, in the top row
                    plot.append(rf"\addlegendentry{{{mlabel.replace('SysCPR vs SysCPRW (UMFPACK)', 'SysCPR vs SysCPRW')}}}")
            plot.append(rf"\addplot[gray, dashed, thin, forget plot] coordinates {{({t[0]:g},1e-3) ({t[-1]:g},1e-3)}};")
            plot.append(rf"\addplot[gray, dotted, thin, forget plot] coordinates {{({t[0]:g},{ULP:.4g}) ({t[-1]:g},{ULP:.4g})}};")

    overview.append(f"{d} & {nlist} & "
                    + " & ".join(f"{tex(best[key, g][0])} ({tex(best[key, g][1])})"
                                 for key in ("tight", "default") for g in ("sys", "sysw"))
                    + r" \\")

    # equal curves (tight), reproduction of the previous campaign
    def same_env(keys):
        return all(np.array_equal(env["tight", keys[0]][1], env["tight", k][1]) for k in keys[1:])
    eq_sys, eq_sysw = same_env([SYS[w] for w, _ in WELLS]), same_env([SYSW[w] for w, _ in WELLS])
    cols = lambda run: [l.split()[:2] + l.split()[8:] for l in next(run.glob("*.INFOSTEP")).read_text().splitlines()[1:]]
    for root, old in ((RUN, PREV), (DEF, PREVDEF)):
        for c, _ in CONFIGS:
            if c in SYS.values():     # changed since: see the post_smooth table
                continue
            ra, rb = run_dir(d, c, root), run_dir(d, c, old)
            pa, pb = case(ra), case(rb)
            keys = sorted((cs.vectors(pa) & cs.vectors(pb)) - {"TCPU"})
            x, y = cs.summary(pa, keys, False), cs.summary(pb, keys, False)
            repro.append(all(np.array_equal(x[k], y[k]) for k in keys) and cols(ra) == cols(rb))
    notes = []
    if eq_sys:
        notes.append("the three well solves of System-CPR give the same differences to CPR at every report step")
    if eq_sysw:
        notes.append("the three well solves of System-CPRW give the same differences to CPRW at every report step")
    note = ("With the tight tolerances, " + " and ".join(notes) + ".") if notes else ""
    nw = len({k.split(":", 1)[1] for k in cumulatives(d, CPR) if ":" in k})
    ymax = max(1e-2, 10.0 ** np.ceil(np.log10(max(e.max() for _, e in env.values()))))
    tfin = max(best["tight", "sys"][0], best["tight", "sysw"][0])
    dfin = max(best["default", "sys"][0], best["default", "sysw"][0])
    sections.append(rf"""\subsection{{{d}}}\label{{sec:{d}}}

{d}: {nlist} pinned steps to {lists[d][-1]:g}\,d, {nw} wells. Largest final difference of a pair:
{tex(tfin)}\,\% with the tight tolerances, {tex(dfin)}\,\% with the default ones. {note}

\begin{{table}}[!htbp]
\centering\footnotesize
\caption{{{d}: the runs, with the tight tolerances (the campaign) and with the default tolerances
(the companion run). {runsnote}}}\label{{tab:runs-{d}}}
\begin{{tabular}}{{lrrrrrrrr}}
\toprule
 & \multicolumn{{4}}{{c}}{{Tight tolerances}} & \multicolumn{{4}}{{c}}{{Default tolerances}} \\
\cmidrule(lr){{2-5}}\cmidrule(lr){{6-9}}
Configuration & Newton & Linear & Lin.\ s. (s) & Sim.\ (s) & Newton & Linear & Lin.\ s. (s) & Sim.\ (s) \\
\midrule
{chr(10).join(out)}
\bottomrule
\end{{tabular}}
\end{{table}}

\begin{{table}}[!htbp]
\centering\footnotesize
\caption{{{d}: final difference per quantity, largest final well difference and worst over all
report steps, \% of the field cumulative; FPR: largest relative difference of the field pressure
over all report steps, \%. First with the tight tolerances (the campaign, the pass
criterion), then with the default tolerances (the companion run). SysCPR vs SysCPRW: both with
UMFPACK.}}\label{{tab:diff-{d}}}
\setlength{{\tabcolsep}}{{2pt}}
\begin{{tabular}}{{l{'r' * (ncol - 1)}}}
\toprule
{head}
\midrule
{chr(10).join(diff)}
\bottomrule
\end{{tabular}}
\end{{table}}

\begin{{figure}}[!htbp]
\centering
\begin{{tikzpicture}}
\begin{{groupplot}}[group style={{group size=3 by 2, horizontal sep=0.6cm, vertical sep=1.4cm,
  y descriptions at=edge left}}, diffplot, ymode=log, xmax={t[-1]:g}, ymax={ymax:g}]
{chr(10).join(plot)}
\end{{groupplot}}
\end{{tikzpicture}}
\caption{{{d}: largest difference over the field and well cumulatives at every report step, \% of
the field cumulative. Top row: tight tolerances (the campaign); bottom row: default tolerances (the
companion run). Dashed: threshold; dotted: the largest ulp of a field cumulative.}}\label{{fig:{d}}}
\end{{figure}}
\FloatBarrier
""")

for key, X in (("tight", ""), ("default", "DEF")):
    frag[X + "MAXPAIR"] = tex(max(allpairs[key]))
    frag[X + "MINPAIR"] = tex(min(allpairs[key]))
    frag[X + "SAME"] = ("in each deck all 8 runs took exactly the steps of the committed list"
                        if all(samesteps[key, d] for d in DECKS) else
                        "not all runs took the steps of the committed list ("
                        + ", ".join(d for d in DECKS if not samesteps[key, d]) + ")")
frag["NDEFOVER"] = str(sum(v > 1e-3 for v in allpairs["default"]))


def worst_detail(deck, ref, c, root):
    """(difference %, key, time, difference, field cumulative) where the pair differs most."""
    a, b = cumulatives(deck, ref, root), cumulatives(deck, c, root)
    out = (0.0,)
    for k in a:
        if k == "TIME" or k not in b or a["F" + k[1:4]][-1] == 0:
            continue
        f = a["F" + k[1:4]]
        with np.errstate(divide="ignore", invalid="ignore"):
            d = np.where(f > 0, 100 * np.abs(b[k] - a[k]) / f, 0.0)
        i = int(d.argmax())
        if d[i] > out[0]:
            out = (d[i], k, a["TIME"][i], abs(b[k][i] - a[k][i]), f[i], f[-1])
    return out


def largest_final(deck, ref, c, root=RUN):
    """(difference %, key, ulps apart, value, field cumulative) of the largest final difference."""
    a, b = cumulatives(deck, ref, root), cumulatives(deck, c, root)
    out = (-1.0,)
    for k in a:
        if k == "TIME" or k not in b or a["F" + k[1:4]][-1] == 0:
            continue
        f = a["F" + k[1:4]][-1]
        d = 100 * abs(b[k][-1] - a[k][-1]) / f
        if d > out[0]:
            out = (d, k, ulps(a[k][-1], b[k][-1]), a[k][-1], f)
    return out


# where the campaign's largest final difference of each pair comes from, in ulps
QUANTITY = {"OPT": "oil production", "WPT": "water production", "GPT": "gas production",
            "WIT": "water injection", "GIT": "gas injection"}
ulprows, ulpcount, wellex = [], set(), None
for d in DECKS:
    for ref, group, label in ((CPR, SYS, "SysCPR vs CPR"), (CPRW, SYSW, "SysCPRW vs CPRW")):
        v, k, u, x, f = max(largest_final(d, ref, group[w]) for w, _ in WELLS)
        ulpcount.add(u)
        ulprows.append(rf"{d} & {label} & {tex(v)} & \texttt{{{esc(k)}}} & {u} & {x / f:.2f} \\")
        if k.startswith("W") and u == 1 and (wellex is None or v < wellex[0]):
            wellex = (v, k, x, f, d, label)
frag["ULPTABLE"] = "\n".join(ulprows)
assert ulpcount == {1}, "the template says one ulp for every pair"
lo, hi = min(ulpcount), max(ulpcount)
frag["ULPSPAN"] = str(lo) if lo == hi else f"{lo} or {hi}" if hi == lo + 1 else f"{lo} to {hi}"
v, k, x, f, d, label = wellex
sp = float(np.spacing(np.float32(x)))
frag["ULPEX"] = (rf"On {d}, well \texttt{{{esc(k.split(':', 1)[1])}}} has {100 * x / f:.0f}\,\% of the field's "
                 rf"{QUANTITY[k[1:4]]} ({tex(x)} of {tex(f)}\,Sm$^3$ at the end); one ulp of it is "
                 rf"{sp:g}\,Sm$^3$, {tex(100 * sp / f)}\,\% of the field. That is the largest final "
                 rf"difference of both {d} pairs with the tight tolerances")

v, k, t, dv, f, fend, dk = max((worst_detail(d, ref, c, DEF) + (d,) for d in DECKS for ref, c, _ in PAIRS),
                               key=lambda x: x[0])
frag["WORSTEX"] = (rf"with the default tolerances on {dk}, {tex(v)}\,\% for \texttt{{{esc(k)}}} at "
                   rf"{t:g}\,d, a difference of {tex(dv)}\,Sm$^3$ of a field cumulative of {tex(f)}\,Sm$^3$ "
                   rf"({tex(fend)}\,Sm$^3$ at the end)")
frag["OVERVIEW"] = "\n".join(overview)
frag["DECKSECTIONS"] = "\n".join(sections)
frag["REPRO"] = ((f"The {len(repro)} runs of CPR, CPRW and System-CPRW (both tolerances) reproduce those of 22 and "
                  "23 December: every summary vector except the CPU time (\\texttt{TCPU}) is identical at "
                  "every time step, and so are the time steps and the iteration counts of the "
                  "\\texttt{INFOSTEP} files.") if all(repro) else
                 f"{repro.count(False)} of the {len(repro)} runs of CPR, CPRW and System-CPRW do not reproduce "
                 "those of 22 and 23 December exactly.")

# field pressure: per deck and pair, the well solve that differs most; and over time, the
# largest difference over the three well solves
prows, pmax, pulps, pzero = [], {"tight": [], "default": []}, {"tight": [], "default": []}, []
pplot, pworst = [], (0.0,)
for i, d in enumerate(DECKS):
    if prows:
        prows.append(r"\midrule")
    p = [rf"\nextgroupplot[title={{{d}}}, xmax={lists[d][-1]:g}"
         rf"{r', ylabel={difference (\%)}' if i % 2 == 0 else ''}{', xlabel={time (d)}' if i >= 2 else ''}"
         + (", legend to name=fprleg, legend columns=2, legend style={draw=none, font=\\footnotesize, "
            "/tikz/every even column/.append style={column sep=10pt}}" if i == 0 else "") + "]"]
    for n, (ref, group, label) in enumerate(((CPR, SYS, "SysCPR vs CPR"), (CPRW, SYSW, "SysCPRW vs CPRW"))):
        cells = [d if n == 0 else "", label]
        for root, key, _ in SETTINGS:
            res = [pressure(d, ref, group[w], root) for w, _ in WELLS]
            pmax[key] += [r[1].max() for r in res]
            pulps[key] += [int(r[3].max()) for r in res]
            t, e, b, u = max(res, key=lambda r: r[1].max())
            cells += [tex(e.max()), tex(b.max()), str(u.max()), f"{(u > 0).sum()} of {len(u)}"]
            if key == "tight" and u.max() == 0:
                pzero.append(f"{label} on {d}")
            if key == "default":
                pworst = max(pworst, (e.max(), d, label, t[e.argmax()], b[e.argmax()]))
            style = "only marks, mark=" + ("*" if n == 0 else "triangle*") + ", mark size=1.3pt" \
                if key == "tight" else DASHES[n] + ", thick"
            p.append(rf"\addplot[{COLORS[n]}, {style}] coordinates "
                     rf"{{{series(t, np.max([r[1] for r in res], axis=0))}}};")
            if i == 0:
                p.append(rf"\addlegendentry{{{label}, {key}}}")
        prows.append(" & ".join(cells) + r" \\")
    for y, s in ((1e-3, "dashed"), (ULP, "dotted")):
        p.append(rf"\addplot[gray, {s}, thin, forget plot] coordinates {{(0,{y:.4g}) ({lists[d][-1]:g},{y:.4g})}};")
    pplot.append("\n".join(p))
assert max(pulps["tight"]) == 1, "the template says at most one ulp"
frag["FPRTABLE"], frag["FPRPLOT"] = "\n".join(prows), "\n".join(pplot)
frag["FPRMAX"], frag["DEFFPRMAX"] = tex(max(pmax["tight"])), tex(max(pmax["default"]))
frag["FPRZERO"] = " and ".join(pzero)
frag["NDEFFPROVER"] = str(sum(v > 1e-3 for v in pmax["default"]))
v, d, label, t, b = pworst
frag["FPRWORSTEX"] = rf"{tex(v)}\,\% ({b:.3f}\,bar), {label} on {d} at {t:g}\,d"

# iterations of the full-space configurations relative to their Schur-reduced counterpart:
# the table for the exact well solve, the largest differences also over all well solves
def iterations(key, d, ref, c, m):
    a, b = int(by[key, d, ref][m]), int(by[key, d, c][m])
    return 100 * (b - a) / a, a, b


itrows = []
for d in DECKS:
    if itrows:
        itrows.append(r"\midrule")
    for n, (ref, group, label) in enumerate(((CPR, SYS, "SysCPR vs CPR"), (CPRW, SYSW, "SysCPRW vs CPRW"))):
        cells = [d if n == 0 else "", label]
        for key in ("tight", "default"):
            for m in ("newton", "linear"):
                v, a, b = iterations(key, d, ref, group["umfpack"], m)
                cells += [str(a), str(b), f"${v:+.1f}$"]
        itrows.append(" & ".join(cells) + r" \\")
frag["ITERTABLE"] = "\n".join(itrows)
for key, X in (("tight", ""), ("default", "DEF")):
    for m in ("newton", "linear"):
        for solves, Y in ((["umfpack"], ""), ([w for w, _ in WELLS], "ALL")):
            v, a, b, d, name = max((iterations(key, d, ref, group[w], m) + (d, name)
                                    for d in DECKS for w in solves
                                    for ref, group, name in ((CPR, SYS, "System-CPR"), (CPRW, SYSW, "System-CPRW"))),
                                   key=lambda x: abs(x[0]))
            frag[f"{X}{m.upper()}MAX{Y}"] = f"{abs(v):.1f}"
            frag[f"{X}{m.upper()}MAXAT{Y}"] = f"{name} on {d}, {a} to {b}"

# System-CPR with and without the CPR post-smoother (UMFPACK well solve), against CPR
psrows = []
for root, old, key, label in ((RUN, PREV, "tight", "tight"), (DEF, PREVDEF, "default", "default")):
    oldrows = {(r["deck"], r["config"]): r for r in csv.DictReader((old / "summary.csv").open())}
    if psrows:
        psrows.append(r"\midrule")
    for d in DECKS:
        r0, r1, r2 = by[key, d, CPR], oldrows[d, OLDSYS["umfpack"]], by[key, d, SYS["umfpack"]]
        lin = [int(r["linear"]) for r in (r0, r1, r2)]
        psrows.append(f"{label} & {d} & " + " & ".join(f"{r['newton']} & {l}" for r, l in zip((r0, r1, r2), lin))
                      + "".join(f" & ${100 * (l - lin[0]) / lin[0]:+.1f}$" for l in lin[1:]) + r" \\")
frag["PSTABLE"] = "\n".join(psrows)

text = TEMPLATE.read_text()
missing = sorted(set(re.findall(r"<<([A-Z0-9_]+)>>", text)) - set(frag))
if missing:
    sys.exit(f"no fragment for {missing}")
OUT.write_text(re.sub(r"<<([A-Z0-9_]+)>>", lambda m: frag[m.group(1)], text))
print(f"wrote {OUT}; tight pairs {frag['MINPAIR']} .. {frag['MAXPAIR']}, {frag['SAME']}; "
      f"default pairs {frag['DEFMINPAIR']} .. {frag['DEFMAXPAIR']} ({frag['NDEFOVER']} of 24 above 0.001%), "
      f"{frag['DEFSAME']}; FPR at most {frag['FPRMAX']} and {frag['DEFFPRMAX']} "
      f"({frag['NDEFFPROVER']} of 24 above 0.001%); runs {frag['NEXIT0']}/{frag['NRUNS']} and {frag['DEFNEXIT0']}/{frag['DEFNRUNS']} "
      f"exit 0, failed steps {frag['NFAILED']} and {frag['DEFNFAILED']}")
