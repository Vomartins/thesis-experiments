import json
import os
import sys

import matplotlib.pyplot as plt


def make_row_label(record):
    well_solver = record.get("well_solver", "?")
    if well_solver in ("default", None):
        return "default"
    return well_solver


def build_table(data, model, identifier, solver_name):
    row_labels = []
    table_data = []

    for record in data:
        row_labels.append(make_row_label(record))

        sim_time = record.get("simulation_time_s")
        lin_time = record.get("linear_solve_time_s")
        newton_good = record.get("newton_iters_good")
        newton_wasted = record.get("newton_iters_wasted")
        linear_good = record.get("linear_iters_good")
        linear_wasted = record.get("linear_iters_wasted")

        table_data.append([
            f"{sim_time:.2f} s" if sim_time is not None else "—",
            f"{lin_time:.2f} s" if lin_time is not None else "—",
            f"{newton_good} ({newton_wasted})" if newton_good is not None else "—",
            f"{linear_good} ({linear_wasted})" if linear_good is not None else "—",
        ])

    col_labels = [
        "Simulation\nTime",
        "Linear Solver\nTime",
        "Newton\nIterations",
        "Linear\nIterations",
    ]

    n_rows = len(table_data)
    fig_height = max(2.0, 0.5 + 0.45 * n_rows)
    fig, ax = plt.subplots(figsize=(7, fig_height))
    ax.axis("off")

    table = ax.table(
        cellText=table_data,
        rowLabels=row_labels,
        colLabels=col_labels,
        cellLoc="center",
        rowLoc="center",
        loc="center",
    )

    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.0, 1.6)

    # Make header row taller
    for j in range(len(col_labels)):
        table[0, j].set_height(table[0, j].get_height() * 1.8)

    # Style header row
    for j in range(len(col_labels)):
        cell = table[0, j]
        cell.set_facecolor("#2c3e50")
        cell.set_text_props(color="white", fontweight="bold")

    # Style row labels
    for i in range(n_rows):
        cell = table[i + 1, -1]
        cell.set_facecolor("#ecf0f1")
        cell.set_text_props(fontweight="bold")

    # Alternate row colors
    for i in range(n_rows):
        color = "#ffffff" if i % 2 == 0 else "#f7f9fa"
        for j in range(len(col_labels)):
            table[i + 1, j].set_facecolor(color)

    display_name = {"bicgstab": "BiCGStab", "gmres": "GMRes", "flexgmres": "FlexGMRes"}
    title = display_name.get(solver_name, solver_name)
    ax.set_title(f"{title} — {model}", fontsize=13, fontweight="bold", pad=12)

    plt.tight_layout()
    output_path = f"figures/{identifier}_table_{solver_name}_{model}.png"
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 data-table.py <identifier> <model>")
        print("  Example: python3 data-table.py 20260416_215522 SECTOR01_MSW1")
        sys.exit(1)

    identifier = sys.argv[1]
    model = sys.argv[2]
    file_path = f"db/{identifier}_{model}_summaries.json"

    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found.")
        sys.exit(1)

    with open(file_path, "r") as f:
        data = json.load(f)

    if not data:
        print("No records found.")
        sys.exit(1)

    os.makedirs("figures", exist_ok=True)

    # Group records by solver
    by_solver = {}
    for record in data:
        solver = record.get("solver", "unknown")
        by_solver.setdefault(solver, []).append(record)

    for solver_name, records in by_solver.items():
        # Put default row first
        records.sort(key=lambda r: 0 if r.get("well_solver") in ("default", None) else 1)
        build_table(records, model, identifier, solver_name)


if __name__ == "__main__":
    main()
