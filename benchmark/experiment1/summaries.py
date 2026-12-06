import glob
import os
import sys


def extract_all_summaries(log_files, output_file):
    """Extract summaries from all log files into a single output file."""

    os.makedirs(
        os.path.dirname(output_file) if os.path.dirname(output_file) else ".",
        exist_ok=True,
    )

    found = 0
    with open(output_file, "w") as out:
        for log_filepath in sorted(log_files):
            # Read log file
            with open(log_filepath, "r") as f:
                lines = f.readlines()

            # Find summary start
            summary_lines = []
            in_summary = False
            for line in lines:
                if "================    End of simulation     ===============" in line:
                    in_summary = True
                if in_summary:
                    summary_lines.append(line)

            if not summary_lines:
                print(f"WARNING: No summary found in {log_filepath}")
                continue

            # Write filename header + summary
            basename = os.path.basename(log_filepath)
            out.write(f"### {basename}\n")
            out.writelines(summary_lines)
            out.write("\n")

            found += 1
            print(f"Extracted: {basename}")

    print(f"\nDone: {found}/{len(log_files)} summaries saved to '{output_file}'")


def main():
    # Usage: python3 extract_summaries.py <log_dir> <model_prefix> [output_file]
    if len(sys.argv) < 3:
        print(
            "Usage: python3 extract_summaries.py <log_dir> <model_prefix> [output_file]"
        )
        print(
            "  Example: python3 extract_summaries.py logs/ SECTOR01 summaries/all_summaries.txt"
        )
        print("  Example: python3 extract_summaries.py logs/ NORNE")
        sys.exit(1)

    input_path = sys.argv[1]
    model_prefix = sys.argv[2]
    timestamp = sys.argv[3]
    output_file = (
        sys.argv[4]
        if len(sys.argv) > 4
        else f"summaries/{timestamp}_{model_prefix}_summaries.txt"
    )

    # Collect log files filtered by model prefix
    if os.path.isdir(input_path):
        log_files = glob.glob(
            os.path.join(input_path, f"{timestamp}_{model_prefix}*.log")
        )
        if not log_files:
            print(f"No .log files starting with '{model_prefix}' found in {input_path}")
            sys.exit(1)
    else:
        print(f"Input directory not found: {input_path}")
        sys.exit(1)

    print(f"Found {len(log_files)} log file(s) matching prefix '{model_prefix}':")
    for f in sorted(log_files):
        print(f"  {os.path.basename(f)}")
    print()

    extract_all_summaries(log_files, output_file)


if __name__ == "__main__":
    main()
