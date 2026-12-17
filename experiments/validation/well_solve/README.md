# validation/well_solve

**Question.** Do the well-solve implementations solve the same well system?

**Hypothesis.** The well matrix D is block diagonal by well. Each standard
well block and each single-branch MSW block is factorized exactly, in exact
arithmetic, by block ILU0 (no fill-in) and by block cyclic reduction. So for
these decks, with the fixed settings below, all of the following give the
same outer (Newton and linear) iteration counts as the merged UMFPACK solve:
- merged or per-well (`perwell`);
- UMFPACK, ILU0 applied once (`p2ioilu0`), ILU0 sweeps (`loopilu0m3`);
- on the GPU, the device ILU0 and the cyclic reduction (`cr`).

**Fixed.** Smoother dilu, coarse solve Hypre, GMRES(40), tol 0.005.
Hypre is the coarse solve of the benchmarks. The comparison is always within one
backend. Hypre is deterministic on the CPU. On the GPU its setup is not:
GMRES repeats vary by 0.9-3% in linear iterations (benchmark/outer_solver,
Dec 2026), which is inside the 5% tolerance. So its host vs device differences (see
validation/cpu_gpu_hypre) do not matter here. Until Dec 2026 this experiment
used the ilu0 coarse solve, which is about 3x slower on Norne.
**Varied.** Well solver; merged/per-well; accelerator.
**Not run.** cr on the CPU (GPU only). On the GPU, per-well with a device well
solve, which is rejected by design.
**Decks.** spe1, nowells, shutall, msw1, norne. All of them have only standard
or single-branch wells.

**Pass.**
- Every run exits 0.
- `--compare config` within each deck and accelerator, tolerance 5%, on
  spe1, nowells, msw1 and norne (`COMPARE_DECKS`).
- shutall is a robustness deck: every well shuts mid-run, so it exercises the
  changing well structure (per-well layout, cr rebuild). Its counts are not
  compared. With Hypre it needs only ~3 linear iterations per Newton step, so
  one GMRES iteration more at the 0.005 threshold changes the Newton path.
  In run 20261206_202322, merged vs per-well UMFPACK (the same solve)
  differed 4.3% (CPU) and 3.5% (GPU), and all well solves 8% / 5.2%. The runs
  are deterministic, and they first diverge at t = 11.6 d with 11 vs 12
  linear iterations.

Expect (near) exact matches on msw1 and norne; cr vs umfpack on Norne was
≈0.3% with Hypre (archive/pr-validation/out_gpuwell, Dec 2026). The short SPE1 decks amplify rounding: even merged vs
per-well UMFPACK differ by about 2% there (see validation/cpu_gpu).
A branched MSW deck would make ILU0 inexact and must not be added here.
The match also depends on the outer solver: under the System-CPRW paper's
BiCGStab(20) with Dune AMG, one ILU0 application costs +31 to +34% linear
iterations on msw1 and x20, while two sweeps match UMFPACK (check runs of 17
Dec 2026, `claude-docs/benchmarks-december-26.tex`). Do not change the
outer solver here without rechecking.

Replaces `pr/validation/run_perwell.sh` and the iteration part of
`run_gpuwell.sh`.
