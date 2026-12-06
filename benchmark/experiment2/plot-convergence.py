"""Plot the convergence curve for a single linear system from a convergence database.

Usage:
    python3 plot-convergence.py <convergence_file> <linear_system_id> [output_image]

Example:
    python3 plot-convergence.py convergence/ID_cpu_hypre.txt 42
    python3 plot-convergence.py convergence/ID_cpu_hypre.txt 42 figures/custom.png

If output_image is omitted, defaults to figures/<log_id>_system_<id>.png
where log_id is derived from the convergence filename.
"""

import csv
import os
import sys

import matplotlib.pyplot as plt
import numpy as np


def load_system(filepath, system_id):
    """Load iteration data for a single linear system."""
    iterations = []
    with open(filepath, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if int(row["linear_system_id"]) == system_id:
                iterations.append({
                    "k": int(row["k"]),
                    "defect": float(row["defect"]),
                    "normalized_defect": float(row["normalized_defect"]),
                    "report_step": int(row["report_step"]),
                    "timestep": int(row["timestep"]),
                    "newton_iter": int(row["newton_iter"]),
                })
    return iterations


def plot_convergence(iterations, system_id, output_path):
    ks = [it["k"] for it in iterations]
    norms = [it["normalized_defect"] for it in iterations]
    it_range = np.array(ks)
    rho_E = 2.074993e-01
    norm_E = 0.3792173

    values_rho = []
    values_norm_E = []

    rs = iterations[0]["report_step"]
    ts = iterations[0]["timestep"]
    ni = iterations[0]["newton_iter"]

    print("\n----------------- ||E^k||  -----------------")
    print(f"{'k':>3} {'||r_k||/||r_0||':>14} {'||E||^k':>14} {'rho(E)^k':>14}")

    for k in range(0, len(iterations)):
        values_rho.append(rho_E**k)
        values_norm_E.append(norm_E**k)
        print(f"{k:>3} {norms[k]:>14.6e} "
              f"{values_norm_E[k]:>14.6e}"
              f"{values_rho[k]:>14.6e}")

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.semilogy(ks, norms, "o-", color="steelblue", markersize=5, linewidth=1.5)
    ax.semilogy(it_range, values_rho, "o-", color="darkred", markersize=5, linewidth=1.5)
    ax.semilogy(it_range, values_norm_E, "o-", color="red", markersize=5, linewidth=1.5)

    ax.set_xlabel("Iteration (k)", fontsize=12)
    ax.set_ylabel(r"$\|r_k\| / \|r_0\|$", fontsize=12)
    ax.set_title(
        f"Linear System {system_id}  "
        f"(report step {rs}, timestep {ts}, Newton iter {ni})",
        fontsize=12,
    )
    ax.grid(True, which="both", linestyle="--", alpha=0.5)
    ax.set_xticks(ks)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"Saved: {output_path}")


def log_id_from_path(filepath):
    """Extract the ID (filename without extension) from a file path."""
    return os.path.splitext(os.path.basename(filepath))[0]


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 plot-convergence.py <convergence_file> <linear_system_id> [output_image]")
        sys.exit(1)

    convergence_file = sys.argv[1]
    system_id = int(sys.argv[2])
    lid = log_id_from_path(convergence_file)
    output_path = sys.argv[3] if len(sys.argv) > 3 else f"figures/{lid}_system_{system_id}.png"

    iterations = load_system(convergence_file, system_id)
    if not iterations:
        print(f"No data found for linear_system_id={system_id}")
        sys.exit(1)

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    plot_convergence(iterations, system_id, output_path)


if __name__ == "__main__":
    main()
