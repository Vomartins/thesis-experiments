# paper/cg_inexact_well

The two questions of `paper/cg_system_cprw` (physics, stage 0) again, with
fixed inexact well solves instead of the exact UMFPACK solve, for the
System-CPRW paper (Elyes Ahmed, Computational Geosciences).

**Questions.**
1. Physics: with an inexact well solve, do System-CPR and System-CPRW still
   produce the same reservoir solution as their classic counterparts (CPR,
   CPRW), and as the same method with the exact well solve?
2. What does the inexact well solve cost in iterations and time, and does
   stage 0 (`leading_well_solve`) help more when the well solve is inexact?

**Fixed.** Elyes's `system_cpr.json` and `system_cprw.json`
(`configs/base/paper/`): BiCGStab, tol 0.005, maxiter 20; block-ILU0
smoother; Dune AMG coarse solve. CPU, 1 thread, ECL output on.
**Varied.** The well solve, replacing UMFPACK:
- `p2ioilu0`: one ILU0 application (`preconditioner2inverseoperator`);
- `loopilu0m3`: 3 ILU0 sweeps (`loopsolver`, tol 1e-30, so always 3).
Both are fixed linear operators, so BiCGStab stays valid (the paper's own
`system_cprw_inexact_*` configs are variable: inner FGMRES under outer
FGMRES). Stage 0 off and on.
**Decks.** ml8s1 and ml8s2 only: the fishbone wells are branched, so ILU0
is inexact. SPE9, Norne and Sector-MSW were left out on the assumption that
ILU0, which has no fill on wells without branches (standard wells,
single-branch MSWs), equals UMFPACK there; our December `well_solver`
benchmark supported it (one ILU0 application gave the UMFPACK iterations on
msw1, norne and x20 under GMRES(40) with Hypre). The check runs of 17 Dec
2026 show that it does not hold under the paper's BiCGStab(20): one ILU0
application costs +31 to +34% linear iterations on msw1 and Sector-MSW, and
two sweeps give UMFPACK's counts (`claude-docs/benchmarks-december-26.tex`,
section "Elyes's Krylov well solves").
**Repeats.** 3, serial.

**References.** CPR, CPRW and the exact-well-solve System-CPR/System-CPRW runs
come from `paper/cg_system_cprw` run `20261215_152513` (same binary,
`dev/system-cpr@8284929e6`; CPU counts are deterministic). Times across the two
runs are comparable only roughly (same machine, different days); stage-0
comparisons stay within this run.

**Pass (physics).** Every run exits 0, and every cumulative difference against
the classic counterpart at the last report step (field and wells, divided by
the field cumulative) is within 0.1%. `post()` runs
`tools/cg_inexact_report.py`, which writes `RESULTS.md` here and exits 1 on a
failure.
