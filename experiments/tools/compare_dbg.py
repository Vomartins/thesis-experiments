#!/usr/bin/env python3
"""Compare oil, gas, and water production rates from OPM Flow .DBG files.

Usage:
    python3 compare_dbg.py <results/.../<id>> [--ref CONFIG] [--acc cpu|gpu] [--rep K]

For every deck of the run directory (made by run.sh), reads
<deck>/<config>_<acc>_r<K>/*.DBG of every config, compares each with the
reference config (default: the cprw config if there is one, else the first
config) and produces:
  1. A console summary of maximum absolute and relative differences.
  2. Comparison and difference plots (one per well) in <deck>/compare_<acc>/.
"""

import argparse
import re
import sys
from pathlib import Path
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------
@dataclass
class WellReport:
    """Production rates for a single well at a single report step."""
    oil_rate: float   # SCM/DAY
    water_rate: float # SCM/DAY
    gas_rate: float   # RCM/DAY


@dataclass
class ReportStep:
    """Data for one report step."""
    step: int
    days: float
    date: str
    wells: dict  # well_name -> WellReport


@dataclass
class DBGData:
    """All production report data extracted from a single .DBG file."""
    filepath: str
    label: str
    steps: list = field(default_factory=list)  # list of ReportStep


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

# Header: "  REPORT    2    01 Mar 2000  *"
_REPORT_HDR_RE = re.compile(
    r"REPORT\s+(\d+)\s+(\d{2}\s+\w+\s+\d{4})"
)

# Wells/field line: "  WELLS    AT       60  DAYS *"
_WELLS_AT_RE = re.compile(
    r"WELLS\s+AT\s+([\d.]+)\s+DAYS"
)

# Production report separator
_PROD_REPORT_RE = re.compile(r"=+ PRODUCTION REPORT =+")

# Data row – well-level (not BLOCK rows):
#   :A1H     : 10,  7    :ORAT:     4000.0:      345.7:   265389.6: ...
#   :FIELD   :           :    :     6500.0:      346.5:   431258.1: ...
# We capture: name, oil, water, gas
_WELL_ROW_RE = re.compile(
    r"^:([\w-]+)\s*:"        # well name (may contain hyphens)
    r"[^:]*:"                # location
    r"[^:]*:"                # ctrl mode
    r"\s*([\d.]+):"          # oil rate
    r"\s*([\d.]+):"          # water rate
    r"\s*([\d.]+):"          # gas rate
)

# Block-level row to skip
_BLOCK_ROW_RE = re.compile(r"^:\s+BLOCK")

# Table end
_TABLE_END_RE = re.compile(r"^\s*:-+:")


def parse_dbg(filepath: str, label: str | None = None) -> DBGData:
    """Parse production reports from a .DBG file."""
    path = Path(filepath)
    if label is None:
        label = path.stem

    data = DBGData(filepath=str(path), label=label)

    with open(path) as f:
        lines = f.readlines()

    i = 0
    n = len(lines)
    current_days = None
    current_step = None
    current_date = None

    while i < n:
        line = lines[i]

        # Capture days from "WELLS AT ... DAYS"
        m = _WELLS_AT_RE.search(line)
        if m:
            current_days = float(m.group(1))

        # Capture report step number and date
        m = _REPORT_HDR_RE.search(line)
        if m:
            current_step = int(m.group(1))
            current_date = m.group(2).strip()

        # Production report table
        if _PROD_REPORT_RE.search(line):
            # Skip header lines (3 lines + separator)
            i += 4
            wells = {}
            while i < n:
                row = lines[i].strip()
                if not row or _TABLE_END_RE.match(row):
                    break
                if _BLOCK_ROW_RE.match(row):
                    i += 1
                    continue
                m = _WELL_ROW_RE.match(row)
                if m:
                    name = m.group(1)
                    # Skip aggregate rows (FIELD, PROD, INJE)
                    if name not in ("PROD", "INJE"):
                        wells[name] = WellReport(
                            oil_rate=float(m.group(2)),
                            water_rate=float(m.group(3)),
                            gas_rate=float(m.group(4)),
                        )
                i += 1

            if wells and current_step is not None:
                data.steps.append(ReportStep(
                    step=current_step,
                    days=current_days if current_days is not None else 0.0,
                    date=current_date or "",
                    wells=wells,
                ))
            i += 1
            continue

        i += 1

    return data


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

DISPLAY_LABELS = {
    "cprw_paroverilu0_amg_gmres40": "CPRW (OPM default)",
    "syscpr_dilu_hypre_umfpack_gmres40": "System CPR, exact well solve",
    "syscpr_dilu_hypre_loopilu0m3_gmres40": "System CPR, 3 ILU0 well sweeps",
    "syscpr_dilu_hypre_loopilu0m10_gmres40": "System CPR, 10 ILU0 well sweeps",
}


def _display_label(label: str) -> str:
    """Map internal label to display name for plots."""
    return DISPLAY_LABELS.get(label, label)


def compare(datasets: list[DBGData], output_dir: Path):
    """Compare production rates across datasets and produce plots + summary."""
    if len(datasets) < 2:
        print("Need at least two DBG files to compare.")
        sys.exit(1)

    ref = datasets[0]
    others = datasets[1:]

    # Collect all well names (excluding FIELD)
    all_wells = set()
    for ds in datasets:
        for step in ds.steps:
            for wname in step.wells:
                if wname != "FIELD":
                    all_wells.add(wname)
    all_wells = sorted(all_wells)

    # Build time-series per dataset per well
    phases = ["oil_rate", "water_rate", "gas_rate"]
    phase_labels = {"oil_rate": "Oil Rate (SCM/DAY)",
                    "water_rate": "Water Rate (SCM/DAY)",
                    "gas_rate": "Gas Rate (RCM/DAY)"}

    # Include FIELD in the wells to plot
    wells_to_plot = ["FIELD"] + all_wells

    # Print summary header
    print(f"\nReference: {ref.label}  ({len(ref.steps)} report steps)")
    for o in others:
        print(f"Compare:   {o.label}  ({len(o.steps)} report steps)")
    print()

    # For each comparison dataset, compute max abs/rel diff per well per phase
    for other in others:
        print(f"=== {ref.label}  vs  {other.label} ===")
        print(f"{'Well':<12} {'Phase':<25} {'MaxAbsDiff':>12} {'MaxRelDiff%':>12} "
              f"{'AtStep':>8}")
        print("-" * 75)

        # Build step -> index maps
        ref_by_step = {s.step: s for s in ref.steps}
        oth_by_step = {s.step: s for s in other.steps}
        common_steps = sorted(set(ref_by_step) & set(oth_by_step))

        for wname in wells_to_plot:
            for phase in phases:
                max_abs = 0.0
                max_rel = 0.0
                worst_step = 0
                for st in common_steps:
                    r_well = ref_by_step[st].wells.get(wname)
                    o_well = oth_by_step[st].wells.get(wname)
                    if r_well is None or o_well is None:
                        continue
                    rv = getattr(r_well, phase)
                    ov = getattr(o_well, phase)
                    ad = abs(rv - ov)
                    rd = abs(rv - ov) / max(abs(rv), 1e-15) * 100.0
                    if ad > max_abs:
                        max_abs = ad
                        max_rel = rd
                        worst_step = st
                print(f"{wname:<12} {phase_labels[phase]:<25} "
                      f"{max_abs:>12.4f} {max_rel:>11.4f}% {worst_step:>8}")

        print()

    # -----------------------------------------------------------------------
    # Plots
    # -----------------------------------------------------------------------
    output_dir.mkdir(parents=True, exist_ok=True)

    for wname in wells_to_plot:
        fig, axes = plt.subplots(3, 1, figsize=(6, 9), sharex=True)
        fig.suptitle(wname, fontsize=14)

        for ax, phase, ylabel in zip(
            axes, phases,
            ["Oil Rate (SCM/DAY)", "Water Rate (SCM/DAY)", "Gas Rate (RCM/DAY)"]
        ):
            for ds in datasets:
                days = []
                vals = []
                for step in ds.steps:
                    w = step.wells.get(wname)
                    if w is not None:
                        days.append(step.days)
                        vals.append(getattr(w, phase))
                if vals:
                    ax.plot(days, vals, marker=".", markersize=3,
                            label=_display_label(ds.label))
            ax.set_ylabel(ylabel)
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3)

        axes[-1].set_xlabel("Time (days)")
        plt.tight_layout()
        fname = output_dir / f"{wname}.png"
        fig.savefig(fname, dpi=150)
        plt.close(fig)
        print(f"Saved {fname}")

    # Difference plots
    for other in others:
        ref_by_step = {s.step: s for s in ref.steps}
        oth_by_step = {s.step: s for s in other.steps}
        common_steps = sorted(set(ref_by_step) & set(oth_by_step))

        for wname in wells_to_plot:
            fig, axes = plt.subplots(3, 1, figsize=(6, 9), sharex=True)
            fig.suptitle(f"Difference: {wname}  ({_display_label(ref.label)} - {_display_label(other.label)})",
                         fontsize=14)

            for ax, phase, ylabel in zip(
                axes, phases,
                ["Oil Rate diff", "Water Rate diff", "Gas Rate diff"]
            ):
                days = []
                diffs = []
                for st in common_steps:
                    rw = ref_by_step[st].wells.get(wname)
                    ow = oth_by_step[st].wells.get(wname)
                    if rw is not None and ow is not None:
                        days.append(ref_by_step[st].days)
                        diffs.append(getattr(rw, phase) - getattr(ow, phase))
                if diffs:
                    ax.plot(days, diffs, marker=".", markersize=3, color="red")
                    ax.axhline(0, color="black", linewidth=0.5)
                ax.set_ylabel(ylabel)
                ax.grid(True, alpha=0.3)

            axes[-1].set_xlabel("Time (days)")
            plt.tight_layout()
            diff_dir = output_dir / "diffs"
            diff_dir.mkdir(exist_ok=True)
            safe_label = other.label.replace("/", "_")
            fname = diff_dir / f"{wname}_vs_{safe_label}.png"
            fig.savefig(fname, dpi=150)
            plt.close(fig)
            print(f"Saved {fname}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compare oil/gas/water production rates from OPM Flow .DBG files."
    )
    parser.add_argument("run_dir", type=Path, help="results/<group>/<experiment>/<id>")
    parser.add_argument("--ref", help="reference config (default: cprw_*, else the first)")
    parser.add_argument("--acc", default="cpu", choices=["cpu", "gpu"])
    parser.add_argument("--rep", type=int, default=1)
    args = parser.parse_args()

    for deck_dir in sorted(d for d in args.run_dir.iterdir() if d.is_dir()):
        suffix = f"_{args.acc}_r{args.rep}"
        runs = {r.name[: -len(suffix)]: r for r in sorted(deck_dir.glob(f"*{suffix}"))}
        if not runs:
            continue
        ref = args.ref or next((c for c in runs if c.startswith("cprw")), next(iter(runs)))
        if ref not in runs:
            sys.exit(f"{deck_dir.name}: reference config {ref} not found")
        datasets = []
        for config in [ref] + [c for c in runs if c != ref]:
            dbg = sorted(runs[config].glob("*.DBG"))
            if not dbg:
                print(f"WARNING: no DBG file in {runs[config]}, skipping.")
                continue
            print(f"Parsing {dbg[0]} ...")
            ds = parse_dbg(str(dbg[0]), label=config)
            print(f"  Found {len(ds.steps)} report steps, "
                  f"wells: {sorted({w for s in ds.steps for w in s.wells if w != 'FIELD'})}")
            datasets.append(ds)
        if len(datasets) < 2 or datasets[0].label != ref:
            print(f"ERROR: {deck_dir.name}: need the reference and at least one other DBG file.")
            sys.exit(1)
        output_dir = deck_dir / f"compare_{args.acc}"
        output_dir.mkdir(exist_ok=True)
        compare(datasets, output_dir)


if __name__ == "__main__":
    main()
