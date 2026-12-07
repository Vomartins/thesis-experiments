# benchmark/outer_solver

**Question.** Which outer Krylov solver should wrap system_cpr, and how does
that interact with an exact or inexact well solve?

**Background.** system_cpr with a fixed number of inner sweeps is a fixed
preconditioner: GMRES (left) and BiCGStab (right) are both valid. A Krylov
well solve (`bicgstabilu0`) makes it variable, so only FGMRES is safe in
theory. The Nov 2026 runs found GMRES(40) the most robust; experiment1 (April
2026, older code) compared the three outer solvers with maxiter 20.

**Fixed.** Smoother dilu, coarse solve Hypre (on the accelerator's device),
tol 0.005, maxiter = restart = 40.
**Varied.**
- outer solver: bicgstab, gmres, fgmres;
- well solve: umfpack (exact), 3 ILU0 sweeps (fixed, inexact), BiCGStab+ILU0
  (variable);
- accelerator.

Baseline: CPRW (OPM default) with the same outer solver, CPU only.
**Not run** (flow rejects them):
- `bicgstabilu0` with gmres or bicgstab: system_cpr refuses a Krylov well
  solve under a non-flexible outer solver (setupPropertyTree.cpp);
- fgmres on the GPU: flexgmres has no GPU operator version
  (FlexibleSolver_impl.hpp).

The first run (20261206_205306) still had these 48 cases, which failed at
setup (exit 1). Its other 168 runs are valid.
**Decks.** msw1, ml8s2 (8 fishbone multilateral MSWs, see decks/multilateral), norne, x20.
**Reported.** Median of 3 interleaved repeats:
- linear solve time, simulation time;
- Newton and linear iterations, including wasted ones (failed time steps);
- ms per linear iteration.

Replaces `benchmark/experiment1` and the outer-solver part of the Nov 2026
stage0 session (`out_stage0_cmp*`, documented in
claude-docs/system_cpr_stage0_outer_solver_benchmarks.tex).
