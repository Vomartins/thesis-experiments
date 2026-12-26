# paper/cg_system_cprw

Runs for the System-CPRW paper (Elyes Ahmed, Computational Geosciences, ECMOR
2026 collection) with the paper's own solver settings, so that our data can go
next to his.

**Questions.**
1. Physics: do CPR, System-CPR, System-CPRW (and stage 0) produce the same
   reservoir solution as CPRW?
2. Stage 0: does a leading well solve (`leading_well_solve`, a well solve before
   the pressure stage) reduce iterations or time, with System-CPR and with
   System-CPRW?

**Fixed (the paper's setup).** Elyes's configs `cpr.json`, `cprw.json`,
`system_cpr.json` and `system_cprw.json`, copied unchanged to
`configs/base/paper/` (sha256 as in `stress_case/results/MANIFEST.md`):
BiCGStab, tol 0.005, maxiter 20; block-ILU0 (`paroverilu0`) smoother; Dune AMG
coarse solve; UMFPACK well solve; System-CPRW with `contract_d` coarse
diagonal and the identity row on. Baseline: CPRW. CPU, 1 thread. ECL output
on (the summary files are compared).
**Varied.** Preconditioner (`paper_cpr`, `paper_cprw`, `paper_syscpr`,
`paper_syscprw`) and stage 0 (`paper_syscpr_stage0`, `paper_syscprw_stage0`,
which differ from their base only by `leading_well_solve`).
**Decks.** spe9cum (SPE9 with cumulative summary vectors added; output only,
`decks/SPE9_CUM.DATA`; iteration counts identical to `SPE9.DATA` and to
Elyes's: 93 steps, CPRW 237 / 392), norne (NORNE_ATW2013), x20 (SECTOR01X20_MSW2, the
paper's Sector-MSW), ml8s1 and ml8s2 (the paper's sector01 fishbone decks; only
the include paths differ).
**Repeats.** 3, serial, so the stage-0 times are medians. Timings compare only
our own runs; Elyes's machine is different.

**Code base.** Our `dev/system-cpr` (upstream master of 24 Oct 2026 + our
branches + the AMG reuse fix). Elyes ran upstream `04f48b499` (about 10 Nov)
plus the reuse patch. Iteration counts are therefore comparable to his but not
always identical (SPE9 matches exactly; on Sector-MSW our CPRW needed 820
linear iterations against his 783 on 12 Dec). Every comparison in the results
is between our own runs.

**Pass (physics).** Every run exits 0, and every cumulative difference against
CPRW at the last report step (field and wells, divided by the field
cumulative) is within 0.1%, as in `validation/solution`. `post()` runs
`tools/compare_summary.py --ref paper_cprw`.

**Report.** `tools/cg_paper_report.py <run dir>` writes `RESULTS.md` here.
