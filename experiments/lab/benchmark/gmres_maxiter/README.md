# benchmark/gmres_maxiter

**Question.** Is a limit of 20 outer iterations, OPM's default for CPR and
CPRW, enough for GMRES on the full-space formulation, or does it cause failed
time steps that a limit of 40 avoids?

**Background.**
- OPM's default is BiCGStab with maxiter 20. One BiCGStab iteration applies the
  preconditioner twice, one GMRES iteration once, so 20 BiCGStab iterations
  allow as many applications as 40 GMRES iterations, not 20.
- A linear solve that reaches the limit is accepted if the reduction is below
  0.01 (`--relaxed-linear-solver-reduction`). Otherwise the time step fails and
  is cut, and all its Newton and linear iterations are wasted.

**Hypothesis.** GMRES(40) reduces the failed iterations on the hard decks
(fishbone wells, ml8s1) and changes nothing where every solve needs at most 20.

**Fixed.** The System-CPR and System-CPRW of `validation/solution`:
paroverilu0 smoother, Dune AMG, UMFPACK well solve, tol 0.005; System-CPR with
`ps0`, System-CPRW with `addwells_autodiag_ident`. CPU, adaptive time steps,
OPM's default Newton tolerances.
**Varied.** maxiter = restart = 20 or 40. GMRES never restarts in either, so
the two are the same method until the first solve that needs more than 20
iterations. A deck without such a solve gives exactly 0%.
**Decks.** norne, msw1, ml8s1, x20, as in `validation/solution`.

**Reported** (`tools/gmres_maxiter_report.py`, `report.md` in the run):
- successful iterations (total - wasted) and failed iterations (wasted), Newton
  and linear, as (GMRES(40) - GMRES(20)) / GMRES(20). Negative: GMRES(40)
  needs fewer. With 0 failed iterations in GMRES(20) the ratio does not exist
  and the counts are shown instead;
- the counts behind them;
- the failed attempts by cause (linear solver, Newton limit, residual too
  large) and the solves accepted at the relaxed tolerance. Only the linear
  solver failures are a direct effect of the limit.

**Reading it.** After the first solve above 20 iterations the two runs take
different time steps. Small differences of either sign are then path effects,
not an effect of the limit. The times are not reported: 4 runs share the
machine.
