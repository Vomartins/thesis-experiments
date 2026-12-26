#!/usr/bin/env python3
"""Tables of the Dec 2026 campaign as a LaTeX document.

Usage:
    python3 campaign_report.py
    cd ../../../claude-docs && pdflatex benchmarks-december-26.tex   # twice, for the refs

Reads the summary.csv, metadata.txt, convergence.tsv and summary files of the
run directories listed in RUNS, and writes claude-docs/benchmarks-december-26.tex.
For a later campaign, change RUNS (and the output name).
"""

import csv
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/lab"
RES = EXP / "results"
sys.path.insert(0, str(EXP / "tools"))
import compare_summary as cs  # noqa: E402
import summarize  # noqa: E402

RUNS = {
    "cpu_gpu": RES / "validation/cpu_gpu/20261206_194918",
    "cpu_gpu_hypre": RES / "validation/cpu_gpu_hypre/20261206_201731",
    "well_solve": RES / "validation/well_solve/20261208_031502",
    "solution": RES / "validation/solution/20261208_033802",
    "outer": RES / "benchmark/outer_solver/20261206_205306",
    "coarse_partial": RES / "benchmark/coarse_solver/20261207_050105",
    "coarse": RES / "benchmark/coarse_solver/20261208_022506",
    "coarse_x20": RES / "benchmark/coarse_solver/20261208_211006",
    "coarse_amgfix": RES / "benchmark/coarse_solver/20261211_234244",
    "well": RES / "benchmark/well_solver/20261208_002218",
    "well_x20": RES / "benchmark/well_solver/20261209_004109",
    "convergence": RES / "benchmark/convergence/20261208_031412",
    "fishbone_x20": RES / "benchmark/fishbone_x20/20261212_014030",
}

INT = {"exit", "rep", "timesteps", "timesteps_wasted", "linearizations", "linearizations_wasted",
       "newton", "newton_wasted", "linear", "linear_wasted"}


def load(run):
    rows = []
    for r in csv.DictReader(open(run / "summary.csv")):
        for k, v in r.items():
            if k in ("deck", "config", "acc"):
                continue
            r[k] = None if v == "" else (int(v) if k in INT else float(v))
        rows.append(r)
    return rows


def meta(run):
    m = {}
    for line in open(run / "metadata.txt"):
        if ":" in line:
            k, v = line.split(":", 1)
            m[k.strip()] = v.split("#")[0].strip()
    return m


# ---------------------------------------------------------------- names

COARSE = {"amg": "Dune AMG", "hypre": "Hypre", "ilu0": "ILU0"}
WELL = {"umfpack": "UMFPACK", "cr": "cyclic red.", "p2ioilu0": "ILU0 (1 appl.)",
        "loopilu0m3": "ILU0, 3 sweeps", "loopilu0m10": "ILU0, 10 sweeps",
        "loopilu0m20": "ILU0, 20 sweeps", "bicgstabilu0": "BiCGStab+ILU0", "-": "--"}
OUTER = {"gmres": "GMRES", "fgmres": "FGMRES", "bicgstab": "BiCGStab"}
DECK_ORDER = ["spe1", "nowells", "shutall", "msw1", "msw3d", "ml8s2", "norne", "norne2b", "x20",
              "x20ml8bhp_1m", "x20ml8s2", "x20ml8s1"]


def parse(cfg):
    p = cfg.split("_")
    if p[0] == "syscpr":
        sm, coarse, well, outer, flags = p[1], p[2], p[3], p[4], p[5:]
    else:
        sm, coarse, outer, flags = p[1], p[2], p[3], p[4:]
        well = "-"
    name = outer.rstrip("0123456789")
    return {"prec": p[0], "smoother": sm, "coarse": coarse, "well": well,
            "outer": f"{OUTER[name]}({outer[len(name):]})", "flags": flags}


def tt(s):
    return r"\texttt{" + s.replace("_", r"\_") + "}"


def prec_label(d):
    return "CPRW" if d["prec"] == "cprw" else "SysCPR"


def flags_label(flags):
    return ", ".join(f.replace("_", r"\_") for f in flags) if flags else "--"


def deck_key(d):
    return DECK_ORDER.index(d) if d in DECK_ORDER else 99


def n(v, w=None):
    if v is None:
        return "--"
    s = f"{v:,}".replace(",", r"\,")
    return f"{s} ({w})" if w else s


def f(v, d=1):
    return "--" if v is None else f"{v:.{d}f}"


def pct(v, d=1):
    return "--" if v is None else f"{v:.{d}f}"


# ---------------------------------------------------------------- tables

def table(caption, label, colspec, header, body, size=r"\small", note=None):
    out = [r"\begin{table}[htbp]", r"\centering", size,
           r"\caption{" + caption + "}", r"\label{" + label + "}",
           r"\begin{tabular}{" + colspec + "}", r"\toprule", header + r" \\", r"\midrule"]
    out += body
    out += [r"\bottomrule", r"\end{tabular}"]
    if note:
        out += [r"\par\smallskip\footnotesize\raggedright " + note]
    out += [r"\end{table}", ""]
    return "\n".join(out)


def longtable(caption, label, colspec, header, body, size=r"\small"):
    ncol = len([c for c in colspec if c in "lrcp"])
    out = [r"{" + size, r"\begin{longtable}{" + colspec + "}",
           r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\toprule", header + r" \\",
           r"\midrule", r"\endfirsthead", r"\toprule", header + r" \\", r"\midrule", r"\endhead",
           r"\midrule\multicolumn{" + str(ncol) + r"}{r}{\footnotesize continued}\\", r"\endfoot",
           r"\bottomrule", r"\endlastfoot"]
    out += body
    out += [r"\end{longtable}}", ""]
    return "\n".join(out)


def group(rows, key=lambda r: (r["deck"], r["config"], r["acc"])):
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    return g


def med(rs, k):
    vals = [r[k] for r in rs if r[k] is not None]
    return st.median(vals) if vals else None


def bench_body(rows, axes, with_spread=False):
    """Rows grouped by deck (midrule between decks); median over repeats."""
    g = group([r for r in rows if r["exit"] == 0])
    body = []
    decks = sorted({k[0] for k in g}, key=deck_key)
    for i, deck in enumerate(decks):
        keys = sorted((k for k in g if k[0] == deck), key=lambda k: axes_sort(k[1], k[2]))
        best = {acc: min(med(g[k], "simulation_s") for k in keys if k[2] == acc)
                for acc in {k[2] for k in keys}}
        if i:
            body.append(r"\midrule")
        for j, k in enumerate(keys):
            rs = g[k]
            d = parse(k[1])
            sim = med(rs, "simulation_s")
            simtxt = f(sim)
            if sim == best[k[2]]:
                simtxt = r"\textbf{" + simtxt + "}"
            cells = [deck if j == 0 else ""] + [ax(d) for ax in axes] + [k[2].upper(),
                     n(int(med(rs, "newton")), int(med(rs, "newton_wasted") or 0)),
                     n(int(med(rs, "linear")), int(med(rs, "linear_wasted") or 0)),
                     f(med(rs, "linear_solve_s")), simtxt, f(med(rs, "ms_per_linear_it"), 2)]
            if with_spread:
                sims = [r["simulation_s"] for r in rs]
                cells.append(pct(100 * (max(sims) - min(sims)) / sim))
            body.append(" & ".join(cells) + r" \\")
    return body


OUTER_ORDER = ["GMRES", "FGMRES", "BiCGStab"]
WELL_ORDER = list(WELL)
COARSE_ORDER = ["ilu0", "amg", "hypre"]


def axes_sort(cfg, acc):
    d = parse(cfg)
    return (d["prec"] != "cprw", COARSE_ORDER.index(d["coarse"]), WELL_ORDER.index(d["well"]),
            OUTER_ORDER.index(d["outer"].split("(")[0]), d["flags"], acc)


BENCH_HDR = r"Newton (w.) & Linear (w.) & LS [s] & Sim. [s] & ms/it"


def sec_outer():
    run = RUNS["outer"]
    rows = load(run)
    failed = group([r for r in rows if r["exit"] != 0], key=lambda r: (r["config"], r["acc"]))
    nfail = sum(len(v) for v in failed.values())
    ok = len(rows) - nfail
    axes = [prec_label, lambda d: WELL[d["well"]], lambda d: d["outer"]]
    body = bench_body(rows, axes, with_spread=True)
    failtxt = ", ".join(sorted({tt(c) + " (" + a.upper() + ")" for c, a in failed}))
    # CPU timing spread and GPU iteration spread
    g = group([r for r in rows if r["exit"] == 0])
    cpu_spread = sorted(100 * (max(x["simulation_s"] for x in v) - min(x["simulation_s"] for x in v))
                        / med(v, "simulation_s") for k, v in g.items() if k[2] == "cpu")
    p90 = cpu_spread[int(0.9 * (len(cpu_spread) - 1))]
    gpu_body = []
    for k in sorted((k for k in g if k[2] == "gpu"), key=lambda k: (deck_key(k[0]), axes_sort(k[1], k[2]))):
        v = sorted(g[k], key=lambda r: r["rep"])
        d = parse(k[1])
        lin = [r["linear"] for r in v]
        new = [r["newton"] for r in v]
        sims = [r["simulation_s"] for r in v]
        gpu_body.append(" & ".join([
            k[0], WELL[d["well"]], d["outer"],
            " / ".join(str(x) for x in new), " / ".join(str(x) for x in lin),
            pct(100 * (max(lin) - min(lin)) / min(lin)),
            pct(100 * (max(sims) - min(sims)) / st.median(sims))]) + r" \\")
    ncpu = len([k for k in g if k[2] == "cpu"])
    cpu_same = all(len({(r["newton"], r["linear"]) for r in v}) == 1 for k, v in g.items() if k[2] == "cpu")
    ngpu = len([k for k in g if k[2] == "gpu"])
    gpu_var = len([k for k, v in g.items() if k[2] == "gpu" and len({r["linear"] for r in v}) > 1])
    return "\n".join([
        r"\section{Benchmark: outer solver}\label{sec:outer}",
        info(run, "benchmark/outer_solver"),
        r"Which outer Krylov solver should wrap System CPR, combined with an exact (UMFPACK), a fixed "
        r"inexact (3 ILU0 sweeps) or a variable (BiCGStab+ILU0) well solve. Smoother DILU, coarse "
        r"solve Hypre on the accelerator's device, tol 0.005, maxiter = restart = 40. Baseline: CPRW "
        r"(OPM default, CPU only) with the same outer solver.",
        "",
        rf"This is the only benchmark of the campaign with the full scope: 3 interleaved repeats and "
        rf"all four decks, x20 included. {ok} runs are valid. The other {nfail} runs are combinations "
        r"that flow rejects at setup (exit 1): a Krylov well solve under a non-flexible outer solver, "
        r"and FGMRES on the GPU (no GPU operator version of \texttt{flexgmres}). They are now "
        r"skipped by \texttt{experiment.conf}: " + failtxt + ".",
        "",
        r"Table~\ref{tab:outer} gives medians over the 3 repeats. "
        r"For BiCGStab one iteration applies the preconditioner twice, so ms/it is not comparable "
        r"between BiCGStab and the GMRES variants.",
        "",
        longtable(r"Outer solver, median of 3 repeats. Spread = (max $-$ min)/median of the "
                  r"simulation time, in \%. Fastest simulation time per deck and accelerator in bold.",
                  "tab:outer", "llllrrrrrrr",
                  r"Deck & Prec. & Well solve & Outer & Acc. & " + BENCH_HDR + r" & Spr.\,\%",
                  body, size=r"\scriptsize"),
        r"\paragraph{Repeat variability.} "
        rf"On the CPU all {ncpu} valid cases gave {'identical' if cpu_same else 'different'} Newton "
        rf"and linear iteration counts in the 3 repeats; their simulation-time spread has median "
        rf"{st.median(cpu_spread):.2f}\,\% and 90th percentile {p90:.2f}\,\%. "
        rf"On the GPU, {gpu_var} of the {ngpu} cases changed their iteration counts between "
        r"repeats (Table~\ref{tab:gpurep}): GPU Hypre (BoomerAMG with PMIS coarsening) is not "
        r"deterministic.",
        "",
        table(r"GPU cases of the outer-solver benchmark: iteration counts of repeats 1/2/3. "
              r"Lin.\ spread = (max $-$ min)/min of the linear iterations; time spread as in "
              r"Table~\ref{tab:outer}.", "tab:gpurep", "lllllrr",
              r"Deck & Well solve & Outer & Newton r1/r2/r3 & Linear r1/r2/r3 & Lin.\,\% & Time\,\%",
              gpu_body, size=r"\footnotesize"),
    ])


def info(run, name):
    m = meta(run)
    return (r"\noindent{\footnotesize Run \path{" + name + "/" + run.name + r"}, "
            + m["date"][:16].replace("T", " ") + r"; opm-simulators \texttt{"
            + m["opm-simulators"] + r"}, opm-syssolver \texttt{" + m["opm-syssolver"]
            + r"}; repeats/jobs " + m["repeats / jobs"] + r".}" + "\n")


def sec_coarse():
    run = RUNS["coarse"]
    # The Dune AMG rows were rerun after the AMG reuse fix (12 Dec); they replace the stale ones.
    key = lambda r: (r["deck"], r["config"], r["acc"])
    fix = load(RUNS["coarse_amgfix"])
    redone = {key(r) for r in fix}
    old = load(run) + load(RUNS["coarse_x20"])
    rows = [r for r in old if key(r) not in redone] + fix
    axes = [prec_label, lambda d: COARSE[d["coarse"]], lambda d: flags_label(d["flags"])]
    body = bench_body(rows, axes)

    stale = {key(r): r for r in old if key(r) in redone}
    sbody = []
    for i, deck in enumerate(sorted({r["deck"] for r in fix}, key=deck_key)):
        if i:
            sbody.append(r"\midrule")
        rs = sorted((r for r in fix if r["deck"] == deck and r["config"].startswith("syscpr")),
                    key=lambda r: axes_sort(r["config"], r["acc"]))
        for j, r in enumerate(rs):
            o = stale[key(r)]
            sbody.append(" & ".join([deck if j == 0 else "", flags_label(parse(r["config"])["flags"]),
                                     n(o["linear"]), n(r["linear"]),
                                     f(o["simulation_s"]), f(r["simulation_s"])]) + r" \\")
    fm = meta(RUNS["coarse_amgfix"])

    # partial Dec 7 run, repeat 1 only (killed during x20 ilu0)
    part = summarize.collect(RUNS["coarse_partial"])
    gp = group(part, key=lambda r: (r["config"], r["acc"]))
    decks = ["msw1", "ml8s2", "norne"]
    pbody = []
    for (cfg, acc) in sorted(gp, key=lambda k: axes_sort(*k)):
        d = parse(cfg)
        by = {r["deck"]: r for r in gp[(cfg, acc)]}
        cells = [prec_label(d), COARSE[d["coarse"]], flags_label(d["flags"]), acc.upper()]
        for dk in decks:
            r = by.get(dk)
            cells.append(f(r.get("simulation_s")) if r and r.get("exit") == 0 else "--")
        x = by.get("x20")
        cells.append("killed" if x and x.get("exit") != 0 else "--")
        pbody.append(" & ".join(cells) + r" \\")
    ratio = {}
    for dk in decks:
        il = next(r for r in part if r["deck"] == dk and r["config"] == "syscpr_dilu_ilu0_umfpack_gmres40" and r["acc"] == "cpu")
        am = next(r for r in part if r["deck"] == dk and r["config"] == "syscpr_dilu_amg_umfpack_gmres40" and r["acc"] == "cpu")
        ratio[dk] = il["simulation_s"] / am["simulation_s"]
    return "\n".join([
        r"\section{Benchmark: coarse solver}\label{sec:coarse}",
        info(run, "benchmark/coarse_solver"),
        r"Coarse (pressure) solve inside System CPR: Dune AMG (CPU only), with \texttt{ps0} "
        r"(post\_smooth = 0) and with the wells added to the pressure matrix by row sum "
        r"(\texttt{addwells\_rowsum}), and Hypre BoomerAMG on CPU and GPU. Smoother DILU, UMFPACK "
        r"well solve, GMRES(40), tol 0.005. Baseline: CPRW (ParOverILU0 + Dune AMG).",
        "",
        r"Campaign scope (time budget): 1 repeat, no ILU0 coarse solve. x20 ran separately "
        r"after the campaign (\path{" + RUNS["coarse_x20"].name + r"}, same code and "
        r"configurations). CPU runs are deterministic and their timing spread is small "
        r"(Section~\ref{sec:outer}); a single GPU run carries the GPU Hypre noise.",
        "",
        r"\paragraph{Dune AMG rerun after the AMG reuse fix (12 Dec).} The system solver ignored "
        r"\path{--cpr-reuse-setup}: while the well structure did not change, it only updated the "
        r"preconditioner in place, and Dune AMG keeps its aggregation on update, so the "
        r"aggregation of the first linear system was used for the whole run. Classic CPRW "
        r"rebuilds its solver every 30 linear solves. Found by Elyes Ahmed for the System-CPRW "
        r"paper (\path{experiments/stress_case}); fixed on \path{pr/system-cpr-reuse-setup}. "
        r"Hypre was not affected (it reruns its setup on every update). All Dune AMG rows of "
        r"Table~\ref{tab:coarse}, and the CPRW baseline, come from the rerun \path{"
        + RUNS["coarse_amgfix"].name + r"} (opm-simulators \texttt{" + fm["opm-simulators"]
        + r"}, 1 repeat); Table~\ref{tab:coarsestale} compares them with the stale runs. "
        r"The fix matters most on x20 (24--32\,\% fewer linear iterations, 18--26\,\% less "
        r"simulation time); on msw1, ml8s2 and norne the changes are smaller and go both ways "
        r"($-$14 to +4\,\% linear iterations, $-$10 to +7\,\% simulation time). CPRW keeps "
        r"its iteration counts (its code is unchanged).",
        "",
        table(r"Coarse solver, 1 repeat. Fastest simulation time per deck and accelerator in bold.",
              "tab:coarse", "lllllrrrrr",
              r"Deck & Prec. & Coarse & Flags & Acc. & " + BENCH_HDR, body, size=r"\scriptsize"),
        table(r"System CPR with Dune AMG before (stale aggregation, " + tt(RUNS["coarse"].name)
              + ", " + tt(RUNS["coarse_x20"].name) + r") and after the AMG reuse fix ("
              + tt(RUNS["coarse_amgfix"].name) + r"). CPU, 1 repeat.",
              "tab:coarsestale", "llrrrr",
              r"Deck & Flags & Linear, stale & Linear, fixed & Sim. stale [s] & Sim. fixed [s]",
              sbody, size=r"\footnotesize"),
        r"\paragraph{First attempt with ILU0 (7 Dec).} The first coarse-solver run "
        r"(\path{" + RUNS["coarse_partial"].name + r"}, 3 repeats, ILU0 coarse solve and x20 "
        r"included) was stopped after 18\,h in repeat~1: the ILU0 coarse solve on x20 "
        r"(281\,080 cells) had completed 2 of 12 report steps with about 8\,560 time-step chops. "
        r"Table~\ref{tab:coarsepartial} gives what repeat~1 completed. On the CPU, the ILU0 coarse "
        rf"solve was {ratio['msw1']:.1f}$\times$, {ratio['ml8s2']:.1f}$\times$ and "
        rf"{ratio['norne']:.1f}$\times$ slower than Dune AMG on msw1, ml8s2 and norne. These "
        r"numbers are not used elsewhere; they are the reason ILU0 was dropped from this benchmark.",
        "",
        table(r"Partial coarse-solver run of 7 Dec (repeat 1 only): simulation time in seconds.",
              "tab:coarsepartial", "llllrrrr",
              r"Prec. & Coarse & Flags & Acc. & msw1 & ml8s2 & norne & x20", pbody,
              size=r"\footnotesize"),
    ])


def sec_well():
    run = RUNS["well"]
    rows = load(run) + load(RUNS["well_x20"])
    axes = [lambda d: WELL[d["well"]], lambda d: flags_label(d["flags"])]
    body = bench_body(rows, axes)
    return "\n".join([
        r"\section{Benchmark: well solver}\label{sec:wellbench}",
        info(run, "benchmark/well_solver"),
        r"Cost of the well solve inside System CPR: UMFPACK, block cyclic reduction (GPU only), "
        r"one ILU0 application (\texttt{p2ioilu0}), 3/10/20 ILU0 sweeps, merged vs per-well, "
        r"stage~0 (leading well solve) on/off. Smoother DILU, coarse solve Hypre, GMRES(40), "
        r"tol 0.005.",
        "",
        r"Campaign scope: 1 repeat. x20 ran separately after the campaign (\path{"
        + RUNS["well_x20"].name + r"}, same code and configurations). Not run: cyclic reduction on the CPU, per-well with a "
        r"device well solve on the GPU. ml8s2 has branched (fishbone) wells: ILU0 is not exact "
        r"there, and cyclic reduction falls back to host UMFPACK.",
        "",
        longtable(r"Well solver, 1 repeat. Fastest simulation time per deck and accelerator in bold.",
                  "tab:wellbench", "llllrrrrr",
                  r"Deck & Well solve & Flags & Acc. & " + BENCH_HDR, body, size=r"\scriptsize"),
    ])


FISH_DECK = {"x20ml8bhp_1m": r"bhp\_1m", "x20ml8s2": "s2", "x20ml8s1": "s1"}


def fish_label(d, acc):
    if d["prec"] == "cprw":
        label = "CPRW" + (" BiCGStab(40)" if d["outer"].startswith("BiCGStab") else "")
    else:
        label = " ".join(["SysCPR", {"amg": "AMG"}.get(d["coarse"], COARSE[d["coarse"]])]
                         + [x.replace("_", r"\_") for x in d["flags"]])
    return f"{label} ({acc.upper()})"


def sec_fishbone():
    run = RUNS["fishbone_x20"]
    rows = load(run)
    body = []
    for i, deck in enumerate(sorted({r["deck"] for r in rows}, key=deck_key)):
        if i:
            body.append(r"\midrule")
        rs = sorted((r for r in rows if r["deck"] == deck), key=lambda r: axes_sort(r["config"], r["acc"]))
        best = min(r["simulation_s"] for r in rs)
        for j, r in enumerate(rs):
            d = parse(r["config"])
            prt = next((run / deck / f"{r['config']}_{r['acc']}_r{r['rep']}").glob("*.PRT"))
            cuts = prt.read_text(errors="replace").lower().count("chopp")
            sim = f(r["simulation_s"])
            if r["simulation_s"] == best:
                sim = r"\textbf{" + sim + "}"
            body.append(" & ".join([
                FISH_DECK[deck] if j == 0 else "", fish_label(d, r["acc"]), str(r["timesteps"]), str(cuts),
                n(r["newton"], r["newton_wasted"]), n(r["linear"], r["linear_wasted"]),
                f(r["linear_setup_s"]), f(r["linear_solve_s"]), sim,
                f(r["ms_per_linear_it"], 2)]) + r" \\")
    return "\n".join([
        r"\section{Benchmark: x20 fishbone decks}\label{sec:fishbone}",
        info(run, "benchmark/fishbone_x20"),
        r"The stress decks of the System-CPRW paper (\path{experiments/stress_case}): SECTOR01X20 "
        r"(281\,080 cells) with 8 fishbone multilateral MSW producers (32 branches). "
        r"\texttt{x20ml8bhp\_1m}: all producers on BHP from the start, 1 month; "
        r"\texttt{x20ml8s2}, \texttt{x20ml8s1}: rate to BHP, 24 months, 2 and 1 cells per "
        r"segment. Same decks as the paper apart from include paths. System CPR with Hypre on the "
        r"GPU (with and without \texttt{ps0}), System CPR with Dune AMG and the CPRW pressure stage "
        r"on the CPU (close to the paper's \texttt{system\_cprw\_noid}), and CPRW with GMRES(40) "
        r"and BiCGStab(40). Smoother DILU, UMFPACK well solve (the wells are branched, so ILU0 is "
        r"not exact and cyclic reduction falls back to UMFPACK), tol 0.005. Built with the AMG "
        r"reuse fix. 1 repeat.",
        "",
        r"\begin{itemize}",
        r"\item GPU System CPR against CPRW BiCGStab(40), the fastest CPU method: $-$14\,\% "
        r"(x20ml8s1, \texttt{ps0}) to +5--9\,\% (x20ml8s2, x20ml8bhp\_1m). No consistent win, "
        r"unlike on x20 (Section~\ref{sec:coarse}), and the better GPU variant depends on the deck.",
        r"\item The GPU linear setup takes 1.4--1.9$\times$ CPRW's: Hypre redoes its setup on every "
        r"linear solve, while CPRW reuses its AMG for 30 solves. The solve times are close.",
        r"\item CPRW BiCGStab(40) is 9--20\,\% faster than CPRW GMRES(40) on these decks, the "
        r"opposite of x20 (Table~\ref{tab:coarse}).",
        r"\item CPU System CPR (\texttt{addwells\_rowsum}) needs 11--14\,\% fewer linear "
        r"iterations than CPRW GMRES on the 24-month decks with similar cuts, but costs 91--97 "
        r"against 59--62\,ms per iteration, so it is 20--39\,\% slower.",
        r"\item The paper's CPRW configuration differs from \texttt{cprw\_paroverilu0\_amg\_bicgstab40} "
        r"only in maxiter (20 vs 40). In the paper, CPRW on x20ml8s2 took 332 steps with 62 cuts "
        r"(Newton 1988, linear 7806); with maxiter 40, 219 steps with 11 cuts (1833, 6640). On "
        r"x20ml8bhp\_1m the cuts drop from 7 to 3. Times are not comparable (different machine).",
        r"\end{itemize}",
        "",
        table(r"x20 fishbone decks (x20ml8bhp\_1m, x20ml8s2, x20ml8s1), 1 repeat. GMRES(40) unless marked BiCGStab(40); AMG: Dune AMG. Cuts: time-step chops; Setup: linear setup time. "
              r"Fastest simulation time per deck (any accelerator) in bold.",
              "tab:fishbone", "llrrrrrrrr",
              r"Deck & Configuration & Steps & Cuts & Newton (w.) & "
              r"Linear (w.) & Setup & LS [s] & Sim. [s] & ms/it", body,
              size=r"\scriptsize\setlength{\tabcolsep}{2.5pt}"),
    ])


def sec_convergence():
    run = RUNS["convergence"]
    rows = {(r["deck"], r["config"]): r for r in load(run)}
    body = []
    for i, deck in enumerate(sorted({k[0] for k in rows}, key=deck_key)):
        if i:
            body.append(r"\midrule")
        keys = sorted((k for k in rows if k[0] == deck), key=lambda k: axes_sort(k[1], "cpu"))
        for j, k in enumerate(keys):
            d = parse(k[1])
            tsv = run / deck / f"{k[1]}_cpu_r1" / "convergence.tsv"
            last = {}
            for r in csv.DictReader(open(tsv), delimiter="\t"):
                last[int(r["linear_system_id"])] = (int(r["k"]), float(r["normalized_defect"]))
            its = [kk for kk, _ in last.values() if kk > 0]
            rates = [nd ** (1.0 / kk) for kk, nd in last.values() if kk > 0 and nd > 0]
            hit = sum(1 for kk, nd in last.values() if kk >= 100 and nd > 1e-6)
            r = rows[k]
            body.append(" & ".join([
                deck if j == 0 else "", prec_label(d), WELL[d["well"]], d["outer"],
                n(r["newton"], r["newton_wasted"]), n(r["linear"], r["linear_wasted"]),
                str(len(last)), f(st.mean(its)), str(max(its)), str(hit),
                f"{math.exp(st.mean(math.log(x) for x in rates)):.3f}"]) + r" \\")
    return "\n".join([
        r"\section{Benchmark: convergence}\label{sec:convergence}",
        info(run, "benchmark/convergence"),
        r"Residual history of every linear solve, at a tight tolerance (1e-6) and "
        r"maxiter = restart = 100 so that the rate is visible. Smoother DILU, coarse solve Hypre "
        r"(CPU). Exact (UMFPACK), fixed inexact (3 ILU0 sweeps) and variable (BiCGStab+ILU0, "
        r"under FGMRES) well solves; baseline CPRW. The runs were made 4 at a time, so their "
        r"timings are not reported.",
        "",
        r"The rate $\bar\rho$ is the geometric mean over all linear solves of "
        r"$(\|r_k\|/\|r_0\|)^{1/k}$, with $k$ the iterations of that solve "
        r"(from \texttt{convergence.tsv}, written by \texttt{tools/convergence.py}). "
        r"The old experiment2 reference values for msw3d were $\rho(E) = 0.2075$ and "
        r"$\|E\| = 0.3792$, computed from dumped matrices that this stack does not regenerate.",
        "",
        table(r"Convergence, tol 1e-6, 1 repeat, CPU. Solves: number of linear solves; "
              r"mean/max: iterations per solve; $\geq$100: solves that stopped at maxiter "
              r"without reaching the tolerance.", "tab:convergence", "llllrrrrrrr",
              r"Deck & Prec. & Well solve & Outer & Newton (w.) & Linear (w.) & Solves & Mean & "
              r"Max & $\geq$100 & $\bar\rho$", body, size=r"\scriptsize"),
    ])


# ---------------------------------------------------------------- validations

def spread(rs):
    """Iteration spread of runs that must agree, as summarize.py --compare
    computes it: max/min - 1 of the Newton and of the linear iterations, in %."""
    def one(field):
        vals = [r[field] for r in rs]
        if min(vals) == 0:
            return 0.0 if max(vals) == 0 else float("inf")
        return 100.0 * (max(vals) / min(vals) - 1.0)
    return max(one("newton"), one("linear"))


def verdict(rows, by, tol, decks=None):
    """Pass/fail exactly as run.sh decides it: every run exits 0 and
    summarize.compare finds no group above the tolerance."""
    ok = all(r["exit"] == 0 for r in rows) and not summarize.compare(rows, by, tol, decks)
    return r"\textbf{pass}" if ok else r"\textbf{fail}"


def sec_cpu_gpu():
    run = RUNS["cpu_gpu"]
    g = group(load(run))
    rows = load(run)
    tol = 5
    body = []
    worst = 0.0
    for i, deck in enumerate(sorted({k[0] for k in g}, key=deck_key)):
        if i:
            body.append(r"\midrule")
        cfgs = sorted({k[1] for k in g if k[0] == deck}, key=lambda c: parse(c)["flags"])
        for j, cfg in enumerate(cfgs):
            c, gp = g[(deck, cfg, "cpu")][0], g[(deck, cfg, "gpu")][0]
            sp = spread([c, gp])
            worst = max(worst, sp)
            body.append(" & ".join([deck if j == 0 else "", flags_label(parse(cfg)["flags"]),
                                    str(c["timesteps"]), str(gp["timesteps"]),
                                    n(c["newton"]), n(gp["newton"]), n(c["linear"]), n(gp["linear"]),
                                    pct(sp, 2)]) + r" \\")
    return "\n".join([
        r"\section{Validation: CPU vs GPU}\label{sec:cpugpu}",
        info(run, "validation/cpu_gpu"),
        r"The same configuration must give the same time steps, Newton and linear iterations on "
        r"CPU and GPU. Configuration \texttt{syscpr\_dilu\_ilu0\_umfpack\_gmres40}: the coarse "
        r"solve is ILU0 because it is the only one that is the same algorithm on both "
        r"accelerators (Dune AMG has no GPU path, and Hypre builds different hierarchies on host "
        r"and device; see Section~\ref{sec:cpugpuhypre}). Variants: merged (default), per-well, "
        r"stage~0. Pass criterion: exit 0, and Newton and linear iterations of CPU and GPU within "
        r"5\,\% (\texttt{COMPARE\_TOL}). Rounding differs between the backends: up to 4.6\,\% "
        r"on the small SPE1 decks (shutall), at most 0.01\,\% on msw1 and norne.",
        "",
        table(rf"CPU vs GPU with an ILU0 coarse solve. $\Delta$ = max/min $-$ 1 of the Newton "
              rf"and of the linear iterations, in \%. Largest $\Delta$ {worst:.2f}\,\%: "
              + verdict(rows, "acc", tol) + ".",
              "tab:cpugpu", "llrrrrrrr",
              r"Deck & Flags & \multicolumn{2}{c}{Time steps} & \multicolumn{2}{c}{Newton} & "
              r"\multicolumn{2}{c}{Linear} & $\Delta$\,\% \\ "
              r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8} & & CPU & GPU & CPU & GPU & CPU & GPU &",
              body, size=r"\footnotesize"),
    ])


def sec_cpu_gpu_hypre():
    run = RUNS["cpu_gpu_hypre"]
    g = group(load(run))
    body = []
    worst = 0.0
    for deck in sorted({k[0] for k in g}, key=deck_key):
        cfg = next(k[1] for k in g if k[0] == deck)
        c, gp = g[(deck, cfg, "cpu")][0], g[(deck, cfg, "gpu")][0]
        dn = spread([{"newton": c["newton"], "linear": 1}, {"newton": gp["newton"], "linear": 1}])
        dl = spread([{"newton": 1, "linear": c["linear"]}, {"newton": 1, "linear": gp["linear"]}])
        worst = max(worst, dn, dl)
        body.append(" & ".join([deck, n(c["newton"]), n(gp["newton"]), pct(dn, 2),
                                n(c["linear"]), n(gp["linear"]), pct(dl, 2)]) + r" \\")
    return "\n".join([
        r"\section{Validation: CPU vs GPU with Hypre}\label{sec:cpugpuhypre}",
        info(run, "validation/cpu_gpu_hypre"),
        r"Hypre builds its AMG hierarchy differently on host and device (PMIS coarsening with a "
        r"random number generator), so the counts cannot be identical; this checks that they are "
        r"close. Configuration \texttt{syscpr\_dilu\_hypre\_umfpack\_gmres40}. Pass criterion: "
        r"exit 0 and Newton and linear iterations within 10\,\% (the Nov 2026 difference on norne "
        r"was 6\,\%).",
        "",
        table(rf"CPU vs GPU with Hypre. $\Delta$ = max/min $-$ 1, in \%. Largest $\Delta$ "
              rf"{worst:.2f}\,\%: " + verdict(load(run), "acc", 10) + ".",
              "tab:cpugpuhypre", "lrrrrrr",
              r"Deck & Newton CPU & Newton GPU & $\Delta$\,\% & Linear CPU & Linear GPU & $\Delta$\,\%",
              body, size=r"\footnotesize"),
    ])


def sec_well_solve():
    run = RUNS["well_solve"]
    g = group(load(run))
    ref = "syscpr_dilu_hypre_umfpack_gmres40"
    compared = ["spe1", "nowells", "msw1", "norne"]
    body = []
    worst = 0.0
    for i, deck in enumerate(sorted({k[0] for k in g}, key=deck_key)):
        if i:
            body.append(r"\midrule")
        cfgs = sorted({k[1] for k in g if k[0] == deck}, key=lambda c: axes_sort(c, "cpu"))
        for j, cfg in enumerate(cfgs):
            d = parse(cfg)
            cells = [deck + ("" if deck in compared else "$^*$") if j == 0 else "",
                     WELL[d["well"]], flags_label(d["flags"])]
            for acc in ("cpu", "gpu"):
                rs = g.get((deck, cfg, acc))
                if not rs:
                    cells += ["--", "--", "--"]
                    continue
                r, rr = rs[0], g[(deck, ref, acc)][0]
                dv = max(100 * abs(r[x] - rr[x]) / rr[x] for x in ("newton", "linear"))
                if deck in compared:
                    worst = max(worst, dv)
                cells += [n(r["newton"]), n(r["linear"]), pct(dv)]
            body.append(" & ".join(cells) + r" \\")
    group_worst = max(spread([g[k][0] for k in g if k[0] == deck and k[2] == acc])
                      for deck in compared for acc in ("cpu", "gpu"))
    return "\n".join([
        r"\section{Validation: well solve}\label{sec:wellsolve}",
        info(run, "validation/well_solve"),
        r"All well-solve variants must give the same outer iterations: merged vs per-well, and "
        r"UMFPACK vs one ILU0 application vs 3 ILU0 sweeps vs cyclic reduction (GPU). Smoother "
        r"DILU, coarse solve Hypre, GMRES(40), tol 0.005. The comparison is within one "
        r"accelerator. Not run: cyclic reduction on the CPU, per-well with a device well solve "
        r"on the GPU. Pass criterion: exit 0 on every deck, and on spe1, nowells, msw1 and norne "
        r"Newton and linear iterations within 5\,\% of merged UMFPACK on the same accelerator.",
        "",
        r"shutall ($^*$) is run for robustness only. All its wells are shut, a linear solve takes "
        r"about 3 iterations, and rounding differences change single iterations: in the earlier "
        r"run \texttt{20261206\_202322} merged vs per-well UMFPACK differed by 4.3\,\% (CPU) and "
        r"3.5\,\% (GPU), diverging at $t = 11.6$\,d with 11 vs 12 linear iterations. GPU Hypre is "
        r"not deterministic either (Section~\ref{sec:outer}); its 1--3\,\% repeat spread with "
        r"GMRES is inside the 5\,\% tolerance.",
        "",
        table(rf"Well-solve validation. $\Delta$: largest difference of Newton and linear "
              rf"iterations to merged UMFPACK on the same accelerator, in \%. Criterion: the spread "
              rf"max/min $-$ 1 over all variants of a deck and accelerator, largest on the compared "
              rf"decks {group_worst:.1f}\,\%: " + verdict(load(run), "config", 5, compared) + ".",
              "tab:wellsolve", "lllrrrrrr",
              r"Deck & Well solve & Flags & \multicolumn{3}{c}{CPU} & \multicolumn{3}{c}{GPU} \\ "
              r"\cmidrule(lr){4-6}\cmidrule(lr){7-9} & & & Newton & Linear & $\Delta$\,\% & Newton & "
              r"Linear & $\Delta$\,\%",
              body, size=r"\footnotesize"),
    ])


def sec_solution():
    run = RUNS["solution"]
    rows = load(run)
    itbody = []
    for i, deck in enumerate(sorted({r["deck"] for r in rows}, key=deck_key)):
        if i:
            itbody.append(r"\midrule")
        rs = sorted((r for r in rows if r["deck"] == deck), key=lambda r: axes_sort(r["config"], "cpu"))
        for j, r in enumerate(rs):
            d = parse(r["config"])
            itbody.append(" & ".join([deck if j == 0 else "", prec_label(d), WELL[d["well"]],
                                      str(r["exit"]), str(r["timesteps"]), n(r["newton"]),
                                      n(r["linear"])]) + r" \\")
    body = []
    worst = 0.0
    for i, deck_dir in enumerate(sorted((p for p in run.iterdir() if p.is_dir()), key=lambda p: deck_key(p.name))):
        runs = {p.name[:-len("_cpu_r1")]: p for p in sorted(deck_dir.glob("*_cpu_r1"))}
        cases = {c: next(p.glob("*.SMSPEC")).with_suffix("") for c, p in runs.items()}
        ref = next(c for c in cases if c.startswith("cprw"))
        avail = set.intersection(*(cs.vectors(p) for p in cases.values()))
        wells = sorted({v.split(":", 1)[1] for v in avail if v.startswith("WOPT:")})
        fk = [f"F{q}" for q in cs.CUMULATIVES if f"F{q}" in avail]
        wk = [f"W{q}:{w}" for q in cs.CUMULATIVES for w in wells if f"W{q}:{w}" in avail]
        cum = {c: cs.summary(p, ["TIME"] + fk + wk, report_only=True) for c, p in cases.items()}
        if i:
            body.append(r"\midrule")
        first = True
        for c in sorted(cum, key=lambda c: axes_sort(c, "cpu")):
            if c == ref:
                continue
            d = parse(c)
            cells = [deck_dir.name if first else "", WELL[d["well"]]]
            first = False
            for q in ["OPT", "WPT", "GPT", "WIT", "GIT"]:
                k = "F" + q
                if k not in cum[ref] or cum[ref][k][-1] == 0:
                    cells.append("--")
                    continue
                field = cum[ref][k]
                dd = [100 * abs(a - b) / fl if fl > 0 else 0 for a, b, fl in zip(cum[c][k], field, field)]
                worst = max(worst, dd[-1])
                cells.append(f"{dd[-1]:.4f} ({max(dd):.2f})")
            wf = [100 * abs(cum[c][k][-1] - cum[ref][k][-1]) / cum[ref]["F" + k[1:4]][-1]
                  for k in wk if cum[ref]["F" + k[1:4]][-1] > 0]
            worst = max([worst] + wf)
            cells.append(f"{max(wf):.4f}")
            body.append(" & ".join(cells) + r" \\")
        nrep = len(cum[ref]["TIME"])
        body.append(r"\multicolumn{8}{l}{\footnotesize\quad " + f"{deck_dir.name}: {nrep} report steps, "
                    f"{len(wells)} wells, reference " + tt(ref) + r"} \\")
    return "\n".join([
        r"\section{Validation: solution}\label{sec:solution}",
        info(run, "validation/solution"),
        r"System CPR must produce the same reservoir solution as OPM's default CPRW. Compared: "
        r"cumulative field and well oil, water and gas production and water and gas injection, "
        r"read from the summary files (ECL output on) with opm-common's \texttt{summary} tool by "
        r"\texttt{tools/compare\_summary.py}, at every report step. A well's difference is "
        r"divided by the field cumulative of the same quantity. Pass criterion: every difference "
        r"at the last report step within 0.1\,\%. The runs were made 4 at a time; their timings "
        r"are not used.",
        "",
        table(r"Solution validation: runs.", "tab:solutionruns", "lllrrrr",
              r"Deck & Prec. & Well solve & Exit & Time steps & Newton & Linear", itbody,
              size=r"\footnotesize"),
        table(rf"Solution validation: difference to CPRW in \% of the field cumulative, final "
              rf"report step (largest over all report steps in parentheses). Largest final "
              rf"difference {worst:.4f}\,\%: \textbf{{" + ("pass" if worst <= 0.1 else "fail") + "}.",
              "tab:solution", "llrrrrrr",
              r"Deck & Well solve & FOPT & FWPT & FGPT & FWIT & FGIT & Wells (max)", body,
              size=r"\footnotesize"),
        r"The larger differences at intermediate report steps (up to a few per cent of FWPT and "
        r"FGPT on msw1) vanish in the final cumulatives. The earlier run "
        r"\texttt{20261206\_204651} gave the same final differences.",
        "",
    ])


# ---------------------------------------------------------------- document

def main():
    m = meta(RUNS["outer"])
    doc = [r"""\documentclass[11pt,a4paper]{article}

\usepackage{amsmath,amssymb}
\usepackage{geometry}
\PassOptionsToPackage{hyphens}{url}
\usepackage{hyperref}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{tabularx}
\usepackage{lmodern}
\usepackage{microtype}

\geometry{margin=2.2cm}
\setlength{\tabcolsep}{4pt}
\setlength{\emergencystretch}{3em}

\title{System CPR Validations and Benchmarks:\\December 2026 Campaign}
\author{OPM System Solver --- \texttt{opm-syssolver}}
\date{6--12 December 2026}

\begin{document}
\maketitle
\begin{center}
\small\itshape
This document was generated by Claude (Anthropic) from the result directories of the
December 2026 campaign in \texttt{experiments/lab/results/}. All tables are computed from the
\texttt{summary.csv} files written by \texttt{experiments/tools/summarize.py} and from the
runs' summary files.
\end{center}
\tableofcontents

\section{Setup}
""",
           r"\begin{itemize}",
           rf"\item Hardware: {m['cpu']}, {m['gpu']} (HIP, gfx1100). One MPI process, "
           r"\path{--threads-per-process=1}.",
           r"\item Code: opm-simulators \path{" + m["opm-simulators"] + r"} (integration "
           r"branch: GPU system solver + per-well solve + device well solve + stage~0), opm-common "
           r"\path{" + m["opm-common"] + r"}, opm-grid \path{" + m["opm-grid"] + r"}, "
           r"build type " + m["build type"] + r", Hypre 2.32 patched for wave32 "
           r"(\path{install/hypre-w32-nounified}). All runs of this document used the same "
           r"opm-simulators commit, except the Dune AMG rerun of the coarse-solver benchmark, "
           r"and the x20 fishbone benchmark, which add the AMG reuse fix (Sections~\ref{sec:coarse} and~\ref{sec:fishbone}); the opm-syssolver "
           r"commits differ only in experiment definitions and tools.",
           r"\item Runner: \texttt{experiments/run.sh}, flow options \path{" + m["flow options"] + r"}. Configurations are generated from their names "
           r"(\texttt{experiments/configs/make-configs.sh}): "
           r"\path{<prec>_<smoother>_<coarse>_<well>_<outer><maxit>[_flags]}; common "
           r"defaults tol 0.005, GMRES(40), DILU smoother, UMFPACK well solve.",
           r"\item Decks: spe1, nowells, shutall (SPE1 variants), msw1 (SECTOR01 with two long "
           r"single-branch MSWs), msw3d, ml8s2 (SECTOR01 with 8 fishbone multilateral MSWs, from "
           r"ElyesAhmed/msw-models@d1464ed), norne, norne2b, x20 (SECTOR01X20, 281\,080 cells).",
           r"\item Benchmarks run one case at a time; validations 4 at a time (their timings are "
           r"not used). Repeats are interleaved and the median is reported.",
           r"\item Scope (time budget): outer\_solver ran in full (3 repeats, x20 included); "
           r"coarse\_solver and well\_solver ran 1 repeat, with x20 in a separate run, and "
           r"coarse\_solver without the ILU0 coarse solve; fishbone\_x20 (x20 fishbone decks, "
           r"12 Dec, with the AMG reuse fix) 1 repeat.",
           r"\end{itemize}",
           "",
           r"\paragraph{Columns of the benchmark tables.} Newton and Linear: iterations, with the "
           r"wasted ones (in failed time steps, already included in the total) in parentheses; "
           r"no parentheses means nothing was wasted. "
           r"LS: linear solve time; Sim.: simulation time (wall time of the time loop); ms/it: "
           r"linear solve time per linear iteration. All times in seconds.",
           "",
           r"\paragraph{Determinism.} On the CPU, repeats give identical iteration counts. GPU "
           r"Hypre is not deterministic (Table~\ref{tab:gpurep}), so a single GPU timing carries "
           r"a few per cent of noise, more with BiCGStab.",
           "",
           r"\part*{Validations}\addcontentsline{toc}{part}{Validations}",
           sec_cpu_gpu(), sec_cpu_gpu_hypre(), sec_well_solve(), sec_solution(),
           r"\clearpage\part*{Benchmarks}\addcontentsline{toc}{part}{Benchmarks}",
           sec_outer(), sec_coarse(), sec_well(), sec_fishbone(), sec_convergence(),
           r"\end{document}"]
    out = ROOT / "claude-docs/benchmarks-december-26.tex"
    out.write_text("\n".join(doc) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
