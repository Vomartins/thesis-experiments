# validation/solution

**Question.** Does the full-space reformulation change the simulated solution?

**Hypothesis.** Each full-space config and its Schur-reduced counterpart solve
the same discrete problem when they take the same time steps. Newton then
converges both to the same solution, up to the Newton tolerances, so their
produced and injected volumes and their field pressures agree, and the
difference shrinks with the tolerances. The linear tolerance (0.005) is
relative to different residuals (the full system against the reduced reservoir
system), which only changes the path to that solution.

With adaptive time steps this cannot be tested: the preconditioner changes the
Newton iterations, the controller chooses the steps from them, and the
backward-Euler solutions of two different step sequences differ (by up to
0.33% in run 20261218_151515, as much as CPR and CPRW differ from each other;
see "Free time steps" below). The experiment therefore pins the time steps.

**Fixed.** CPU; GMRES(40), tol 0.005; paroverilu0 + Dune AMG in every pair
(one `paroverilu0` smoothing step and one Dune AMG coarse solve per
application, see "One smoothing step");
`--matrix-add-well-contributions=false` (the run.sh default: CPR and
CPRW apply the Schur complement without forming it); ECL output on (the
summary files are what is compared).
- Time steps: `--time-step-control=hardcoded`, one list per deck in
  `timesteps/<deck>.txt` (see "Time steps"); `--newton-max-iterations=100`,
  because a step that fails is cut and the run leaves the list.
- Newton tolerances 100x tighter than OPM's defaults, nothing relaxed:
  CNV 1e-4 (also relaxed, `--relaxed-max-pv-fraction=0`), MB 1e-9 (also
  relaxed), wells 1e-6 (relaxed flow 1e-6), well control 1e-9, MSW pressure
  10 Pa (also relaxed).
- Well control switching unlimited (`--maximum-number-of-well-switches=99`).
  By default OPM freezes a well's control once it has switched to the same
  control 3 times in a step, at whichever control the Newton path left it.
  The frozen control can violate a limit: on norne, CPRW kept injector C-1H on
  rate control at 653 bar against a 600 bar BHP limit (day 2510), while
  System-CPRW switched it to BHP. That one freeze made the CPRW pair differ by
  0.016% with everything else identical; without the limit both pairs agree
  within 2e-5%.

**Varied.**
- Preconditioner: full-space vs Schur-reduced, in two pairs:
  - System-CPR (`syscpr_*_gmres40_ps0`) against CPR
    (`cpr_paroverilu0_amg_gmres40`): reservoir-only pressure stage, without
    CPR's post-smoother (`ps0`);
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

**One smoothing step.** CPR solves for the pressure, then smooths the residual
of the Schur-reduced system once. In System-CPR the well solve after the
pressure stage turns the reservoir residual into that Schur residual, and the
reservoir smoother that follows is CPR's post-smoother. With `post_smooth` 1
in `reservoir_solver`, System-CPR would smooth a second time, before the well
solve, with no counterpart in CPR; `ps0` sets it to 0, also the default of
OPM's built-in `system_cpr`. System-CPRW needs no `ps0`: its pressure stage
(`addwells`) has no smoother and does not read `post_smooth`.

**Decks.**
- norne (NORNE_ATW2013): standard wells;
- msw1 (SECTOR01_MSW1): 2 single-branch MSWs;
- ml8s1 (SECTOR01_ML8_S1): 8 fishbone MSWs (branched);
- x20 (SECTOR01X20_MSW2, 281k cells): 2 single-branch MSWs, the System-CPRW
  paper's Sector-MSW.

`autodiag` chooses the row sum for wells with more than one segment; every
MSW in these decks has many (msw1, x20, ml8s1), so it matches CPRW
everywhere. A one-segment MSW would get contracted D, unlike CPRW.

**Time steps.** `timesteps/<deck>.txt` lists the end times of the steps in
days (made by `tools/timesteps.py`; its `--` header names the runs it came
from). A list must be one on which every config converges every step: CPR's
own steps of run 20261218_151515 were the first list, and where a config
failed a step on it, the union of the accepted steps of all configs (norne,
msw1, ml8s1). x20 is CPR's list unchanged. ml8s1 was refined once more after
the switch limit was raised: its step from 60 d then needed 93-101 Newton
iterations, and three configs failed it. Calibration runs:
`../lab/results/validation/solution_convergence/20261218`. After a change of the
stack, a config may fail a step that converged before: the step check then
fails, and the list is refined the same way.

**Output.** `post()` runs `tools/compare_summary.py --tol 0.001 --same-steps
--pressure` with one `--pair` per reference: `syscpr_*_gmres40_ps0` against CPR,
`syscpr_*_addwells_*` against CPRW. It checks that each config took exactly
the reference's accepted time steps (`INFOSTEP`), then reads the summary
files with opm-common's `summary` tool and compares, against the
Schur-reduced run of the pair, the cumulative oil, water and gas production
and the water and gas injection, for the field and every well, at every
report step. A well's difference is divided by the field cumulative of the
same quantity. The field pressure (`FPR`) is compared at every report step, in
% of the reference's pressure. Plots in `<deck>/compare_cpu_<reference>/`:
`field_rates.png` (all timesteps) and `field_cumulative_diff.png`.

**Pass.** Every run exits 0; in each pair both runs take the same time steps
(otherwise the comparison is invalid); every cumulative difference at the
last report step, and every pressure difference at every report step (a pressure
is a state, not a sum), is within 0.001%. The threshold is a choice, not
derived from the tolerances: on pinned steps, the first measurements (18 Dec 2026) gave at most
1.3e-5% with these tolerances and 0.0027-0.0033% with OPM's defaults. The
summary files store single precision: one unit in the last place (ulp) is
6e-6 to 1.2e-5% of a value. A field difference is therefore 0 or at least
6e-6%; a well's difference, divided by the field cumulative, can be smaller.

**Observed on dev/system-cpr@209cc6edc (run 20261225_233217, main@e31554f with
the `ps0` change, committed as 89a4d4c).** Pass. Every run took its deck's
committed steps (353 norne, 81 msw1, 87 ml8s1, 34 x20) without a failed step.
Largest final difference, System-CPR vs CPR and System-CPRW vs CPRW (field and
wells, over the three well solves), each one ulp of the vector it comes from:
- norne: 2.1e-6% and 2.1e-6%;
- msw1: 3.5e-6% and 1.1e-5%;
- ml8s1: 5.2e-6% and 1.0e-5%;
- x20: 6.2e-6% and 3.1e-6%.

Field pressure, largest difference over all report steps, System-CPR vs CPR and
System-CPRW vs CPRW (checked on 30 Dec 2026 on the stored runs, when
`--pressure` was added), at most one ulp:
- norne: 1.2e-5% and 1.1e-5%;
- msw1: 6.5e-6% and 1.2e-5%;
- ml8s1: 6.8e-6% and 0;
- x20: 9.7e-6% and 0.

System-CPR (UMFPACK) needs nearly CPR's linear iterations: +0.3% on norne,
+0.0% on msw1, -1.4% on ml8s1, +2.1% on x20.

The CPR, CPRW and System-CPRW runs equal those of run 20261222_203617 (every
summary vector except `TCPU`, and the iteration counts): the CPU runs are
deterministic.

With OPM's default tolerances on the same steps
(`validation/solution_default_tol`, run 20261226_003700) the largest final
differences are 4.6e-4 to 5.9e-3%, and 16 of the 24 pairs exceed 0.001%; the
field pressures differ by up to 7.9e-3% (msw1, System-CPR vs CPR).
Write-up of both runs:
`claude-docs/solution_validation_convergence_check_2512.tex`.

**Free time steps (context).** Run 20261218_151515 ran the same pairs with
adaptive time steps and default tolerances, the comparison a user of the
simulator sees. Final differences: up to 0.15% on msw1, 0.33% on ml8s1, 0.31%
on x20, 0.014% on norne; CPR against CPRW differs as much (0.19% on ml8s1).
They peak at 1.3-6.5% at breakthrough and shrink by the end. These runs
had `post_smooth` 1 in System-CPR. Write-up:
`claude-docs/solution_validation_convergence_check.tex`.

**Previous versions.**
- Until 25 Dec 2026: the same experiment with `post_smooth` 1 in System-CPR,
  so it smoothed twice per application and CPR once. Passed in runs
  20261221_200401 and 20261222_203617: at most 1.3e-5% (System-CPR) and
  1.1e-5% (System-CPRW). System-CPR then needed 2.2-7.9% fewer linear
  iterations than CPR, mostly from the extra smoothing. Write-up:
  `claude-docs/solution_validation_convergence_check_2212.tex`.
- Until 18 Dec 2026 (second design): the same pairs with adaptive time steps
  and default tolerances, pass within 0.1%; failed in run 20261218_151515 (16
  differences above 0.1%), see "Free time steps".
- Until 18 Dec 2026 (first design): system_cpr (dilu smoother, Hypre coarse
  solve; umfpack, 3 and 10 ILU0 sweeps) against CPRW (paroverilu0, Dune AMG)
  on norne2b and msw1, so smoother, coarse solve and formulation changed at
  once. Observed (run 20261206_204651): final differences at most 0.05% (msw1
  FGPT) and 0.014% (norne2b FWPT), wells at most 0.05%. msw1 peaks at 3.9%
  (FWPT, early water) and 2.2% (FGPT, gas breakthrough at ~730 d), then falls
  back. The three system_cpr well solves give the same result on msw1.

The DBG production report used before (`compare_dbg.py`, now removed) only
exists for decks that request it (RPTSCHED). norne2b does not, so that
comparison was empty there.

Replaces `benchmark/sim-comparison`.
