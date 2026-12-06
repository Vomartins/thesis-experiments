# validation/solution

**Question.** Does system_cpr change the simulated solution?

**Hypothesis.** Every config solves the Newton systems to the same tolerance
(0.005), so the produced and injected volumes agree with CPRW (OPM's default).
Instantaneous rates are not a good measure: the configs take different
timesteps, so a breakthrough happens a step earlier or later and the rate at a
report step can differ by several percent. Cumulative volumes integrate that
out.

**Fixed.** GMRES(40), tol 0.005; ECL output on (the summary files are what is
compared).
**Varied.** Preconditioner: CPRW vs system_cpr with an exact well solve
(umfpack) and with approximate ones (3 and 10 ILU0 sweeps).
**Decks.** norne2b (multi-segment wells, as in the old sim-comparison) and
msw1.

**Output.** `post()` runs `tools/compare_summary.py --tol 0.1`. It reads the
summary files with opm-common's `summary` tool and compares, against the CPRW
run, the cumulative oil, water and gas production and the water and gas
injection, for the field and every well, at every report step. A well's
difference is divided by the field cumulative of the same quantity. Plots in
`<deck>/compare_cpu/`: `field_rates.png` (all timesteps) and
`field_cumulative_diff.png`.

**Pass.** Every run exits 0, and every difference at the last report step is
within 0.1%. The largest difference over all report steps is printed too; a
large one that shrinks again is a breakthrough-timing effect, not drift.

**Observed (run 20261206_204651, Dec 2026).** Final differences at most
0.05% (msw1 FGPT) and 0.014% (norne2b FWPT), wells at most 0.05%. msw1 peaks
at 3.9% (FWPT, early water) and 2.2% (FGPT, gas breakthrough at ~730 d), then
falls back. The three system_cpr well solves give the same result on msw1.

The DBG production report used before (`compare_dbg.py`, now removed) only
exists for decks that request it (RPTSCHED). norne2b does not, so that
comparison was empty there.

Replaces `benchmark/sim-comparison`.
