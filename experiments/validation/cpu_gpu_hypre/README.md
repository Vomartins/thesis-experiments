# validation/cpu_gpu_hypre

**Question.** Does system_cpr with the Hypre coarse solve behave the same on
the GPU as on the CPU, within the differences of Hypre itself?

**Why separate from cpu_gpu.** Hypre builds different AMG hierarchies on the
host and on the device, even with the same parameters. The likely cause is that
PMIS coarsening (`coarsen_type 8`) uses a different random number generator on
each. In Nov 2026 (archive/pr-validation/out_default_hypre), CPU vs GPU linear
iterations differed:

| Deck | CPU | GPU | Difference |
|---|---|---|---|
| Norne | 4242 | 3991 | 6% |
| SPE1 | 573 | 605 | 6% |
| SHUTALL | 161 | 176 | 9% |
| NOWELLS | 0 | 11 | — |

So a strict comparison would not separate a bug in our code from a different
coarse grid. validation/cpu_gpu checks strict equality with the ilu0 coarse
solve. This experiment checks only that the Hypre GPU path, which every GPU
benchmark uses, is not grossly off. Example: the wave32 bug of /opt/hypre on
gfx1100, which broke convergence.

**Fixed.** `syscpr_dilu_hypre_umfpack_gmres40`, the baseline of the
benchmarks.
**Varied.** Accelerator.
**Decks.** norne, msw1. The SPE1 decks are left out: they are too short, so
a few iterations already exceed the bound, and cpu_gpu covers their well
structure.

**Pass.** `summarize.py --compare acc` with tolerance 10%, and every run exits
0.
