# benchmark/well_solver

**Question.** What does the well solve cost inside system_cpr, and which
implementation is fastest on CPU and GPU?

**Background (Nov-Dec 2026).**
- Stage 0 (leading well solve) gave no gain.
- ILU0 matched UMFPACK on single-branch MSWs.
- On the GPU, the device ILU0 solve was slower than host UMFPACK on long
  MSWs (sequential triangular solves); block cyclic reduction (`cr`) was
  4-5% faster than UMFPACK and is the GPU default.
- per_well_solve is a step towards threaded or batched well solves.

**Fixed.** Smoother dilu, coarse solve Hypre, GMRES(40), tol 0.005.
**Varied.**
- well solver: umfpack, cr (GPU), ILU0 once (`p2ioilu0`), 3/10/20 ILU0 sweeps;
- merged vs per-well;
- stage0 on/off;
- accelerator.

**Not run.** cr on the CPU; on the GPU, per-well with a device well solve.
**Decks.** msw1, norne, x20 (two long single-branch MSWs).
**Reported.** As in outer_solver, plus the iteration-phase time per linear
iteration (`ms_per_linear_it`), which isolates the cost of the apply.
Profiling (rocprofv3) is a separate, manual step and is not part of this run.

Replaces the timing part of `pr/validation/run_gpuwell.sh`, the
`well_ilu0_*` configs of `benchmark/hypre` and the stage0 comparisons.
