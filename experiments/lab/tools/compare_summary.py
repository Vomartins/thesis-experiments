#!/usr/bin/env python3
"""Compare the production of each config with a reference, from the summary files.

Usage:
    python3 compare_summary.py <results/.../<id>> [--ref CONFIG | --pair REF=GLOB...]
                               [--acc cpu|gpu] [--rep K] [--tol PCT] [--same-steps]
                               [--pressure]
    python3 compare_summary.py <results/.../<id>> --cpu-gpu [--configs GLOB] [--rep K]
                               [--tol PCT] [--same-steps] [--pressure]

For every deck of the run directory (made by run.sh), reads
<deck>/<config>_<acc>_r<K>/*.SMSPEC of every config with opm-common's `summary`
tool (env SUMMARY, default ../opm-common/build/bin/summary). The reference is the
cprw config if there is one, else the first config. With --pair (repeatable),
only the configs matching GLOB are compared, each against REF. With --cpu-gpu,
the GPU run of each config (with --configs, of those matching GLOB) is compared
against its CPU run.

Compared: cumulative oil, water and gas production and water and gas injection
(F?PT, F?IT, and W?PT:<well>, W?IT:<well>) at every report step. The
difference of a well is divided by the field cumulative of the same quantity,
so wells that produce almost nothing do not dominate; a deck without field
cumulatives (e.g. SPE1) uses the sum of its wells. With --pressure, also the
field and block pressures (FPR, BPR:<i,j,k>), each difference divided by the
reference pressure; a deck without wells (e.g. SPE1CASE2_NOWELLS) has only
these.

Pass: every cumulative difference at the last report step is within --tol
percent (default 0.1). The largest difference over all report steps is printed
as well; it shows a drift that cancels by the end. A pressure is a state, not a
sum, so a pressure difference must be within --tol at every report step. With
--same-steps, each config must also have taken exactly the accepted time steps
of the reference (from the INFOSTEP files, flow option
--output-extra-convergence-info=steps): different time steps give different
discrete solutions, so the comparison would no longer isolate the linear
solver.

Plots in <deck>/compare_<acc>/ (with --pair, <deck>/compare_<acc>_<REF>/; with
--cpu-gpu, <deck>/compare_cpu_gpu_<config>/): field rates over all timesteps,
and the field cumulative differences over the report steps.
"""

import argparse
import fnmatch
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
SUMMARY = os.environ.get("SUMMARY", str(HERE / "../../../opm-common/build/bin/summary"))

CUMULATIVES = ["OPT", "WPT", "GPT", "WIT", "GIT"]   # F<q> and W<q>:<well>
RATES = ["FOPR", "FWPR", "FGPR", "FWIR", "FGIR"]


def summary(case, keys, report_only):
    """Columns of the given vectors, as {key: np.array}."""
    cmd = [SUMMARY, "-n"] + (["-r"] if report_only else []) + [str(case)] + keys
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    data = np.array([[float(v) for v in line.split()] for line in out.splitlines() if line.strip()])
    return {k: data[:, i] for i, k in enumerate(keys)}


def vectors(case):
    out = subprocess.run([SUMMARY, "-l", str(case)], capture_output=True, text=True,
                         check=True).stdout
    return set(out.split())


def accepted_steps(run):
    """End times (days) of the accepted time steps, from the INFOSTEP file."""
    rows = [line.split() for line in next(run.glob("*.INFOSTEP")).read_text().splitlines()[1:]]
    return [round(float(r[0]) + float(r[1]), 6) for r in rows if r and r[-1] == "1"]


def step_differences(runs, ref):
    """{config: message} for the configs whose accepted time steps differ from ref's."""
    expected = accepted_steps(runs[ref])
    out = {}
    for c, r in runs.items():
        steps = accepted_steps(r)
        if c != ref and steps != expected:
            i = next((i for i, (a, b) in enumerate(zip(steps, expected)) if a != b),
                     min(len(steps), len(expected)))
            at = min(steps[i:i + 1] + expected[i:i + 1])
            out[c] = (f"time steps differ from {ref} from {at:g} d on "
                      f"({len(steps)} vs {len(expected)} accepted)")
    return out


def compare_deck(deck_dir, runs, ref, tol, out_dir, same_steps=False, pressure=False):
    """Print the tables, write the plots, return (failures, stats).

    stats[config] = {"vectors": {key: (final%, max%)} for the field
    cumulatives, "wells": largest final well difference in % (None if the deck
    has no well cumulatives)}."""
    cases = {c: next(runs[c].glob("*.SMSPEC")).with_suffix("") for c in runs}
    available = set.intersection(*(vectors(p) for p in cases.values()))
    wells = sorted({v.split(":", 1)[1] for v in available if v.startswith("WOPT:")})
    keys = ["TIME"] + [f"F{q}" for q in CUMULATIVES if f"F{q}" in available]
    keys += [f"W{q}:{w}" for q in CUMULATIVES for w in wells if f"W{q}:{w}" in available]
    pkeys = []
    if pressure:
        pkeys = [k for k in ["FPR"] if k in available]
        pkeys += sorted(v for v in available if v.startswith("BPR:"))
    cum = {c: summary(p, keys + pkeys, report_only=True) for c, p in cases.items()}

    n = len(cum[ref]["TIME"])
    for c in cum:
        if len(cum[c]["TIME"]) != n or not np.allclose(cum[c]["TIME"], cum[ref]["TIME"]):
            return [f"{deck_dir.name} {c}: report steps differ from {ref}"], {}

    # The divisor of each quantity: the reference's field cumulative, or the sum
    # of its wells if the deck writes no field cumulative.
    field = {}
    for q in CUMULATIVES:
        if f"F{q}" in cum[ref]:
            field[q] = cum[ref][f"F{q}"]
        elif any(k.startswith(f"W{q}:") for k in keys):
            field[q] = sum(cum[ref][k] for k in keys if k.startswith(f"W{q}:"))

    failures = []
    stats = {}
    print(f"\n=== {deck_dir.name}: reference {ref}, {n} report steps, {len(wells)} wells ===")
    if same_steps:
        differ = step_differences(runs, ref)
        failures += [f"{deck_dir.name} {c}: {m}" for c, m in differ.items()]
        print(f"time steps: {len(accepted_steps(runs[ref]))} accepted, "
              + ("; ".join(f"{c} {m}" for c, m in differ.items()) if differ
                 else "the same in every config"))
    print(f"{'config':<44} {'vector':<14} {'reference':>13} {'final diff%':>11} {'max diff%':>9}")
    for c in cum:
        if c == ref:
            continue
        stats[c] = {"vectors": {}, "wells": None}
        for k in keys[1:]:
            total = field[k[1:4]]
            if total[-1] == 0.0:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                d = np.where(total > 0, 100.0 * np.abs(cum[c][k] - cum[ref][k]) / total, 0.0)
            final, worst = d[-1], d.max()
            if k.startswith("F"):
                stats[c]["vectors"][k] = (float(final), float(worst))
            bad = final > tol
            if bad:
                failures.append(f"{deck_dir.name} {c} {k}: {final:.4f}% > {tol}%")
            if k.startswith("F") or bad:
                print(f"{c:<44} {k:<14} {cum[ref][k][-1]:>13.6e} {final:>11.4f} {worst:>9.4f}"
                      + ("  FAIL" if bad else ""))
        well_final = [100.0 * abs(cum[c][k][-1] - cum[ref][k][-1]) / field[k[1:4]][-1]
                      for k in keys[1:] if k.startswith("W") and field[k[1:4]][-1] > 0]
        if well_final:
            stats[c]["wells"] = max(well_final)
            print(f"{c:<44} {'wells (max)':<14} {'':>13} {max(well_final):>11.4f}")
        for k in pkeys:
            d = 100.0 * np.abs(cum[c][k] - cum[ref][k]) / np.abs(cum[ref][k])
            final, worst = d[-1], d.max()
            bad = worst > tol
            if bad:
                failures.append(f"{deck_dir.name} {c} {k}: {worst:.4f}% > {tol}%")
            print(f"{c:<44} {k:<14} {cum[ref][k][-1]:>13.6e} {final:>11.4f} {worst:>9.4f}"
                  + ("  FAIL" if bad else ""))

    plot(deck_dir, cases, cum, ref, out_dir)
    return failures, stats


def plot(deck_dir, cases, cum, ref, out_dir):
    out_dir.mkdir(exist_ok=True)
    rate_keys = [k for k in RATES if k in set.intersection(*(vectors(p) for p in cases.values()))]
    cum_keys = [k for k in cum[ref] if k[1:] in CUMULATIVES]
    if not rate_keys and not cum_keys:
        return
    if rate_keys:
        rates = {c: summary(p, ["TIME"] + rate_keys, report_only=False) for c, p in cases.items()}
        fig, axes = plt.subplots(len(rate_keys), 1, figsize=(10, 2.6 * len(rate_keys)),
                                 sharex=True, squeeze=False)
        for ax, k in zip(axes[:, 0], rate_keys):
            for c, r in rates.items():
                ax.plot(r["TIME"], r[k], lw=1.6 if c == ref else 0.9, label=c)
            ax.set_ylabel(k)
        axes[0, 0].legend(fontsize=7)
        axes[-1, 0].set_xlabel("days")
        fig.suptitle(f"{deck_dir.name}: field rates")
        fig.tight_layout()
        fig.savefig(out_dir / "field_rates.png", dpi=120)
        plt.close(fig)
    if not cum_keys:
        print(f"plots in {out_dir}")
        return

    fig, ax = plt.subplots(figsize=(10, 4))
    for c in cum:
        if c == ref:
            continue
        for k in cum_keys:
            field = cum[ref][k]
            with np.errstate(divide="ignore", invalid="ignore"):
                d = np.where(field > 0, 100.0 * (cum[c][k] - field) / field, np.nan)
            ax.plot(cum[ref]["TIME"], d, label=f"{k} {c}", lw=0.9)
    ax.axhline(0.0, color="k", lw=0.5)
    ax.set_xlabel("days")
    ax.set_ylabel(f"difference to {ref} (%)")
    ax.legend(fontsize=6)
    fig.suptitle(f"{deck_dir.name}: field cumulatives, difference to the reference")
    fig.tight_layout()
    fig.savefig(out_dir / "field_cumulative_diff.png", dpi=120)
    plt.close(fig)
    print(f"plots in {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path, help="results/<group>/<experiment>/<id>")
    ap.add_argument("--ref", help="reference config (default: cprw_*, else the first)")
    ap.add_argument("--pair", action="append", default=[], metavar="REF=GLOB",
                    help="compare the configs matching GLOB with REF (repeatable)")
    ap.add_argument("--acc", default="cpu", choices=["cpu", "gpu"])
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--tol", type=float, default=0.1, help="percent (default 0.1)")
    ap.add_argument("--same-steps", action="store_true",
                    help="fail if a config's accepted time steps differ from the reference's")
    ap.add_argument("--pressure", action="store_true",
                    help="also compare FPR and BPR:<i,j,k>, at every report step")
    ap.add_argument("--cpu-gpu", action="store_true",
                    help="compare the GPU run of each config with its CPU run")
    ap.add_argument("--configs", metavar="GLOB",
                    help="with --cpu-gpu: only the configs matching GLOB")
    args = ap.parse_args()
    if args.ref and args.pair:
        ap.error("--ref and --pair are exclusive")
    if args.cpu_gpu and (args.ref or args.pair):
        ap.error("--cpu-gpu excludes --ref and --pair")
    if args.configs and not args.cpu_gpu:
        ap.error("--configs needs --cpu-gpu")
    pairs = {}   # REF -> GLOBs; one comparison (and plot directory) per REF
    for p in args.pair:
        ref, sep, pattern = p.partition("=")
        if not sep:
            ap.error("--pair takes REF=GLOB")
        pairs.setdefault(ref, []).append(pattern)

    failures = []
    for deck_dir in sorted(d for d in args.run_dir.iterdir() if d.is_dir()):
        if args.cpu_gpu:
            suffix = f"_cpu_r{args.rep}"
            for r in sorted(deck_dir.glob(f"*{suffix}")):
                c = r.name[: -len(suffix)]
                if args.configs and not fnmatch.fnmatchcase(c, args.configs):
                    continue
                g = deck_dir / f"{c}_gpu_r{args.rep}"
                if not any(r.glob("*.SMSPEC")) or not any(g.glob("*.SMSPEC")):
                    failures.append(f"{deck_dir.name} {c}: no summary file of the CPU or GPU run")
                    continue
                failures += compare_deck(deck_dir, {f"{c}_cpu": r, f"{c}_gpu": g}, f"{c}_cpu",
                                         args.tol, deck_dir / f"compare_cpu_gpu_{c}",
                                         args.same_steps, args.pressure)[0]
            continue
        suffix = f"_{args.acc}_r{args.rep}"
        runs = {r.name[: -len(suffix)]: r for r in sorted(deck_dir.glob(f"*{suffix}"))
                if any(r.glob("*.SMSPEC"))}
        if len(runs) < 2:
            continue
        if pairs:
            for ref, patterns in pairs.items():
                if ref not in runs:
                    sys.exit(f"{deck_dir.name}: reference config {ref} not found")
                sub = {ref: runs[ref]}
                sub.update({c: r for c, r in runs.items()
                            if any(fnmatch.fnmatchcase(c, p) for p in patterns)})
                if len(sub) > 1:
                    failures += compare_deck(deck_dir, sub, ref, args.tol,
                                             deck_dir / f"compare_{args.acc}_{ref}",
                                             args.same_steps, args.pressure)[0]
            continue
        ref = args.ref or next((c for c in runs if c.startswith("cprw")), next(iter(runs)))
        if ref not in runs:
            sys.exit(f"{deck_dir.name}: reference config {ref} not found")
        failures += compare_deck(deck_dir, runs, ref, args.tol, deck_dir / f"compare_{args.acc}",
                                 args.same_steps, args.pressure)[0]

    print()
    for f in failures:
        print(f"MISMATCH: {f}")
    if not failures:
        print(f"compare summary: all cumulatives{' and pressures' if args.pressure else ''}"
              f" within {args.tol}% of the reference"
              + (", on the same time steps" if args.same_steps else ""))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
