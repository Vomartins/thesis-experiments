# validation/cpu_gpu

**Question.** Does the GPU backend of system_cpr compute the same solution as
the CPU backend?

**Hypothesis.** With the same JSON config, both backends run the same
algorithm on the same linear systems, so Newton converges to the same solution
up to the Newton tolerances, and the produced and injected volumes and the
pressures agree. The GPU code reuses the CPU classes (`SystemMatrix`,
`SystemPreconditioner` with a GPU backend). Two things differ: the order of
floating-point operations (reductions, the GPU ILU0), and the Hypre AMG
hierarchy. Hypre coarsens with PMIS, which draws random numbers differently on
the host and on the device, so the coarse grids differ and the linear
iterations with them (in the calibration runs by 0.4% on norne and 0.2% on
msw1). Both change only the path to the solution. A bug shows as a different solution or a failed run.

With adaptive time steps this cannot be tested: the iterations choose the time
steps, and different step sequences give different backward-Euler solutions
(see validation/solution). The experiment therefore pins the time steps, as
validation/solution does.

**Fixed.** `syscpr_paroverilu0_hypre_umfpack_gmres40`: paroverilu0 reservoir
smoother and CPR fine smoother, Hypre BoomerAMG coarse solve on the
accelerator's device, UMFPACK well solve (on the host on both backends),
GMRES(40), tol 0.005; no leading well solve (stage0) and one merged well
solve (no perwell). `--matrix-add-well-contributions=false`; ECL output on
(the summary files are what is compared).
- Smoother: on the GPU, paroverilu0 is OPM's `OpmGpuILU0` (registered under
  that name by pr/gpu-paroverilu0, in dev/system-cpr since 209cc6edc). On one
  process the CPU's paroverilu0 is ILU(0) in the natural row order with
  inverted diagonal blocks. `OpmGpuILU0` computes the same factorization:
  its level sets follow the lower triangle. On the CPU the runs take the same
  steps and iterations as with `ilu0`, the same class. The GPU's `ilu0`
  (`GpuSeqILU0`, hipSPARSE's block ILU(0)) cannot be used: it does not pivot
  inside the 3x3 blocks, and on norne it stops at day 41 with a zero pivot.
- Time steps: `--time-step-control=hardcoded`, one list per deck in
  `timesteps/<deck>.txt` (see "Time steps"); `--newton-max-iterations=100`,
  because a step that fails is cut and the run leaves the list.
- Newton tolerances 100x tighter than OPM's defaults, nothing relaxed, and
  well control switching unlimited (`--maximum-number-of-well-switches=99`):
  the settings of validation/solution, see its README for why.

**Varied.** Accelerator (cpu, gpu). The leading well solve (stage0) and the
per-well well solve are left to other experiments.

**Decks.** The decks of validation/solution:
- norne (NORNE_ATW2013): standard wells;
- msw1 (SECTOR01_MSW1): 2 single-branch MSWs;
- ml8s1 (SECTOR01_ML8_S1): 8 fishbone MSWs (branched);
- x20 (SECTOR01X20_MSW2, 281k cells): 2 single-branch MSWs.

**Time steps.** `timesteps/<deck>.txt` lists the end times of the steps in
days (made by `tools/timesteps.py`; its `--` header names the runs it came
from). The list must be the steps that every run takes. It is built in
rounds:
1. Reference run: CPU, adaptive time steps, OPM's default tolerances
   (run.sh's default options, ECL output on). Its accepted steps are the first
   list.
2. CPU and GPU with this experiment's settings on the list (`run.sh` with
   `ALLOW_DIRTY=1`). Where a run fails a step, it is cut and the run leaves
   the list; the list becomes the union of the accepted steps of both runs.
   Repeat until no run fails a step.
3. If the runs still take steps that are not listed, the list becomes their
   accepted steps. This happens after a very short step in a union: OPM caps
   a step at 3 times the previous one (listed steps too), so the runs climb
   back to the list in extra steps.

msw1 (77 steps) is the union of round 1: both backends failed the same step
of the first list (76 steps). norne (362) is the steps of round 2: in round 1
the CPU and the GPU failed different steps of the first list (348), and their
union (355) needed step 3. Calibration runs, with the reasons for each list:
`results/validation/cpu_gpu_calibration/20261223` (NOTE.txt); they also ran
spe1, nowells and shutall, which took their reference runs' steps. ml8s1 (87)
and x20 (34) use validation/solution's lists unchanged, not calibrated for
this config: they were made with the same Newton settings, and that
experiment's 8 configs converge every step on them. Hypre's GPU
setup is not deterministic (0.9-3% linear iterations across repeats,
benchmark/outer_solver), so a GPU run may fail a step that converged before,
and so may any run after a change of the stack. The step check then fails, and
the list is refined the same way.

**Output.** `post()` runs `tools/compare_summary.py --tol 0.001 --same-steps
--pressure --cpu-gpu`. It checks that the GPU run took exactly the CPU run's
accepted time steps (`INFOSTEP`), then reads the summary files with
opm-common's `summary` tool and compares, against the CPU run, at every report
step:
- the cumulative oil, water and gas production and the water and gas
  injection, of the field and every well; a well's difference is divided by
  the field cumulative of the same quantity;
- the field pressure `FPR`, relative to the CPU value (and the block
  pressures `BPR` of a deck that writes them).

Plots in `<deck>/compare_cpu_gpu_<config>/`.

**Pass.** Every run exits 0; the GPU run takes the CPU run's time steps
(otherwise the comparison is invalid); every cumulative difference at the
last report step, and every pressure difference at every report step, is
within 0.001%. The summary files store single precision, so about 1e-5% is
the smallest visible difference. On norne and msw1, the calibration runs on
the final lists (round 3) measured at most 6.9e-6% for the cumulatives at the
last report step (4.2e-5% over all report steps, msw1 well A1H) and 1.2e-5%
for the pressures.

**Observed on dev/system-cpr@209cc6edc (run 20261223_162625, main@2888c63).**
Pass. Every run took its deck's committed steps (362 norne, 77 msw1, 87 ml8s1,
34 x20) without a failed step. Largest difference, GPU vs CPU: cumulatives
(field and wells) at the last report step and over all report steps, and
`FPR` over all report steps:
- norne: 8.6e-6%, 1.8e-5%, 1.2e-5%;
- msw1: 6.9e-6%, 4.2e-5% (well A1H), 5.9e-6%;
- ml8s1: 6.7e-6%, 1.1e-5%, 0;
- x20: 6.2e-6%, 1.1e-5%, 0.

Linear iterations differ by 0.2-1.1% on msw1, ml8s1 and norne, and by 7% on
x20 (2316 CPU, 2158 GPU): the Hypre hierarchies differ, the solution does not.

**Previous versions.**
- Until 23 Dec 2026: dilu smoother, ilu0 coarse solve (no AMG on both
  backends), UMFPACK, with and without stage0 and perwell; adaptive time
  steps, default tolerances; decks spe1, nowells (no wells at all), shutall
  (every well shut mid-run), norne and msw1; pass = Newton and linear
  iterations within 5% (`summarize.py --compare acc`). The coarse solve was ilu0 because Dune AMG
  has no GPU version and Hypre's host and device hierarchies differ, so an
  iteration mismatch could not tell a bug from a different coarse grid.
  Observed (run 20261206_144917, dev/system-cpr@5cb16751c): msw1 and nowells
  identical, norne within 2 of 29,575 linear iterations, spe1 and shutall up
  to 3% (e.g. shutall+stage0 833 vs 808 linear) and one time step apart.
- validation/cpu_gpu_hypre (retired 23 Dec 2026) checked Hypre on the GPU
  against Hypre on the CPU, dilu smoother, norne and msw1, iterations within
  10%. Observed (run 20261206_201731): linear iterations 1.8% apart on norne,
  1.1% on msw1. This experiment covers Hypre on both backends and compares the
  solution instead.

Replaces `pr/validation/run.sh` (archive/pr-validation).
