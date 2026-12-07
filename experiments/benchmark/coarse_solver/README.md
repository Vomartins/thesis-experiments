# benchmark/coarse_solver

**Question.** Which pressure (coarse) solve makes system_cpr fastest on CPU
and GPU, and how far is it from CPRW?

**Background.** In Nov 2026, CPRW beat the best system_cpr on SECTOR01X20 on
the CPU (3:42 vs 5:34, Dune AMG with post_smooth=0 and add_wells). Hypre on the
GPU only works with the wave32, non-unified-memory build, which the stack now
links directly.

**Fixed.** Smoother dilu, well solve umfpack, GMRES(40), tol 0.005.
**Varied.** Coarse solve:
- ilu0 (no AMG);
- Dune AMG (CPU), also with post_smooth 0 (`ps0`) and with the CPRW pressure
  stage over reservoir + wells (`addwells`, `rowsum`);
- Hypre BoomerAMG on the accelerator's device, also with `ps0`.

Also varied: the accelerator. Baseline: CPRW, CPU.
**Not run.** ilu0 on x20. It does not finish: in run 20261207_050105 (CPU),
it completed 2 of 12 report steps in 18 h, with about 8,500
convergence-failure / timestep-cut messages. ILU0 is too weak a pressure
solve for 281k cells, and that is the result for x20. The run was stopped;
the experiment was rerun with this skip.
**Decks.** msw1, ml8s2 (8 fishbone multilateral MSWs, see decks/multilateral), norne, x20.
**Reported.** As in outer_solver (median of 3 repeats).

Replaces `benchmark/hypre` and the Nov 2026 coarse-solver/CPRW runs
(`out_sector01x20_*`, `out_norne*_cmp`).
