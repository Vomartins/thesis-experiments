"""Extract linear solver convergence data from OPM Flow simulation logs.

Parses verbosity=2 output to extract the Defect column for each linear solve,
computing the normalized residual ||r_k|| / ||r_0|| per iteration.

Usage:
    python3 extract-convergence.py <log_file> [output_file]

Example:
    python3 extract-convergence.py logs/0818011152_cpu_hypre.log
    python3 extract-convergence.py logs/0818011152_cpu_hypre.log convergence/custom.txt

If output_file is omitted, it defaults to convergence/<log_id>.txt where
log_id is the log filename without extension (e.g. 0818011152_cpu_hypre).

Output format (tab-separated):
    report_step  timestep  newton_iter  linear_system_id  k  defect  normalized_defect
"""

import os
import re
import sys


def extract_convergence(log_path, output_path):
    with open(log_path, "r") as f:
        lines = f.readlines()

    report_step = -1
    timestep = -1
    global_timestep = -1
    newton_iter = 0
    linear_system_id = 0
    records = []

    in_table = False
    current_defects = []

    for line in lines:
        stripped = line.strip()

        # Track report step changes
        rs_match = re.match(r"Report step\s+(\d+)/", stripped)
        if rs_match:
            report_step = int(rs_match.group(1))
            continue

        # Track timestep changes (resets per report step)
        ts_match = re.match(r"Starting time step (\d+),", stripped)
        if ts_match:
            timestep = int(ts_match.group(1))
            global_timestep += 1
            newton_iter = 0
            continue

        # Detect start of a linear solver iteration table
        if re.match(r"=== Dune::", stripped):
            in_table = False
            current_defects = []
            continue

        if stripped == "Iter          Defect            Rate":
            in_table = True
            continue

        # Parse iteration rows
        if in_table:
            row_match = re.match(
                r"\s*(\d+)\s+([\d.eE+\-]+)(?:\s+([\d.eE+\-]+))?", stripped
            )
            if row_match:
                k = int(row_match.group(1))
                defect = float(row_match.group(2))
                current_defects.append((k, defect))
                continue

            # End of table (any non-matching line, typically the === rate= summary)
            if current_defects:
                in_table = False
                r0 = current_defects[0][1]
                for k, defect in current_defects:
                    norm = defect / r0 if r0 != 0 else 0.0
                    records.append(
                        (report_step, global_timestep, newton_iter,
                         linear_system_id, k, defect, norm)
                    )
                linear_system_id += 1
                newton_iter += 1
                current_defects = []

    # Write output
    with open(output_path, "w") as f:
        f.write("report_step\ttimestep\tnewton_iter\tlinear_system_id\tk\tdefect\tnormalized_defect\n")
        for rec in records:
            f.write(
                f"{rec[0]}\t{rec[1]}\t{rec[2]}\t{rec[3]}\t"
                f"{rec[4]}\t{rec[5]:.8e}\t{rec[6]:.8e}\n"
            )

    # Summary
    n_systems = linear_system_id
    n_timesteps = global_timestep + 1 if global_timestep >= 0 else 0
    print(f"Extracted {n_systems} linear systems across {n_timesteps} timesteps ({report_step + 1} report steps)")
    print(f"Total iteration rows: {len(records)}")
    print(f"Output saved to: {output_path}")


def log_id_from_path(log_path):
    """Extract the log ID (filename without extension) from a log file path."""
    return os.path.splitext(os.path.basename(log_path))[0]


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 extract-convergence.py <log_file> [output_file]")
        print("Example: python3 extract-convergence.py logs/0818011152_cpu_hypre.log")
        sys.exit(1)

    log_file = sys.argv[1]
    lid = log_id_from_path(log_file)
    output_file = sys.argv[2] if len(sys.argv) > 2 else f"convergence/{lid}.txt"

    out_dir = os.path.dirname(output_file)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    extract_convergence(log_file, output_file)


if __name__ == "__main__":
    main()
