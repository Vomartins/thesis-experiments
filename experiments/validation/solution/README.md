# validation/solution

**Question.** Does the full-space reformulation change the simulated solution?

**Hypothesis.** Each full-space config and its Schur-reduced counterpart
converge every Newton step to the same nonlinear tolerances, so their produced
and injected volumes agree. The linear tolerance (0.005) is relative to
different residuals (the full system against the reduced reservoir system), so
the Newton paths and timesteps can differ.
Instantaneous rates are not a good measure: the configs take different
timesteps, so a breakthrough happens a step earlier or later and the rate at a
report step can differ by several percent. Cumulative volumes integrate that
out.

**Fixed.** CPU; GMRES(40), tol 0.005; paroverilu0 + Dune AMG in every pair
(`paroverilu0` reservoir smoother and CPR fine smoother, Dune AMG coarse
solve); `--matrix-add-well-contributions=false` (the run.sh default: CPR and
CPRW apply the Schur complement without forming it); ECL output on (the
summary files are what is compared).
**Varied.**
- Preconditioner: full-space vs Schur-reduced, in two pairs:
  - System-CPR (`syscpr_*_gmres40`) against CPR
    (`cpr_paroverilu0_amg_gmres40`): reservoir-only pressure stage;
  - System-CPRW (`syscpr_*_addwells_autodiag_ident`) against CPRW
    (`cprw_paroverilu0_amg_gmres40`, OPM's defaults for CPRW): wells in the
    pressure stage. System-CPRW builds the same well pressure equations as
    CPRW: well weights averaged over the perforated cells (`cellavg`), an
    identity row for pressure-controlled wells (`ident`), D contracted for
    standard wells and the row sum for multisegment wells (`autodiag`, CPRW's
    `row_sum`), and no well residual or correction in the transfer
    (`well_transfer` classic). `cellavg` and classic are the code defaults;
    the System-CPRW paper's settings differ (`contract_d`).
- Well solve, on the full-space side only: exact (`umfpack`) and approximate
  (3 and 10 ILU0 sweeps, `loopilu0m3` and `loopilu0m10`). CPR and CPRW always
  eliminate the wells exactly, so each is the reference for three full-space
  configs.

**Decks.**
- norne (NORNE_ATW2013): standard wells;
- msw1 (SECTOR01_MSW1): 2 single-branch MSWs;
- ml8s1 (SECTOR01_ML8_S1): 8 fishbone MSWs (branched);
- x20 (SECTOR01X20_MSW2, 281k cells): 2 single-branch MSWs, the System-CPRW
  paper's Sector-MSW.

`autodiag` chooses the row sum for wells with more than one segment; every
MSW in these decks has many (msw1, x20, ml8s1), so it matches CPRW
everywhere. A one-segment MSW would get contracted D, unlike CPRW.

**Output.** `post()` runs `tools/compare_summary.py --tol 0.1` with one
`--pair` per reference: `syscpr_*_gmres40` against CPR, `syscpr_*_addwells_*`
against CPRW. It reads the summary files with opm-common's `summary` tool and
compares, against the Schur-reduced run of the pair, the cumulative oil, water
and gas production and the water and gas injection, for the field and every
well, at every report step. A well's difference is divided by the field
cumulative of the same quantity. Plots in `<deck>/compare_cpu_<reference>/`:
`field_rates.png` (all timesteps) and `field_cumulative_diff.png`.

**Pass.** Every run exits 0, and every difference at the last report step is
within 0.1%. The largest difference over all report steps is printed too; a
large one that shrinks again is a breakthrough-timing effect, not drift.

**Previous version (until 18 Dec 2026).** The experiment compared system_cpr
(dilu smoother, Hypre coarse solve; umfpack, 3 and 10 ILU0 sweeps) with CPRW
(paroverilu0, Dune AMG) on norne2b and msw1, so smoother, coarse solve and
formulation changed at once. Observed (run 20261206_204651): final
differences at most 0.05% (msw1 FGPT) and 0.014% (norne2b FWPT), wells at most
0.05%. msw1 peaks at 3.9% (FWPT, early water) and 2.2% (FGPT, gas breakthrough
at ~730 d), then falls back. The three system_cpr well solves give the same
result on msw1.

The DBG production report used before (`compare_dbg.py`, now removed) only
exists for decks that request it (RPTSCHED). norne2b does not, so that
comparison was empty there.

Replaces `benchmark/sim-comparison`.
