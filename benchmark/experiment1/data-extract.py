import csv
import json
import os
import re
import sys


def parse_time_wasted(line):
    """Extract time and wasted percentage from a line like '4.92 s (Wasted: 0.0 s; 0.0%)'"""
    time_match = re.search(r"(\d+\.?\d*)\s*s", line)
    wasted_match = re.search(r"Wasted:\s*(\d+\.?\d*)\s*s;\s*(\d+\.?\d*)%", line)

    time_val = float(time_match.group(1)) if time_match else None
    wasted_s = float(wasted_match.group(1)) if wasted_match else None
    wasted_pct = float(wasted_match.group(2)) if wasted_match else None

    return time_val, wasted_s, wasted_pct


def parse_iterations(line):
    """Extract good, wasted, and wasted% from a line like '608  (Wasted: 0; 0.0%)'"""
    nums = re.findall(r"(\d+)", line)
    pct = re.search(r"(\d+\.?\d*)%", line)

    good = int(nums[0]) if len(nums) > 0 else None
    wasted = int(nums[1]) if len(nums) > 1 else None
    wasted_pct = float(pct.group(1)) if pct else None

    return good, wasted, wasted_pct


def parse_config_from_filename(filename, benchmark_type):
    """Extract solver and well_solver from filename like SECTOR01_MSW1_flexgmres_umfpack.log"""
    # Remove extension
    name = filename.replace(".log", "").replace(".txt", "")
    parts = name.split("_")

    # Known solver names
    solvers = {"bicgstab", "gmres", "flexgmres", "fgmres"}

    if benchmark_type == "1":
        well_types = {"umfpack", "dilu", "ilu0"}
    elif benchmark_type == "2":
        well_types = {"bicgstab", "gmres", "flexgmres"}
    else:
        well_types = {}

    solver = None
    well = None
    is_default = False
    model_parts = []

    for part in parts:
        if part.lower() == "default":
            is_default = True
            continue
        if part.lower() in solvers:
            solver = part.lower()
        if not is_default and part.lower() in well_types:
            well = part.lower()
        if solver is None:  # still in model name
            model_parts.append(part)

    if is_default:
        well = "default"

    model = "_".join(model_parts)
    return model, solver, well


def parse_summary_block(filename, lines, benchmark_type):
    """Parse a single simulation summary block into a dict."""

    model, solver, well_solver = parse_config_from_filename(filename, benchmark_type)

    record = {
        "filename": filename,
        "model": model,
        "solver": solver,
        "well_solver": well_solver,
        # Timing
        "setup_time_s": None,
        "deck_input_time_s": None,
        "simulation_time_s": None,
        "num_timesteps": None,
        "assembly_time_s": None,
        "assembly_wasted_s": None,
        "assembly_wasted_pct": None,
        "well_assembly_time_s": None,
        "well_assembly_wasted_s": None,
        "well_assembly_wasted_pct": None,
        "linear_solve_time_s": None,
        "linear_solve_wasted_s": None,
        "linear_solve_wasted_pct": None,
        "linear_setup_time_s": None,
        "linear_setup_wasted_s": None,
        "linear_setup_wasted_pct": None,
        "stage1_time_s": None,
        "stage1_wasted_s": None,
        "stage1_wasted_pct": None,
        "stage2_well_time_s": None,
        "stage2_well_wasted_s": None,
        "stage2_well_wasted_pct": None,
        "stage2_res_time_s": None,
        "stage2_res_wasted_s": None,
        "stage2_res_wasted_pct": None,
        "stage3_time_s": None,
        "stage3_wasted_s": None,
        "stage3_wasted_pct": None,
        "props_update_time_s": None,
        "props_update_wasted_s": None,
        "props_update_wasted_pct": None,
        "pre_post_step_time_s": None,
        "pre_post_step_wasted_s": None,
        "pre_post_step_wasted_pct": None,
        "output_write_time_s": None,
        # Iterations
        "linearizations_good": None,
        "linearizations_wasted": None,
        "linearizations_wasted_pct": None,
        "newton_iters_good": None,
        "newton_iters_wasted": None,
        "newton_iters_wasted_pct": None,
        "linear_iters_good": None,
        "linear_iters_wasted": None,
        "linear_iters_wasted_pct": None,
    }

    for line in lines:
        l = line.strip()

        if l.startswith("Number of timesteps"):
            m = re.search(r"(\d+)", l)
            if m:
                record["num_timesteps"] = int(m.group(1))

        elif l.startswith("Setup time"):
            t, _, _ = parse_time_wasted(l)
            record["setup_time_s"] = t

        elif l.startswith("Deck input"):
            t, _, _ = parse_time_wasted(l)
            record["deck_input_time_s"] = t

        elif l.startswith("Simulation time"):
            t, _, _ = parse_time_wasted(l)
            record["simulation_time_s"] = t

        elif l.startswith("Assembly time"):
            t, w, p = parse_time_wasted(l)
            record["assembly_time_s"] = t
            record["assembly_wasted_s"] = w
            record["assembly_wasted_pct"] = p

        elif l.startswith("Well assembly"):
            t, w, p = parse_time_wasted(l)
            record["well_assembly_time_s"] = t
            record["well_assembly_wasted_s"] = w
            record["well_assembly_wasted_pct"] = p

        elif l.startswith("Linear solve time"):
            t, w, p = parse_time_wasted(l)
            record["linear_solve_time_s"] = t
            record["linear_solve_wasted_s"] = w
            record["linear_solve_wasted_pct"] = p

        elif l.startswith("Linear setup"):
            t, w, p = parse_time_wasted(l)
            record["linear_setup_time_s"] = t
            record["linear_setup_wasted_s"] = w
            record["linear_setup_wasted_pct"] = p

        elif l.startswith("Stage 1 time"):
            t, w, p = parse_time_wasted(l)
            record["stage1_time_s"] = t
            record["stage1_wasted_s"] = w
            record["stage1_wasted_pct"] = p

        elif l.startswith("well time"):
            t, w, p = parse_time_wasted(l)
            record["stage2_well_time_s"] = t
            record["stage2_well_wasted_s"] = w
            record["stage2_well_wasted_pct"] = p

        elif l.startswith("res time"):
            t, w, p = parse_time_wasted(l)
            record["stage2_res_time_s"] = t
            record["stage2_res_wasted_s"] = w
            record["stage2_res_wasted_pct"] = p

        elif l.startswith("Stage 3 time"):
            t, w, p = parse_time_wasted(l)
            record["stage3_time_s"] = t
            record["stage3_wasted_s"] = w
            record["stage3_wasted_pct"] = p

        elif l.startswith("Props/update time"):
            t, w, p = parse_time_wasted(l)
            record["props_update_time_s"] = t
            record["props_update_wasted_s"] = w
            record["props_update_wasted_pct"] = p

        elif l.startswith("Pre/post step"):
            t, w, p = parse_time_wasted(l)
            record["pre_post_step_time_s"] = t
            record["pre_post_step_wasted_s"] = w
            record["pre_post_step_wasted_pct"] = p

        elif l.startswith("Output write time"):
            t, _, _ = parse_time_wasted(l)
            record["output_write_time_s"] = t

        elif l.startswith("Overall Linearizations"):
            g, w, p = parse_iterations(l)
            record["linearizations_good"] = g
            record["linearizations_wasted"] = w
            record["linearizations_wasted_pct"] = p

        elif l.startswith("Overall Newton Iterations"):
            g, w, p = parse_iterations(l)
            record["newton_iters_good"] = g
            record["newton_iters_wasted"] = w
            record["newton_iters_wasted_pct"] = p

        elif l.startswith("Overall Linear Iterations"):
            g, w, p = parse_iterations(l)
            record["linear_iters_good"] = g
            record["linear_iters_wasted"] = w
            record["linear_iters_wasted_pct"] = p

    return record


def parse_summaries_file(filepath, benchmark_type):
    """Parse a summaries file containing multiple simulation blocks."""

    with open(filepath, "r") as f:
        content = f.read()

    # Split on ### filename headers
    blocks = re.split(r"^### (.+)$", content, flags=re.MULTILINE)

    # blocks = ['', filename1, content1, filename2, content2, ...]
    records = []
    for i in range(1, len(blocks), 2):
        filename = blocks[i].strip()
        block_lines = blocks[i + 1].strip().splitlines()
        record = parse_summary_block(filename, block_lines, benchmark_type)
        records.append(record)
        print(f"Parsed: {filename}")

    return records


def save_csv(records, output_path):
    if not records:
        return
    os.makedirs(
        os.path.dirname(output_path) if os.path.dirname(output_path) else ".",
        exist_ok=True,
    )
    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f"CSV saved:  {output_path}")


def save_json(records, output_path):
    os.makedirs(
        os.path.dirname(output_path) if os.path.dirname(output_path) else ".",
        exist_ok=True,
    )
    with open(output_path, "w") as f:
        json.dump(records, f, indent=2)
    print(f"JSON saved: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 build_database.py <summaries_file> [output_stem]")
        print(
            "  Example: python3 build_database.py summaries/SECTOR01_summaries.txt db/SECTOR01"
        )
        print("  Outputs: <output_stem>.csv and <output_stem>.json")
        sys.exit(1)

    benchmark_type = sys.argv[1]
    summaries_file = sys.argv[2]
    if not os.path.isfile(summaries_file):
        print(f"File not found: {summaries_file}")
        sys.exit(1)

    # Default output stem from input filename
    default_stem = os.path.splitext(summaries_file)[0]
    output_stem = sys.argv[3] if len(sys.argv) > 3 else default_stem

    records = parse_summaries_file(summaries_file, benchmark_type)

    if not records:
        print("No records parsed.")
        sys.exit(1)

    # save_csv(records, output_stem + ".csv")
    save_json(records, output_stem + ".json")

    print(f"\nDone: {len(records)} records parsed.")


if __name__ == "__main__":
    main()
