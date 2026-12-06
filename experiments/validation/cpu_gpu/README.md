# validation/cpu_gpu

**Question.** Does the GPU backend of system_cpr compute the same thing as the
CPU backend?

**Hypothesis.** With the same JSON config, CPU and GPU give the same Newton and
linear iteration counts up to rounding. The GPU code reuses the CPU classes
(`SystemMatrix`, `SystemPreconditioner` with a GPU backend). Only the order of
floating-point operations differs: reductions, and the GPU DILU/ILU0 apply.
A bug shows as a large deviation or a failed run, not as a few iterations.

**Fixed.** Smoother dilu, coarse solve ilu0, well solve umfpack (host),
GMRES(40), tol 0.005.
The coarse solve is ilu0 because it is the same algorithm on both backends.
Dune AMG has no GPU version. Hypre builds different hierarchies on the host
and on the device: in Nov 2026, Hypre CPU vs GPU differed 6% on Norne and 9%
on SHUTALL. A Hypre mismatch could not tell a bug in our code from a different
coarse grid. Hypre on the GPU is checked separately, with a looser bound, in
validation/cpu_gpu_hypre.
**Varied.** Accelerator (cpu, gpu); stage0 and perwell, which are well-solve
paths that both backends share.
**Decks.**
- spe1, nowells (no wells at all), shutall (every well shut mid-run): these
  exercise the empty and changing well structure;
- norne, msw1: production size.

**Pass.** `summarize.py --compare acc` with tolerance 5% reports no mismatch,
and every run exits 0.

**Observed on dev/system-cpr@5cb16751c (run 20261206_144917).**
- msw1, nowells: identical.
- norne: within 2 of 29,575 linear iterations.
- spe1, shutall: up to 3% (e.g. shutall+stage0 833 vs 808 linear) and one
  timestep apart. These short decks amplify rounding: even on the CPU alone,
  per-well vs merged UMFPACK (the same solve) differ by 2% on spe1.

So spe1/shutall check robustness (empty and changing well structure). They
are not an exact-equality test.

Replaces `pr/validation/run.sh` (archive/pr-validation).
