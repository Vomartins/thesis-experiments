"""Plot convergence curves for all linear systems within a given timestep.

Each Newton iteration (linear system) is plotted as a separate curve on the
same figure, distinguished by color in the legend.

Usage:
    python3 plot-convergence-timestep.py <convergence_file> <timestep> [output_image]

Example:
    python3 plot-convergence-timestep.py convergence/ID_cpu_hypre.txt 5
    python3 plot-convergence-timestep.py convergence/ID_cpu_hypre.txt 5 figures/custom.png

If output_image is omitted, defaults to figures/<log_id>_timestep_<ts>.png
where log_id is derived from the convergence filename.
"""

import csv
import os
import sys
from collections import defaultdict

import matplotlib.pyplot as plt


def load_timestep(filepath, target_timestep):
    """Load iteration data for all linear systems in a given timestep."""
    systems = defaultdict(list)
    with open(filepath, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if int(row["timestep"]) == target_timestep:
                sid = int(row["linear_system_id"])
                systems[sid].append({
                    "k": int(row["k"]),
                    "normalized_defect": float(row["normalized_defect"]),
                    "report_step": int(row["report_step"]),
                    "newton_iter": int(row["newton_iter"]),
                })
    return systems


def plot_convergence_timestep(systems, timestep, output_path):
    fig, ax = plt.subplots(figsize=(8, 5.5))

    colors = plt.cm.tab10.colors
    report_step = None

    for i, (sid, iterations) in enumerate(sorted(systems.items())):
        ks = [it["k"] for it in iterations]
        norms = [it["normalized_defect"] for it in iterations]
        ni = iterations[0]["newton_iter"]
        if report_step is None:
            report_step = iterations[0]["report_step"]

        color = colors[i % len(colors)]
        ax.semilogy(ks, norms, "o-", color=color, markersize=4, linewidth=1.5,
                     label=f"Newton {ni}")

    ax.set_xlabel("Iteration (k)", fontsize=12)
    ax.set_ylabel(r"$\|r_k\| / \|r_0\|$", fontsize=12)
    ax.set_title(
        f"Timestep {timestep}  (report step {report_step})",
        fontsize=12,
    )
    ax.grid(True, which="both", linestyle="--", alpha=0.5)
    ax.legend(fontsize=10, loc="best")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"Saved: {output_path}  ({len(systems)} linear systems)")


def log_id_from_path(filepath):
    """Extract the ID (filename without extension) from a file path."""
    return os.path.splitext(os.path.basename(filepath))[0]


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 plot-convergence-timestep.py <convergence_file> <timestep> [output_image]")
        sys.exit(1)

    convergence_file = sys.argv[1]
    timestep = int(sys.argv[2])
    lid = log_id_from_path(convergence_file)
    output_path = sys.argv[3] if len(sys.argv) > 3 else f"figures/{lid}_timestep_{timestep}.png"

    systems = load_timestep(convergence_file, timestep)
    if not systems:
        print(f"No data found for timestep={timestep}")
        sys.exit(1)

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    plot_convergence_timestep(systems, timestep, output_path)


if __name__ == "__main__":
    main()
