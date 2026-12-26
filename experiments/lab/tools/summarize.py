#!/usr/bin/env python3
"""Summarize the runs of one experiment run directory (made by run.sh).

Usage:
    python3 summarize.py <results/.../<id>> [--compare acc|config] [--tol PCT]

Reads <id>/<deck>/<config>_<acc>_r<k>/log.txt, parses flow's
end-of-simulation report and the wall time, writes <id>/summary.csv and
prints a table.

--compare acc     validation: for each deck and config, every accelerator and
                  repeat must give the same Newton and linear iteration counts
--compare config  validation: for each deck and accelerator, every config must
                  give the same counts
--tol PCT         allowed relative difference (max/min - 1) in percent
Exit status 1 if a run failed or a comparison does not hold.
"""

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

# Report line prefix -> field.  Times carry an optional "(Wasted: x s; p%)",
# iteration counts an optional "(Wasted: n; p%)".
TIMES = {
    "Setup time": "setup_s",
    "Deck input": "deck_input_s",
    "Simulation time": "simulation_s",
    "Assembly time": "assembly_s",
    "Well assembly": "well_assembly_s",
    "Linear solve time": "linear_solve_s",
    "Linear setup": "linear_setup_s",
    "Props/update time": "props_update_s",
    "Pre/post step": "pre_post_step_s",
    "Output write time": "output_write_s",
}
COUNTS = {
    "Number of timesteps": "timesteps",
    "Overall Linearizations": "linearizations",
    "Overall Newton Iterations": "newton",
    "Overall Linear Iterations": "linear",
}
TIME_RE = re.compile(r":\s*([\d.]+)\s*s(?:\s*\(Wasted:\s*([\d.]+)\s*s)?")
COUNT_RE = re.compile(r":\s*(\d+)(?:\s*\(Wasted:\s*(\d+))?")
RUN_RE = re.compile(r"^(?P<config>.+)_(?P<acc>cpu|gpu)_r(?P<rep>\d+)$")

FIELDS = (["deck", "config", "acc", "rep", "exit"]
          + [f for v in COUNTS.values() for f in (v, v + "_wasted")]
          + [f for v in TIMES.values() for f in (v, v + "_wasted")]
          + ["wall_s", "ms_per_linear_it"])


def parse_log(path):
    rec = {}
    in_report = False
    for line in path.read_text(errors="replace").splitlines():
        s = line.strip()
        if "End of simulation" in s:
            in_report = True
        elif s.startswith("wall ") and s.endswith(" s"):
            rec["wall_s"] = float(s.split()[1])
        elif s.startswith("exit code:"):
            rec["exit"] = int(s.split(":")[1])
        if not in_report:
            continue
        for prefix, field in TIMES.items():
            if s.startswith(prefix):
                m = TIME_RE.search(s)
                if m:
                    rec[field] = float(m.group(1))
                    rec[field + "_wasted"] = float(m.group(2)) if m.group(2) else None
        for prefix, field in COUNTS.items():
            if s.startswith(prefix):
                m = COUNT_RE.search(s)
                if m:
                    rec[field] = int(m.group(1))
                    rec[field + "_wasted"] = int(m.group(2)) if m.group(2) else None
    if rec.get("linear") and rec.get("linear_solve_s") is not None:
        rec["ms_per_linear_it"] = round(1000.0 * rec["linear_solve_s"] / rec["linear"], 3)
    return rec


def collect(run_dir):
    records = []
    for log in sorted(run_dir.glob("*/*/log.txt")):
        m = RUN_RE.match(log.parent.name)
        if not m:
            continue
        rec = {"deck": log.parent.parent.name, "config": m["config"],
               "acc": m["acc"], "rep": int(m["rep"])}
        rec.update(parse_log(log))
        records.append(rec)
    return records


def compare(records, by, tol_pct, decks=None):
    """Group runs that must agree; return a list of mismatch messages.

    decks: if given, only runs of these decks are compared.
    """
    key = {"acc": lambda r: (r["deck"], r["config"]),
           "config": lambda r: (r["deck"], r["acc"])}[by]
    groups = defaultdict(list)
    for r in records:
        if decks is None or r["deck"] in decks:
            groups[key(r)].append(r)
    problems = []
    for k, runs in sorted(groups.items()):
        def spread(field):
            vals = [r.get(field) for r in runs]
            if None in vals:
                return float("inf")
            if min(vals) == 0:
                return 0.0 if max(vals) == 0 else float("inf")
            return 100.0 * (max(vals) / min(vals) - 1.0)
        if max(spread("newton"), spread("linear")) > tol_pct:
            detail = ", ".join(f"{r['config']}/{r['acc']}/r{r['rep']}: "
                               f"{r.get('newton')}/{r.get('linear')}" for r in runs)
            problems.append(f"{' '.join(k)}: newton/linear differ -- {detail}")
    return problems


def fmt(v):
    return "-" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--compare", choices=["acc", "config"])
    ap.add_argument("--tol", type=float, default=0.0)
    ap.add_argument("--decks", nargs="+", help="compare only these decks (default: all)")
    args = ap.parse_args()

    records = collect(args.run_dir)
    if not records:
        sys.exit(f"no runs found in {args.run_dir}")

    with open(args.run_dir / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)

    cols = ["deck", "config", "acc", "rep", "exit", "timesteps", "newton", "linear",
            "linear_solve_s", "simulation_s", "wall_s", "ms_per_linear_it"]
    rows = [[fmt(r.get(c)) for c in cols] for r in records]
    widths = [max(len(c), *(len(row[i]) for row in rows)) for i, c in enumerate(cols)]
    print("  ".join(c.ljust(widths[i]) for i, c in enumerate(cols)))
    for row in rows:
        print("  ".join(v.ljust(widths[i]) for i, v in enumerate(row)))
    print(f"\nwrote {args.run_dir / 'summary.csv'}")

    failed = [r for r in records if r.get("exit") != 0 or r.get("newton") is None]
    for r in failed:
        print(f"FAILED: {r['deck']} {r['config']} {r['acc']} r{r['rep']} (exit {r.get('exit')})")
    problems = compare(records, args.compare, args.tol, args.decks) if args.compare else []
    for p in problems:
        print(f"MISMATCH: {p}")
    if args.compare and not problems:
        on = f" on {', '.join(args.decks)}" if args.decks else ""
        print(f"compare {args.compare}: all iteration counts agree{on} (tol {args.tol}%)")
    sys.exit(1 if failed or problems else 0)


if __name__ == "__main__":
    main()
