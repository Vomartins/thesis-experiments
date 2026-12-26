#!/usr/bin/env python3
"""Bar charts of one run directory's summary.csv (made by summarize.py).

Usage:
    python3 plot.py <results/.../<id>> [metric ...]

One figure per deck, accelerator and metric, configs on the x axis, saved to
<id>/figures/<deck>_<acc>_<metric>.png.  Default metrics: newton linear
linear_solve_s simulation_s.  With repeats, the bar is the median and the
error bar spans min..max.  For iteration counts and times that have a wasted
part (newton, linear, linearizations, *_s), the wasted part is stacked on top
of the useful part.
"""

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

DEFAULT_METRICS = ["newton", "linear", "linear_solve_s", "simulation_s"]


def num(v):
    return float(v) if v not in ("", None) else None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    run_dir = Path(sys.argv[1])
    metrics = sys.argv[2:] or DEFAULT_METRICS
    with open(run_dir / "summary.csv") as f:
        rows = list(csv.DictReader(f))

    groups = defaultdict(lambda: defaultdict(list))  # (deck, acc) -> config -> rows
    for r in rows:
        groups[(r["deck"], r["acc"])][r["config"]].append(r)

    out_dir = run_dir / "figures"
    out_dir.mkdir(exist_ok=True)
    for (deck, acc), by_config in sorted(groups.items()):
        configs = list(by_config)
        for metric in metrics:
            totals, wasted, lo, hi = [], [], [], []
            for c in configs:
                vals = [v for v in (num(r.get(metric)) for r in by_config[c]) if v is not None]
                wv = [v for v in (num(r.get(metric + "_wasted")) for r in by_config[c])
                      if v is not None]
                med = statistics.median(vals) if vals else 0.0
                totals.append(med)
                wasted.append(statistics.median(wv) if wv else 0.0)
                lo.append(med - min(vals) if vals else 0.0)
                hi.append(max(vals) - med if vals else 0.0)

            fig, ax = plt.subplots(figsize=(max(6, 0.9 * len(configs) + 2), 5))
            x = range(len(configs))
            useful = [t - w for t, w in zip(totals, wasted)]
            ax.bar(x, useful, width=0.6, color="steelblue", label="useful")
            if any(wasted):
                ax.bar(x, wasted, width=0.6, bottom=useful, color="indianred", label="wasted")
                ax.legend()
            if any(lo) or any(hi):
                ax.errorbar(x, totals, yerr=[lo, hi], fmt="none", ecolor="black", capsize=4)
            for xi, t in zip(x, totals):
                ax.annotate(f"{t:.4g}", (xi, t), ha="center", va="bottom", fontsize=8,
                            xytext=(0, 3), textcoords="offset points")
            ax.set_xticks(list(x))
            ax.set_xticklabels(configs, rotation=35, ha="right", fontsize=8)
            ax.set_ylabel(metric)
            ax.set_title(f"{deck} ({acc}): {metric}")
            ax.grid(axis="y", alpha=0.3)
            plt.tight_layout()
            out = out_dir / f"{deck}_{acc}_{metric}.png"
            fig.savefig(out, dpi=150)
            plt.close(fig)
            print(f"saved {out}")


if __name__ == "__main__":
    main()
