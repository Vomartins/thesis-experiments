# benchmark/coarse_solver

**Question.** Which pressure (coarse) solve makes system_cpr fastest on CPU
and GPU, and how far is it from CPRW?

**Background.** In Nov 2026, CPRW beat the best system_cpr on SECTOR01X20 on
the CPU (3:42 vs 5:34, Dune AMG with post_smooth=0 and add_wells; those Dune
AMG runs had the stale-AMG bug below). Hypre on the
GPU only works with the wave32, non-unified-memory build, which the stack now
links directly.

**Fixed.** Smoother dilu, well solve umfpack, GMRES(40), tol 0.005.
**Varied.** Coarse solve:
- Dune AMG (CPU), also with post_smooth 0 (`ps0`) and with the CPRW pressure
  stage over reservoir + wells (`addwells`, `rowsum`);
- Hypre BoomerAMG on the accelerator's device, also with `ps0`.

Also varied: the accelerator. Baseline: CPRW, CPU.
**Dec 2026 campaign scope.** For time, this campaign ran 1 repeat, and
x20 ran separately after the campaign (run 20261208_211006, also 1 repeat). CPU runs are deterministic, and their timing spread over 3 repeats was
0.75% median (2.5% 90th percentile) in outer_solver. GPU runs with Hypre
are not deterministic (see ../../README.md, Timing), so a single GPU timing
carries that noise.

**Dune AMG rerun after the AMG reuse fix (12 Dec 2026).** The system solver
ignored `--cpr-reuse-setup`: while the well structure did not change it only
updated the preconditioner in place, and Dune AMG keeps its aggregation on
update, so the aggregation of the first linear system was used for the whole
run (classic CPRW rebuilds every 30 linear solves). Found by Elyes Ahmed (see
../../stress_case); fixed on `pr/system-cpr-reuse-setup`, merged into
`dev/system-cpr` (8284929e6). Hypre was not affected: it redoes its setup on
every update. All Dune AMG and CPRW cases were rerun in run 20261211_234244
(`./run.sh benchmark/coarse_solver "_amg_"`, 1 repeat); they replace the
Dune AMG rows of 20261208_022506 and 20261208_211006.
- x20: 24-32% fewer linear iterations, 18-26% less time. The best system_cpr
  on the CPU (ps0 + addwells + rowsum) now needs fewer linear iterations than
  CPRW (1946 vs 2044) but is still 27% slower (93 vs 60 ms per iteration).
- msw1, ml8s2, norne: smaller changes in both directions (-14% to +4% linear
  iterations).

**Not run.** ilu0 (no AMG), dropped from the Dec 2026 campaign.
On x20 it does not finish: in run 20261207_050105 (CPU), it had completed 2 of 12 report steps after 18 h, with about 8,500
convergence-failure / timestep-cut messages. ILU0 is too weak a pressure
solve for 281k cells. In the same run, on the CPU it was 2.3x (msw1), 1.2x
(ml8s2) and 2.0x (norne) slower than Dune AMG.
**Decks.** msw1, ml8s2 (8 fishbone multilateral MSWs, see decks/multilateral), norne, x20.
**Reported.** As in outer_solver (with 1 repeat in the Dec 2026 campaign).

Replaces `benchmark/hypre` and the Nov 2026 coarse-solver/CPRW runs
(`out_sector01x20_*`, `out_norne*_cmp`).
