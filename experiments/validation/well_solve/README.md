# validation/well_solve

**Question.** Do the well-solve implementations solve the same well system?

**Hypothesis.** The well matrix D is block diagonal by well. Each standard
well block and each single-branch MSW block is factorized exactly by block
ILU0 (no fill-in) and by block cyclic reduction. So for these decks, all of
the following give the same outer (Newton and linear) iteration counts as the
merged UMFPACK solve:
- merged or per-well (`perwell`);
- UMFPACK, ILU0 applied once (`p2ioilu0`), ILU0 sweeps (`loopilu0m3`);
- on the GPU, the device ILU0 and the cyclic reduction (`cr`).

**Fixed.** Smoother dilu, coarse solve ilu0, GMRES(40), tol 0.005.
**Varied.** Well solver; merged/per-well; accelerator.
**Not run.** cr on the CPU (GPU only). On the GPU, per-well with a device well
solve, which is rejected by design.
**Decks.** spe1, nowells, shutall, msw1, norne. All of them have only standard
or single-branch wells.

**Pass.** `--compare config` within each deck and accelerator, with tolerance
5%. Expect (near) exact matches on msw1 and norne; cr vs umfpack on Norne was
≈0.3% in Dec 2026. The short SPE1 decks amplify rounding: even merged vs
per-well UMFPACK differ by about 2% there (see validation/cpu_gpu).
A branched MSW deck would make ILU0 inexact and must not be added here.

Replaces `pr/validation/run_perwell.sh` and the iteration part of
`run_gpuwell.sh`.
