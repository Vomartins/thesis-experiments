import json
import os
import sys
from dataclasses import dataclass
from operator import add

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt


def plot_times_stages(
    versions,
    model,
    stage1_time,
    stage2_time,
    stage3_time,
    sup_title,
    image_title,
):

    # Create plot
    fig, ax = plt.subplots(figsize=(6, 5.5))

    label_fontsize = 12
    bar_width = 0.5

    bars1 = ax.bar(
        versions, stage1_time, width=bar_width, color="green", label="Stage 1"
    )
    bars2 = ax.bar(
        versions,
        stage2_time,
        width=bar_width,
        color="steelblue",
        bottom=stage1_time,
        label="Stage 2",
    )
    bars3 = ax.bar(
        versions,
        stage3_time,
        width=bar_width,
        color="crimson",
        bottom=list(map(add, stage1_time, stage2_time)),
        label="Stage 3",
    )

    # Label stage1 values — centered within the stage1 segment
    for bar, val in zip(bars1, stage1_time):
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() / 2,  # stays within the 1.2*ymax space
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    # Label stage2 values — centered within the stage2 segment
    for bar1, bar2, val in zip(bars1, bars2, stage2_time):
        bottom = bar1.get_height()  # top of stage1 = bottom of stage2
        top = bottom + bar2.get_height()  # top of stage2
        ax.text(
            bar2.get_x() + bar2.get_width() / 2,
            (bottom + top) / 2,  # vertical center of stage2 segment
            f"{val:.2f}",
            ha="center",
            va="center",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    # Label stage3 values — centered within the stage2 segment
    for bar1, bar2, bar3, val in zip(bars1, bars2, bars3, stage3_time):
        bottom = (
            bar1.get_height() + bar2.get_height()
        )  # top of stage2 = bottom of stage3
        top = bottom + bar3.get_height()  # top of stage3
        ax.text(
            bar3.get_x() + bar3.get_width() / 2,
            (bottom + top) / 2,  # vertical center of stage2 segment
            f"{val:.2f}",
            ha="center",
            va="center",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax * 1.2)

    for bar1, bar2, bar3, val1, val2, val3 in zip(
        bars1, bars2, bars3, stage1_time, stage2_time, stage3_time
    ):
        total = val1 + val2 + val3
        top = bar1.get_height() + bar2.get_height() + bar3.get_height()  # top of stage3
        ax.text(
            bar3.get_x() + bar3.get_width() / 2,
            top + ymax * 0.1,  # vertical center of stage2 segment
            f"{total:.2f}",
            ha="center",
            va="center",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    ax.set_title(f"{sup_title} ({model})", fontsize=label_fontsize)
    ax.tick_params(axis="y", left=False, labelleft=False)  # Hide ticks and labels
    ax.set_ylabel("")  # Remove y-axis label (optional)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=label_fontsize)
    ax.set_xticklabels(versions)

    # Adjust layout to make space
    plt.tight_layout()

    plt.savefig(f"figures/{image_title}_{model}.png")


def plot_bar_chart(
    versions, model, total_ite, wasted_ite, label1, label2, sup_title, image_title
):

    good_ite = [t - w for t, w in zip(total_ite, wasted_ite)]

    # Create plot
    fig, ax = plt.subplots(figsize=(6, 5.5))

    label_fontsize = 12
    bar_width = 0.5

    bars1 = ax.bar(versions, good_ite, width=bar_width, color="limegreen", label=label1)
    bars2 = ax.bar(
        versions,
        wasted_ite,
        width=bar_width,
        color="red",
        bottom=good_ite,
        label=label2,
    )

    # Custom x-axis labels
    ax.set_xticklabels([f"{v}" for v in versions], fontsize=label_fontsize)

    # Label stage1 values — centered within the stage1 segment
    for bar, val in zip(bars1, good_ite):
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() / 2,  # stays within the 1.2*ymax space
            # f'{val:.2f}',
            f"{val}",
            ha="center",
            va="bottom",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    # Label stage2 values — centered within the stage2 segment
    for bar1, bar2, val in zip(bars1, bars2, wasted_ite):
        bottom = bar1.get_height()  # top of stage1 = bottom of stage2
        top = bottom + bar2.get_height()  # top of stage2
        ax.text(
            bar2.get_x() + bar2.get_width() / 2,
            (bottom + top) / 2,  # vertical center of stage2 segment
            f"{val}",
            ha="center",
            va="center",
            fontsize=label_fontsize,
            color="white",
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2, foreground="black")],
        )

    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax + 175)

    ax.set_title(f"{sup_title} ({model})", fontsize=label_fontsize)
    ax.tick_params(axis="y", left=False, labelleft=False)  # Hide ticks and labels
    ax.set_ylabel("")  # Remove y-axis label (optional)
    ax.legend(fontsize=label_fontsize)

    # Add the figure description using suptitle and adjusting y
    # fig.suptitle(f"SECTOR01_MSW1 Model", y=0.05, fontsize=14)

    # Adjust layout to make space
    plt.tight_layout(rect=[0, 0.08, 1, 1])  # Adjust bottom and top margins

    plt.savefig(f"figures/{image_title}_{model}.png")


@dataclass
class SolverTimes:
    model: str
    well_solvers: list[str]
    simulation_time: list[float]
    stage1_time: list[float]
    stage2_well_time: list[float]
    stage2_res_time: list[float]
    stage2_time: list[float]
    stage3_time: list[float]
    sup_title: str
    image_title: str


@dataclass
class IterationData:
    model: str
    ite_type: str
    well_solvers: list[str]
    total_ite: list[int]
    wasted_ite: list[int]
    sup_title: str
    image_title: str


identifier = sys.argv[1]
model = sys.argv[2]
file_path = f"db/{identifier}_{model}_summaries.json"

if not os.path.exists(file_path):
    print(f"Error: File {file_path} not found.")
    sys.exit(1)

if os.path.getsize(file_path) == 0:
    print(f"Error: File {file_path} is empty.")
    sys.exit(1)

with open(file_path, "r") as file:
    all_data = json.load(file)

# Filter out default (base case) records — only plot system_cpr variants
data = [d for d in all_data if d.get("well_solver") not in ("default", None)]

num_well_solvers = len(data) // 3
print(num_well_solvers)

times = []
iterations = []
iterations_types = ["linearizations", "newton", "linear"]
for i in range(num_well_solvers):
    well_solvers = []
    simulation_time = []
    stage1_time = []
    stage2_well_time = []
    stage2_res_time = []
    stage3_time = []
    newton_good = []
    newton_bad = []
    linear_good = []
    linear_bad = []
    linearizations_good = []
    linearizations_bad = []

    for j in range(3):
        well_solvers.append(data[i * num_well_solvers + j]["well_solver"])
        simulation_time.append(data[i * num_well_solvers + j]["simulation_time_s"])
        stage1_time.append(data[i * num_well_solvers + j]["stage1_time_s"])
        stage2_well_time.append(data[i * num_well_solvers + j]["stage2_well_time_s"])
        stage2_res_time.append(data[i * num_well_solvers + j]["stage2_res_time_s"])
        stage3_time.append(data[i * num_well_solvers + j]["stage3_time_s"])
        newton_bad.append(data[i * num_well_solvers + j]["newton_iters_wasted"])
        linear_bad.append(data[i * num_well_solvers + j]["linear_iters_wasted"])
        linearizations_bad.append(
            data[i * num_well_solvers + j]["linearizations_wasted"]
        )
        newton_good.append(data[i * num_well_solvers + j]["newton_iters_good"])
        linear_good.append(data[i * num_well_solvers + j]["linear_iters_good"])
        linearizations_good.append(
            data[i * num_well_solvers + j]["linearizations_good"]
        )

    times.append(
        SolverTimes(
            model=model,
            well_solvers=well_solvers,
            simulation_time=simulation_time,
            stage1_time=stage1_time,
            stage2_well_time=stage2_well_time,
            stage2_res_time=stage2_res_time,
            stage2_time=[x + y for x, y in zip(stage2_well_time, stage2_res_time)],
            stage3_time=stage3_time,
            sup_title=f"System CPR Stage Times (s) - {data[i * num_well_solvers]['solver']}",
            image_title=f"{identifier}_times_{data[i * num_well_solvers]['solver']}",
        )
    )

    iterations.append(
        IterationData(
            model=model,
            ite_type="newton",
            well_solvers=well_solvers,
            total_ite=newton_good,
            wasted_ite=newton_bad,
            sup_title=f"System CPR Newton Iterations - {data[i * num_well_solvers]['solver']}",
            image_title=f"{identifier}_newton_{data[i * num_well_solvers]['solver']}",
        )
    )

    iterations.append(
        IterationData(
            model=model,
            ite_type="linear",
            well_solvers=well_solvers,
            total_ite=linear_good,
            wasted_ite=linear_bad,
            sup_title=f"System CPR Linear Iterations - {data[i * num_well_solvers]['solver']}",
            image_title=f"{identifier}_linear_{data[i * num_well_solvers]['solver']}",
        )
    )

    iterations.append(
        IterationData(
            model=model,
            ite_type="linearizations",
            well_solvers=well_solvers,
            total_ite=linearizations_good,
            wasted_ite=linearizations_bad,
            sup_title=f"System CPR Linearizations - {data[i * num_well_solvers]['solver']}",
            image_title=f"{identifier}_linearizations_{data[i * num_well_solvers]['solver']}",
        )
    )

# for i in range(len(times)):
#     print(times[i])
#     print("\n")

# for i in range(len(iterations)):
#     print(iterations[i])
#     print("\n")

for i in range(len(times)):
    plot_times_stages(
        times[i].well_solvers,
        times[i].model,
        times[i].stage1_time,
        times[i].stage2_time,
        times[i].stage3_time,
        times[i].sup_title,
        times[i].image_title,
    )

for i in range(len(iterations)):
    plot_bar_chart(
        iterations[i].well_solvers,
        iterations[i].model,
        iterations[i].total_ite,
        iterations[i].wasted_ite,
        "Good Iterations",
        "Wasted Iterations",
        iterations[i].sup_title,
        iterations[i].image_title,
    )
