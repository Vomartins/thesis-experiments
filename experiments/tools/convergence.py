#!/usr/bin/env python3
"""Residual history of every linear solve, from a log run with verbosity 2
(configs with the v2 flag).

Usage:
    python3 convergence.py extract <run>/log.txt [-o out.tsv]
    python3 convergence.py system   <convergence.tsv> <linear_system_id> [-o fig.png]
                                    [--rho R] [--norm-e N]
    python3 convergence.py timestep <convergence.tsv> <timestep> [-o fig.png]

extract  writes one row per outer iteration (default: convergence.tsv next to
         the log):
         report_step timestep newton_iter linear_system_id k defect normalized_defect
         where normalized_defect = ||r_k|| / ||r_0||.
system   plots one linear solve.  --rho / --norm-e add the reference curves
         rho(E)^k and ||E||^k for an iteration matrix E computed elsewhere.
timestep plots every linear solve (Newton iteration) of one timestep.
Figures default to the directory of the convergence file.
"""

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

HEADER = ["report_step", "timestep", "newton_iter", "linear_system_id",
          "k", "defect", "normalized_defect"]
ROW_RE = re.compile(r"\s*(\d+)\s+([\d.eE+\-]+)(?:\s+([\d.eE+\-]+))?")


def extract(log_path, out_path):
    report_step = -1
    global_timestep = -1
    newton_iter = 0
    system_id = 0
    rows = []
    in_table = False
    defects = []

    for line in log_path.read_text(errors="replace").splitlines():
        s = line.strip()
        m = re.match(r"Report step\s+(\d+)/", s)
        if m:
            report_step = int(m.group(1))
            continue
        if re.match(r"Starting time step (\d+),", s):
            global_timestep += 1
            newton_iter = 0
            continue
        if s.startswith("=== Dune::"):
            in_table = False
            defects = []
            continue
        if s == "Iter          Defect            Rate":
            in_table = True
            continue
        if in_table:
            m = ROW_RE.match(s)
            if m:
                defects.append((int(m.group(1)), float(m.group(2))))
                continue
            # Any other line (the "=== rate=" summary) ends the table.
            if defects:
                in_table = False
                r0 = defects[0][1]
                for k, d in defects:
                    rows.append((report_step, global_timestep, newton_iter, system_id,
                                 k, d, d / r0 if r0 != 0 else 0.0))
                system_id += 1
                newton_iter += 1
                defects = []

    with open(out_path, "w") as f:
        f.write("\t".join(HEADER) + "\n")
        for r in rows:
            f.write(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]:.8e}\t{r[6]:.8e}\n")
    print(f"{system_id} linear systems over {global_timestep + 1} timesteps "
          f"({report_step + 1} report steps), {len(rows)} rows -> {out_path}")


def load(path, column, value):
    """Rows of the convergence file whose <column> equals value, by system id."""
    systems = defaultdict(list)
    with open(path) as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if int(row[column]) == value:
                systems[int(row["linear_system_id"])].append(
                    {k: (float(v) if "defect" in k else int(v)) for k, v in row.items()})
    if not systems:
        sys.exit(f"no data for {column}={value} in {path}")
    return systems


def plot_system(conv, system_id, out, rho, norm_e):
    import matplotlib.pyplot as plt
    its = load(conv, "linear_system_id", system_id)[system_id]
    ks = [it["k"] for it in its]
    norms = [it["normalized_defect"] for it in its]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.semilogy(ks, norms, "o-", color="steelblue", markersize=5, linewidth=1.5,
                label=r"$\|r_k\|/\|r_0\|$")
    if rho is not None:
        ax.semilogy(ks, [rho ** k for k in ks], "o-", color="darkred", markersize=5,
                    linewidth=1.5, label=r"$\rho(E)^k$")
    if norm_e is not None:
        ax.semilogy(ks, [norm_e ** k for k in ks], "o-", color="red", markersize=5,
                    linewidth=1.5, label=r"$\|E\|^k$")
    ax.set_xlabel("Iteration (k)", fontsize=12)
    ax.set_ylabel(r"$\|r_k\| / \|r_0\|$", fontsize=12)
    ax.set_title(f"Linear system {system_id}  (report step {its[0]['report_step']}, "
                 f"timestep {its[0]['timestep']}, Newton iter {its[0]['newton_iter']})",
                 fontsize=12)
    ax.grid(True, which="both", linestyle="--", alpha=0.5)
    ax.set_xticks(ks)
    if rho is not None or norm_e is not None:
        ax.legend(fontsize=10)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close(fig)
    print(f"saved {out}")


def plot_timestep(conv, timestep, out):
    import matplotlib.pyplot as plt
    systems = load(conv, "timestep", timestep)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    colors = plt.cm.tab10.colors
    report_step = None
    for i, (sid, its) in enumerate(sorted(systems.items())):
        report_step = report_step if report_step is not None else its[0]["report_step"]
        ax.semilogy([it["k"] for it in its], [it["normalized_defect"] for it in its],
                    "o-", color=colors[i % len(colors)], markersize=4, linewidth=1.5,
                    label=f"Newton {its[0]['newton_iter']}")
    ax.set_xlabel("Iteration (k)", fontsize=12)
    ax.set_ylabel(r"$\|r_k\| / \|r_0\|$", fontsize=12)
    ax.set_title(f"Timestep {timestep}  (report step {report_step})", fontsize=12)
    ax.grid(True, which="both", linestyle="--", alpha=0.5)
    ax.legend(fontsize=10, loc="best")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close(fig)
    print(f"saved {out}  ({len(systems)} linear systems)")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("extract")
    p.add_argument("log", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p = sub.add_parser("system")
    p.add_argument("conv", type=Path)
    p.add_argument("id", type=int)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--rho", type=float)
    p.add_argument("--norm-e", type=float)
    p = sub.add_parser("timestep")
    p.add_argument("conv", type=Path)
    p.add_argument("timestep", type=int)
    p.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()

    if a.cmd == "extract":
        extract(a.log, a.output or a.log.parent / "convergence.tsv")
    elif a.cmd == "system":
        plot_system(a.conv, a.id, a.output or a.conv.parent / f"system_{a.id}.png",
                    a.rho, a.norm_e)
    else:
        plot_timestep(a.conv, a.timestep,
                      a.output or a.conv.parent / f"timestep_{a.timestep}.png")


if __name__ == "__main__":
    main()
