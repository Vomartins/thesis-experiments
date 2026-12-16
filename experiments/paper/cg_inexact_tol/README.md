# paper/cg_inexact_tol

A check for `paper/cg_inexact_well`. There, System-CPR and System-CPRW with a
fixed inexact well solve (one ILU0 application, 3 ILU0 sweeps) differ from CPR
and CPRW by 0.09-0.49% in final cumulatives, above the 0.1% criterion. Every
accepted step met the same tolerances (BiCGStab failures are chops, not
accepted), but the inexact runs take different time-step sequences.

**Question.** Do the differences come from the solver tolerance, through the
time-step path, or from the inexact well solve itself? With a much tighter
linear tolerance every method solves the same Newton systems almost exactly,
so it should follow the same path: if the differences then shrink for all
methods alike, they come from the tolerance, not from the well solve.

**Fixed.** The configs of `paper/cg_inexact_well` (Elyes's `cpr`, `cprw`,
`system_cpr`, `system_cprw`; UMFPACK, one ILU0 application, 3 ILU0 sweeps),
stage 0 off, but outer tolerance 1e-4 and maxiter 200 (`_tol1e-4_maxit200`),
so that BiCGStab does not fail on the tighter tolerance. Decks ml8s1, ml8s2.
CPU, ECL output on, 1 repeat (physics and counts only; CPU counts are
deterministic).

**Report.** `post()` runs `tools/cg_inexact_report.py --suffix
_tol1e-4_maxit200`, which writes `RESULTS.md` here; physics against the
counterpart (CPR, CPRW) and the exact well solve in the same run.
