#!/usr/bin/env python3
"""Tables of benchmark/gmres_maxiter: GMRES(40) relative to GMRES(20).

Usage:
    python3 gmres_maxiter_report.py <results/benchmark/gmres_maxiter/<id>>

Reads summary.csv and each run's DBG file, prints Markdown tables and writes
them to <id>/report.md. Exits 1 if a run is missing or failed.
"""

import csv
import re
import sys
from pathlib import Path

METHODS = {"System-CPR": "syscpr_paroverilu0_amg_umfpack_gmres{}_ps0",
           "System-CPRW": "syscpr_paroverilu0_amg_umfpack_gmres{}_addwells_autodiag_ident"}
DECKS = {"norne": "Norne", "msw1": "Sector01 MSW1", "ml8s1": "Fishbone S1",
         "x20": "Sector01x20 MSW2"}
# Failed attempts by cause: text of the "Caught Exception" line in the DBG file.
CAUSES = {"linear": "Convergence failure for linear solver",
          "newton": "Failed to complete a time step within",
          "residual": "Too large residual found"}
RELAXED = "Full linear solver tolerance not achieved"


def causes(run_dir):
    """Failed attempts by cause, and the solves accepted at the relaxed tolerance."""
    n = dict.fromkeys([*CAUSES, "other", "relaxed"], 0)
    for dbg in run_dir.glob("*.DBG"):
        with open(dbg, errors="replace") as f:
            for line in f:
                if RELAXED in line:
                    n["relaxed"] += 1
                elif re.search(r"Caught Exception", line):
                    n[next((c for c, text in CAUSES.items() if text in line), "other")] += 1
    return n


def load(run):
    """{(deck, config): counts} of the runs that finished."""
    out = {}
    for r in csv.DictReader(open(run / "summary.csv")):
        if r["exit"] != "0" or not r["newton"]:
            continue
        e = {"steps": int(r["timesteps"])}
        for k in ("newton", "linear"):
            e[k + "_failed"] = int(r[k + "_wasted"] or 0)
            e[k + "_ok"] = int(r[k]) - e[k + "_failed"]
        e.update(causes(run / r["deck"] / f"{r['config']}_{r['acc']}_r{r['rep']}"))
        out.setdefault((r["deck"], r["config"]), e)
    return out


def rel(a, b):
    """(b - a) / a in percent; the counts if a is 0 and b is not."""
    if a == 0:
        return "0 (both 0)" if b == 0 else f"n/a (0 → {b})"
    return f"{100.0 * (b - a) / a:+.1f}%"


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |",
                      "|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|"]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run = Path(sys.argv[1])
    data = load(run)
    present = {r["deck"] for r in csv.DictReader(open(run / "summary.csv"))}
    decks = [d for d in DECKS if d in present]
    missing = []

    def pair(deck, method):
        p = [data.get((deck, METHODS[method].format(n))) for n in (20, 40)]
        return p if all(p) else None

    for d in decks:
        for m in METHODS:
            if pair(d, m) is None:
                missing.append(f"{d} {m}")

    head = ["Model"] + [f"{m} {k}" for m in METHODS for k in ("Newton", "Linear")]
    md = [f"# GMRES(40) relative to GMRES(20): run {run.resolve().name}", "",
          "(#GMRES(40) - #GMRES(20)) / #GMRES(20). Negative: GMRES(40) needs fewer.", ""]
    for title, kind in (("Successful iterations", "ok"), ("Failed iterations", "failed")):
        rows, tot = [], {}
        for d in decks:
            row = [DECKS[d]]
            for m in METHODS:
                p = pair(d, m)
                for k in ("newton", "linear"):
                    key = f"{k}_{kind}"
                    row.append(rel(p[0][key], p[1][key]) if p else "–")
                    if p:
                        t = tot.setdefault((m, k), [0, 0])
                        t[0] += p[0][key]
                        t[1] += p[1][key]
            rows.append(row)
        rows.append(["**All (sum)**"] + [rel(*tot[(m, k)]) if (m, k) in tot else "–"
                                         for m in METHODS for k in ("newton", "linear")])
        md += [f"## {title}", "", table(head, rows), ""]

    for m in METHODS:
        rows = []
        for d in decks:
            p = pair(d, m)
            if p:
                rows.append([DECKS[d]] + [f"{p[0][k]} → {p[1][k]}" for k in
                            ("steps", "newton_ok", "linear_ok", "newton_failed", "linear_failed",
                             "linear", "newton", "residual", "other", "relaxed")])
        md += [f"## {m}: counts, GMRES(20) → GMRES(40)", "",
               table(["Model", "Steps", "Newton ok", "Linear ok", "Newton failed", "Linear failed",
                      "Cut: linear solver", "Cut: Newton limit", "Cut: residual", "Cut: other",
                      "Accepted at 0.01"], rows), ""]
    md += ["Steps include the failed attempts. A cut is a failed attempt, by its cause.", ""]
    if missing:
        md += ["Missing or failed: " + ", ".join(missing), ""]
    (run / "report.md").write_text("\n".join(md))
    print("\n".join(md))
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
