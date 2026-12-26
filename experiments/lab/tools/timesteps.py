#!/usr/bin/env python3
"""Write a time-step file for flow's --time-step-control=hardcoded.

Usage:
    python3 timesteps.py <run dir>... > <experiment>/timesteps/<deck>.txt

Reads the INFOSTEP file of every run directory (flow option
--output-extra-convergence-info=steps) and prints the union of the end times of
their accepted time steps, in days since the start, one per line. Times closer
than 1e-6 d are merged. The header lines start with '--', which flow skips.

Pinning the time steps of every config to one list makes the configs solve the
same discrete problem. A step that fails is cut, and the run leaves the list, so
the list must be one on which every config converges: run the configs on a first
list (e.g. one config's own steps), then take the union of the accepted steps
of all runs, which refines the list where some config needed a shorter step.
"""

import sys
from pathlib import Path


def end_times(run):
    """End times (days) of the accepted steps: Time + TStep of the rows with Conv = 1."""
    rows = [line.split() for line in next(run.glob("*.INFOSTEP")).read_text().splitlines()[1:]]
    return [float(r[0]) + float(r[1]) for r in rows if r and r[-1] == "1"]


def main():
    runs = [Path(a) for a in sys.argv[1:]]
    if not runs:
        sys.exit(__doc__)
    times = []
    for t in sorted({t for r in runs for t in end_times(r)}):
        if not times or t - times[-1] > 1e-6:
            times.append(t)
    print("-- accepted time steps (end times, days since the start), union of:")
    for r in runs:
        print(f"--   {r}")
    print("\n".join(f"{t:.12g}" for t in times))


if __name__ == "__main__":
    main()
