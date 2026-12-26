# benchmark/convergence

**Question.** How fast does the outer solver converge per linear solve with
each preconditioner, and is the rate consistent with the spectral analysis of
the preconditioned iteration matrix?

**Fixed.** Smoother dilu, coarse solve Hypre (CPU), maxiter = restart = 100,
outer verbosity 2 (`v2`).
The tolerance is deliberately tight, 1e-6 (`tol1e-6`), instead of the common
0.005: at 0.005 most solves stop after a few iterations and show no rate.
**Varied.** Well solve: exact (umfpack), fixed inexact (3 ILU0 sweeps),
variable (BiCGStab+ILU0 under FGMRES). Baseline: CPRW.
**Decks.** msw3d (as in experiment2), msw1.

**Output.** `post()` writes `convergence.tsv` next to every log. Then:
- `tools/convergence.py timestep <tsv> <ts>`: all Newton iterations of a
  timestep;
- `tools/convergence.py system <tsv> <id> [--rho R --norm-e N]`: one solve,
  with the reference curves rho(E)^k and ||E||^k.

The old experiment2 values of these were 0.2075 and 0.3792, computed from the
dumped matrices.

Matrix dumps (`AM_inv_*.mtx` and others) came from exp/ extraction code that
is not in the experiment stack; they are not regenerated here.
Replaces `benchmark/experiment2`.
