# validation/cpu_gpu

**Question.** Does the GPU backend of system_cpr compute the same thing as the
CPU backend?

**Hypothesis.** With the same JSON config, CPU and GPU give the same Newton and
linear iteration counts. The GPU code reuses the CPU classes (`SystemMatrix`,
`SystemPreconditioner` with a GPU backend), so any difference points to a bug,
not to floating-point noise. The one exception is large decks, where reductions
on the GPU are summed in a different order; that difference must stay small.

**Fixed.** Smoother dilu, coarse solve ilu0, well solve umfpack (host),
GMRES(40), tol 0.005.
**Varied.** Accelerator (cpu, gpu); stage0 and perwell, which are well-solve
paths that both backends share.
**Decks.**
- spe1, nowells (no wells at all), shutall (every well shut mid-run): these
  exercise the empty and changing well structure;
- norne, msw1: production size.

**Pass.** `summarize.py --compare acc` reports no mismatch. Exact match on the
SPE1 family. On norne/msw1, any mismatch is reported and investigated before
benchmarks are run.

Replaces `pr/validation/run.sh` (archive/pr-validation).
