#!/usr/bin/env python3
"""Results of paper/cg_system_cprw as Markdown, for the System-CPRW paper.

Usage:
    python3 cg_paper_report.py <results/paper/cg_system_cprw/<id>>

Reads summary.csv and metadata.txt of the run, counts chops (failed steps) in
each run's INFOSTEP, compares the summary files of repeat 1 with
compare_summary.compare_deck (against CPRW, and each system method against its
classic counterpart), takes Elyes Ahmed's counts from
stress_case/results/{D_B,B}_*.csv, and writes paper/cg_system_cprw/RESULTS.md.
"""

import contextlib
import csv
import hashlib
import io
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP / "tools"))
import compare_summary as cs  # noqa: E402

OUT = EXP / "paper/cg_system_cprw/RESULTS.md"
ELYES = EXP / "stress_case/results"
TOL = 0.1

DECKS = {"spe9cum": "SPE9", "norne": "Norne", "x20": "Sector-MSW",
         "ml8s1": "Fishbone S1", "ml8s2": "Fishbone S2"}
DECK_FILES = {"spe9cum": "SPE9_CUM.DATA",
              "norne": "NORNE_ATW2013.DATA", "x20": "SECTOR01X20_MSW2.DATA",
              "ml8s1": "SECTOR01_ML8_S1.DATA", "ml8s2": "SECTOR01_ML8_S2.DATA"}
ELYES_DECK = {"spe9cum": "SPE9", "norne": "NORNE", "x20": "SECTOR_MSW",
              "ml8s1": "ML8_S1", "ml8s2": "ML8_S2"}
CONFIGS = {"paper_cprw": "CPRW", "paper_cpr": "CPR", "paper_syscpr": "System-CPR",
           "paper_syscprw": "System-CPRW", "paper_syscpr_stage0": "System-CPR + stage 0",
           "paper_syscprw_stage0": "System-CPRW + stage 0"}
ELYES_CONFIG = {"paper_cpr": "cpr", "paper_cprw": "cprw", "paper_syscpr": "system_cpr",
                "paper_syscprw": "system_cprw"}
# Each system method against the classic method with the same pressure stage.
PAIRS = {"paper_cpr": ["paper_syscpr", "paper_syscpr_stage0"],
         "paper_cprw": ["paper_syscprw", "paper_syscprw_stage0"]}
COUNTS = ["exit", "timesteps", "chops", "newton", "linear"]
TIMES = ["linear_solve_s", "wall_s"]


def chops(run_dir):
    """Failed time step attempts (Conv = 0 in INFOSTEP). OPM's timestep count
    includes them; its "wasted" timestep count is always 0."""
    f = next(run_dir.glob("*.INFOSTEP"), None)
    if f is None:
        return 0
    return sum(1 for line in list(open(f))[1:] if line.split() and line.split()[-1] == "0")


def load(run):
    rows = []
    for r in csv.DictReader(open(run / "summary.csv")):
        r["chops"] = chops(run / r["deck"] / f"{r['config']}_{r['acc']}_r{r['rep']}")
        for k in COUNTS:
            r[k] = int(r[k]) if r[k] else 0
        for k in TIMES:
            r[k] = float(r[k]) if r[k] else None
        rows.append(r)
    return rows


def meta(run):
    m = {}
    for line in open(run / "metadata.txt"):
        if ":" in line:
            k, v = line.split(":", 1)
            m.setdefault(k.strip(), v.split("#")[0].strip())
    return m


def group(rows):
    """{(deck, config): {"counts": {...} of repeat 1, "same": bool, times: median}}"""
    g = defaultdict(list)
    for r in rows:
        g[(r["deck"], r["config"])].append(r)
    out = {}
    for k, rs in g.items():
        rs.sort(key=lambda r: int(r["rep"]))
        e = {c: rs[0][c] for c in COUNTS}
        e["exit"] = max(r["exit"] for r in rs)
        e["repeats"] = len(rs)
        e["same"] = all(tuple(r[c] for c in COUNTS[1:]) == tuple(rs[0][c] for c in COUNTS[1:])
                        for r in rs)
        for t in TIMES:
            vals = [r[t] for r in rs if r[t] is not None]
            e[t] = st.median(vals) if vals else None
            e[t + "_spread"] = (100.0 * (max(vals) - min(vals)) / st.median(vals)
                                if len(vals) > 1 else 0.0)
        out[k] = e
    return out


def elyes_counts():
    """{(deck, config): (steps, newton, linear, chops, table)}; D_B (fixed build) first,
    then B for classic cpr/cprw, whose code the reuse patch does not touch."""
    out = {}
    for deck, stem in ELYES_DECK.items():
        for prefix in ("D_B", "B"):
            f = ELYES / f"{prefix}_{stem}.csv"
            if not f.exists():
                continue
            for r in csv.DictReader(open(f)):
                for cfg, name in ELYES_CONFIG.items():
                    if r["config"] != name or (deck, cfg) in out:
                        continue
                    if prefix == "B" and name.startswith("system"):
                        continue
                    out[(deck, cfg)] = (int(r["steps"]), int(r["newton"]), int(r["linear"]),
                                        int(r["chops"]), f"{prefix}_{stem}")
    return out


def physics(run, ref, configs):
    """{(deck, config): stats from compare_summary.compare_deck}, failures.
    Plots go to <deck>/compare_cpu for CPRW (as post() does), else compare_<ref>."""
    stats, failures = {}, []
    for deck in DECKS:
        deck_dir = run / deck
        runs = {c: deck_dir / f"{c}_cpu_r1" for c in [ref] + configs
                if any((deck_dir / f"{c}_cpu_r1").glob("*.SMSPEC"))}
        if ref not in runs:
            continue
        out = deck_dir / ("compare_cpu" if ref == "paper_cprw" else f"compare_{ref}")
        with contextlib.redirect_stdout(io.StringIO()):
            f, s = cs.compare_deck(deck_dir, runs, ref, TOL, out)
        failures += f
        for c, v in s.items():
            stats[(deck, c)] = v
    return stats, failures


def physics_rows(decks, stats, ref):
    rows = []
    for d in decks:
        for c in CONFIGS:
            s = stats.get((d, c))
            if not s:
                continue
            vec = s["vectors"]
            final = max(v[0] for v in vec.values()) if vec else None
            worst = max(v[1] for v in vec.values()) if vec else None
            wells = s["wells"]
            ok = all(v[0] <= TOL for v in vec.values()) and (wells is None or wells <= TOL)
            rows.append([DECKS[d], CONFIGS[c], CONFIGS[ref], f"{final:.4f}", f"{worst:.4f}",
                         "–" if wells is None else f"{wells:.4f}", "pass" if ok else "**fail**"])
    return rows


def n(x):
    return f"{x:,}" if isinstance(x, int) else "–"


def f1(x):
    return "–" if x is None else f"{x:.1f}"


def pct(a, b):
    return "–" if not a or b is None else f"{100.0 * (b - a) / a:+.1f}%"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join("---" if i == 0 else "---:" for i in range(len(header))) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def steps(e):
    return f"{e['timesteps']} ({e['chops']})"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run = Path(sys.argv[1]).resolve()
    m = meta(run)
    g = group(load(run))
    ely = elyes_counts()
    phys, failures = physics(run, "paper_cprw", [c for c in CONFIGS if c != "paper_cprw"])
    paired, paired_failures = {}, []
    for ref, cs_ in PAIRS.items():
        paired[ref], f = physics(run, ref, cs_)
        paired_failures += f
    decks = [d for d in DECKS if any(k[0] == d for k in g)]
    ok_exit = all(e["exit"] == 0 for e in g.values())
    ok_same = all(e["same"] for e in g.values())

    md = [f"# System-CPRW paper: physics validation and stage 0",
          "",
          f"Run `{run.relative_to(EXP) if run.is_relative_to(EXP) else run}` ({m.get('date', '')[:16].replace('T', ' ')}), "
          f"experiment `experiments/paper/cg_system_cprw` (see its README.md). "
          f"Generated by `experiments/tools/cg_paper_report.py`.",
          "",
          "## Setup",
          "",
          f"- Code: opm-simulators `{m.get('opm-simulators')}` (upstream master of 24 Oct 2026 + "
          f"our system-solver branches + the AMG reuse fix), opm-common `{m.get('opm-common')}`, "
          f"opm-grid `{m.get('opm-grid')}`, opm-syssolver `{m.get('opm-syssolver')}`, build "
          f"{m.get('build type')}.",
          f"- Machine: {m.get('cpu')}; 1 process, 1 thread. Repeats: "
          f"{max(e['repeats'] for e in g.values())}, run one at a time; times are medians.",
          f"- Flow options: `{m.get('flow options')}`.",
          "- Solver configs: Elyes Ahmed's paper configs, unchanged (sha256, first 16 hex, as in his "
          "`MANIFEST.md`):"]
    for f in ("cpr", "cprw", "system_cpr", "system_cprw"):
        h = hashlib.sha256((EXP / "configs/base/paper" / f"{f}.json").read_bytes()).hexdigest()[:16]
        md.append(f"  - `{f}.json` `{h}`")
    md += ["  BiCGStab, relative tolerance 0.005, at most 20 iterations; block-ILU0 (`paroverilu0`) "
           "smoother; Dune AMG coarse solve; UMFPACK well solve. System-CPRW: `contract_d` coarse "
           "diagonal, identity row for pressure-controlled wells on. Stage 0 = "
           "`leading_well_solve: true`, nothing else changed.",
           "- Decks: " + "; ".join(f"{DECKS[d]} = `{DECK_FILES[d]}`" for d in decks) + ". "
           "`SPE9_CUM.DATA` is `SPE9.DATA` with cumulative summary vectors added (output only, "
           "for the physics check).",
           "",
           f"All runs exit 0: **{'yes' if ok_exit else 'NO'}**. Iteration counts identical over the "
           f"repeats: **{'yes' if ok_same else 'NO'}**.",
           ""]

    # Cross-check
    md += ["## 1. Cross-check against Elyes's runs",
           "",
           "Timesteps (attempts, chops included, as in Elyes's `Number of timesteps`) / Newton / "
           "linear iterations. Elyes's values from his fixed build (`D_B_*`; for "
           "classic CPR and CPRW also `B_*`, whose code his reuse patch does not touch). His code is "
           "upstream `04f48b499` (about 10 Nov 2026), ours upstream of 24 Oct plus our branches, so "
           "the counts can differ slightly; every comparison below is between our own runs.",
           ""]
    rows = []
    for d in decks:
        for c in ("paper_cprw", "paper_cpr", "paper_syscpr", "paper_syscprw"):
            e = g.get((d, c))
            if not e:
                continue
            ours = f"{e['timesteps']} / {e['newton']} / {e['linear']}"
            x = ely.get((d, c))
            his = f"{x[0]} / {x[1]} / {x[2]}" if x else "–"
            same = "–" if not x else ("same" if (x[0], x[1], x[2]) == (e["timesteps"], e["newton"],
                                                                       e["linear"]) else
                                      f"linear {pct(x[2], e['linear'])}")
            rows.append([DECKS[d], CONFIGS[c], ours, his, same])
    md += [table(["Deck", "Method", "Ours", "Elyes", "Difference"], rows), ""]

    # Physics
    md += ["## 2. Physics validation",
           "",
           "Cumulative oil, water and gas production and water and gas injection (field and every "
           "well), at every report step, repeat 1. A well's difference is divided by the field "
           "cumulative of the same quantity. Pass: every difference at the last report step within "
           f"{TOL}%. \"Over time\" is the largest field difference at any report step, divided by "
           "the reference cumulative at that step.",
           "",
           "On the fishbone decks the over-time maximum is reached at the first report step "
           "(day 31). The largest case, System-CPR against CPR on Fishbone S1 (15.9%), is the "
           "water production FWPT: 395.8 sm³ against 470.6 sm³. A difference of 75 sm³ is divided "
           "by a reference that is still tiny (3.73·10⁶ sm³ at the end), and it shrinks to 0.57% at "
           "step 2, 0.07% at step 3 and 0.015% at the end. Oil (FOPT) is identical at day 31, "
           "because the producers are on oil-rate control; its largest difference is 0.09% "
           "(step 11). Water injection (FWIT) is rate controlled and identical throughout. Gas "
           "(FGPT) differs by 2.7% at day 31 (2.094·10⁸ against 2.152·10⁸ sm³), a real early "
           "difference, because the gas cumulative is already large then; it falls to 0.38% at "
           "step 2, 0.17% at step 3 and 0.011% at the end. The likely cause is the different time "
           "step sequence of the two methods in the first month (different Newton paths and "
           "chops), which the later production evens out. Against CPRW the same pattern gives "
           "10.4% (FWPT 395.8 against 441.6 sm³) and 1.6% for gas. The final differences are the "
           "measure to quote; for differences over time, the early gas difference is the "
           "meaningful one, not the water percentage.",
           "",
           "### 2a. Each system method against its classic counterpart",
           "",
           "System-CPR against CPR (both with a reservoir-only pressure stage), System-CPRW against "
           "CPRW (both with wells in the pressure stage).",
           ""]
    md += [table(["Deck", "Method", "Reference", "Field, final [%]", "Field, over time [%]",
                  "Wells, final [%]", "Result"],
                 [r for ref in PAIRS for r in physics_rows(decks, paired[ref], ref)]), ""]
    md.append(f"**All within {TOL}%.**" if not paired_failures else
              "Failures:\n" + "\n".join(f"- {f}" for f in paired_failures))
    md += ["",
           "### 2b. Every method against CPRW",
           "",
           "Here System-CPR is compared with a method that has a different pressure stage. A "
           "difference that classic CPR (upstream code) shows as well is the spread between the "
           "two pressure stages at the solver tolerances, not an effect of the system formulation; "
           "2a separates the two.",
           ""]
    md += [table(["Deck", "Method", "Reference", "Field, final [%]", "Field, over time [%]",
                  "Wells, final [%]", "Result"], physics_rows(decks, phys, "paper_cprw")), ""]
    md.append(f"**All within {TOL}%.**" if not failures else
              "Failures:\n" + "\n".join(f"- {f}" for f in failures))
    md.append("")

    # Stage 0
    md += ["## 3. Stage 0 (leading well solve)",
           "",
           "Each method without and with stage 0 (well solve before the pressure stage). Timesteps "
           "with chops in parentheses. Times in seconds on our machine, median of the repeats; "
           "Δ is the change with stage 0.",
           ""]
    rows = []
    for d in decks:
        for base, s0 in (("paper_syscpr", "paper_syscpr_stage0"),
                         ("paper_syscprw", "paper_syscprw_stage0")):
            a, b = g.get((d, base)), g.get((d, s0))
            if not a or not b:
                continue
            rows.append([DECKS[d], CONFIGS[base], f"{steps(a)} → {steps(b)}",
                         f"{n(a['newton'])} → {n(b['newton'])}",
                         f"{n(a['linear'])} → {n(b['linear'])}", pct(a["linear"], b["linear"]),
                         f"{f1(a['linear_solve_s'])} → {f1(b['linear_solve_s'])}",
                         pct(a["linear_solve_s"], b["linear_solve_s"]),
                         f"{f1(a['wall_s'])} → {f1(b['wall_s'])}", pct(a["wall_s"], b["wall_s"])])
    md += [table(["Deck", "Method", "Timesteps", "Newton", "Linear", "Δ linear",
                  "Lin. solve [s]", "Δ lin. solve", "Wall [s]", "Δ wall"], rows), ""]
    spread = max((e["wall_s_spread"] for e in g.values()), default=0.0)
    md += [f"Largest wall-time spread over the repeats (max − min, % of the median): "
           f"{spread:.1f}%.", ""]

    # Full table
    md += ["## 4. All runs",
           "",
           "Timesteps (chops), Newton and linear iterations; times in seconds, median of the "
           "repeats.",
           ""]
    rows = []
    for d in decks:
        for c in CONFIGS:
            e = g.get((d, c))
            if not e:
                continue
            rows.append([DECKS[d], CONFIGS[c], steps(e), n(e["newton"]), n(e["linear"]),
                         f1(e["linear_solve_s"]), f1(e["wall_s"])])
    md += [table(["Deck", "Method", "Timesteps", "Newton", "Linear", "Lin. solve [s]", "Wall [s]"],
                 rows), ""]

    OUT.write_text("\n".join(md))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
