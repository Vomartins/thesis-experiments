# validation/solution

**Question.** Does system_cpr change the simulated solution?

**Hypothesis.** Every config solves the Newton systems to the same tolerance
(0.005). Well oil, water and gas rates at each report step therefore agree with
CPRW (OPM's default) to within the nonlinear tolerance. Differences far above
that point to a wrong solve.

**Fixed.** GMRES(40), tol 0.005; ECL output on (SMSPEC/UNSMRY are kept for
further comparison with OPM's ecl tools).
**Varied.** Preconditioner: CPRW vs system_cpr with an exact well solve
(umfpack) and with approximate ones (3 and 10 ILU0 sweeps).
**Decks.** norne2b (multi-segment wells, as in the old sim-comparison) and
msw1.

**Output.** `post()` runs `tools/compare_dbg.py`. It prints the maximum
absolute and relative rate difference per well and phase against the CPRW
run, and writes the plots to `<deck>/compare_cpu/`.
**Pass.** Maximum relative rate differences of the order of the tolerance,
with no visible drift in the difference plots.

Replaces `benchmark/sim-comparison`.
