# benchmark/coarse_solver

**Question.** Which pressure (coarse) solve makes system_cpr fastest on CPU
and GPU, and how far is it from CPRW?

**Background.** In Nov 2026, CPRW beat the best system_cpr on SECTOR01X20 on
the CPU (3:42 vs 5:34, Dune AMG with post_smooth=0 and add_wells). Hypre on the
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

**Not run.** ilu0 (no AMG), dropped from the Dec 2026 campaign.
On x20 it does not finish: in run 20261207_050105 (CPU), it had completed 2 of 12 report steps after 18 h, with about 8,500
convergence-failure / timestep-cut messages. ILU0 is too weak a pressure
solve for 281k cells. In the same run, on the CPU it was 2.3x (msw1), 1.2x
(ml8s2) and 2.0x (norne) slower than Dune AMG.
**Decks.** msw1, ml8s2 (8 fishbone multilateral MSWs, see decks/multilateral), norne, x20.
**Reported.** As in outer_solver (with 1 repeat in the Dec 2026 campaign).

Replaces `benchmark/hypre` and the Nov 2026 coarse-solver/CPRW runs
(`out_sector01x20_*`, `out_norne*_cmp`).
