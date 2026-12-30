# validation/cpu_gpu

**Question.** Does the GPU backend of system_cpr compute the same solution as
the CPU backend? And does the coarse solver change it: does Dune AMG on the CPU
give the same solution as Hypre?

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
(see thesis/validation/solution). The experiment therefore pins the time steps, as
thesis/validation/solution does.

**Fixed.** `syscpr_paroverilu0_hypre_umfpack_gmres40_ps0`: paroverilu0
reservoir smoother, Hypre BoomerAMG coarse solve on the accelerator's device,
UMFPACK well solve (on the host on both backends), GMRES(40), tol 0.005; no
leading well solve (stage0) and one merged well solve (no perwell).
`--matrix-add-well-contributions=false`; ECL output on (the summary files are
what is compared).
- One smoothing step per application: no post-smoother in the CPR pressure
  stage (`ps0`), as in thesis/validation/solution, whose README explains why.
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
  the settings of thesis/validation/solution, see its README for why.

**Dune AMG against Hypre (CPU).** `syscpr_paroverilu0_amg_umfpack_gmres40_ps0`
runs on the CPU only: gpuistl has no Dune AMG. It is compared with Hypre's CPU
run, on the same time steps and with the same tolerances and threshold. The two
JSON files differ only in the coarse solver's `preconditioner` block. The two
AMGs are different algorithms (aggregation, and classical coarsening with
interpolation), so they cannot have the same configuration, only the same
settings where both have them:

| Setting | Dune AMG | Hypre BoomerAMG | Same |
|---|---|---|---|
| Cycle | one V-cycle per application | one V-cycle per application | yes |
| Smoothing steps | 1 pre, 1 post | 1 pre, 1 post | yes |
| Maximum levels | 15 | 15 | yes |
| Setup | every linear solve (`--cpr-reuse-setup=0`) | every linear solve | yes |
| Coarsest level | direct | direct | yes |
| Coarsest size | at most 1200 rows | at most 9 rows (Hypre's default, not exposed by OPM) | no |
| Smoother | ILU0 | Chebyshev (`relax_type` 16) | no |
| Coarsening | aggregates of 4-6 cells | PMIS (`coarsen_type` 8) | no |
| Strength threshold | `alpha` 1/3 | `strong_threshold` 0.5 | no, different measures |
| Interpolation | piecewise constant | extended+i (`interp_type` 6) | no |

- Two different smoothers. `ps0` removes CPR's smoother, which acts on the full
  reservoir system on the fine grid: System-CPR's reservoir smoother already
  does that step. The pre- and post-smoothing in the table is inside the
  V-cycle, on the pressure system of every AMG level, and nothing else in
  System-CPR replaces it: without it only the coarsest level corrects anything.
  Dune AMG on msw1 (28 Dec 2026), pre/post 1/1: 4037 linear iterations; 1/0:
  4245; 0/0: 4845 and a failed step (78 accepted steps instead of 77).
- Setup: OPM's default (`--cpr-reuse-setup=4`) keeps Dune's aggregation for 30
  linear solves; Hypre always redoes its setup, whatever the option
  (counted on msw1: 375 `HYPRE_BoomerAMGSetup` calls in 375 linear solves). `flow_opts()` sets 0 for the
  Dune AMG runs. On msw1 it changes 4078 linear iterations to 4037.
- Smoother: Jacobi with weight 1 (Dune `jac`, Hypre `relax_type` 7) would be the
  same in both, on both backends. Tried on msw1 (28 Dec 2026) and rejected: on
  the CPU, Hypre with it did not converge one time step (101 Newton iterations
  wasted, 78 accepted steps instead of 77), so the run leaves the pinned steps.

**Varied.** Accelerator (cpu, gpu) with Hypre; coarse solver (Hypre, Dune AMG)
on the CPU. The leading well solve (stage0) and the
per-well well solve are left to other experiments.

**Decks.** The decks of thesis/validation/solution:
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
of the first list (76 steps). norne was the 362 steps of round 2: in round 1
the CPU and the GPU failed different steps of the first list (348), and their
union (355) needed step 3. On 28 Dec 2026 day 3138.9 was added (363 steps):
the Dune AMG run failed the 30-day step from day 3129 and OPM cut it there.
The calibration runs had `post_smooth` 1; with `ps0` every run still takes the
lists' steps.
Calibration runs, with the reasons for each list:
`results/validation/cpu_gpu_calibration/20261223` (NOTE.txt); they also ran
spe1, nowells and shutall, which took their reference runs' steps. ml8s1 (87)
and x20 (34) use thesis/validation/solution's lists unchanged, not calibrated for
this config: they were made with the same Newton settings, and that
experiment's 8 configs converge every step on them. Hypre's GPU
setup is not deterministic (0.9-3% linear iterations across repeats,
benchmark/outer_solver), so a GPU run may fail a step that converged before,
and so may any run after a change of the stack. The step check then fails, and
the list is refined the same way.

**Output.** `post()` runs `tools/compare_summary.py --tol 0.001 --same-steps
--pressure`, twice: `--cpu-gpu --configs '*_hypre_*'` for the backends (below),
and `--pair` for Dune AMG against Hypre on the CPU, with the same checks. The
first checks that the GPU run took exactly the CPU run's
accepted time steps (`INFOSTEP`), then reads the summary files with
opm-common's `summary` tool and compares, against the CPU run, at every report
step:
- the cumulative oil, water and gas production and the water and gas
  injection, of the field and every well; a well's difference is divided by
  the field cumulative of the same quantity;
- the field pressure `FPR`, relative to the CPU value (and the block
  pressures `BPR` of a deck that writes them).

Plots in `<deck>/compare_cpu_gpu_<config>/` and `<deck>/compare_cpu_<config>/`.

**Pass.** Every run exits 0; the GPU run and the Dune AMG run take
the Hypre CPU run's time steps
(otherwise the comparison is invalid); every cumulative difference at the
last report step, and every pressure difference at every report step, is
within 0.001%, the threshold of thesis/validation/solution (its README says how it
was chosen). The summary files store single precision: one unit in the last
place (ulp) is 6e-6 to 1.2e-5% of a value. A field cumulative or `FPR`
therefore differs by 0 or by at least 6e-6%; a well's difference, divided by
the field cumulative, can be smaller. On norne and msw1, the calibration runs
on the final lists (round 3) measured at most 7.0e-6% for the cumulatives at
the last report step (4.2e-5% over all report steps, msw1 well A1H) and
1.2e-5% for the pressures.

**Observed with Dune AMG, on dev/system-cpr@209cc6edc (run 20261228_135034,
experiments at f876cc0).** Pass. Every run took its deck's committed steps (363
norne, 77 msw1, 87 ml8s1, 34 x20) without a failed step. In the first try
(20261228_130844) norne did not pass: the Dune AMG run cut the step from day
3129 (Newton reached 100 iterations), left the list and differed from Hypre by
up to 9.6e-3%. With day 3138.9 in the list the difference is gone.

Largest difference from Hypre on the CPU: cumulatives (field and wells) at the
last report step / `FPR` over all report steps; and linear iterations:

| Deck | Hypre GPU | Dune AMG CPU | Linear its: Hypre CPU | Hypre GPU | Dune AMG CPU |
|---|---|---|---|---|---|
| norne | 6.0e-5% / 5.7e-5% | 6.0e-5% / 5.7e-5% | 13752 | 13768 | 14854 |
| msw1 | 2.7e-6% / 6.3e-6% | 7.0e-6% / 1.0e-5% | 3678 | 3607 | 4037 |
| ml8s1 | 1.3e-5% / 1.1e-5% | 7.4e-6% / 1.1e-5% | 6730 | 6800 | 6948 |
| x20 | 3.1e-5% / 9.8e-6% | 2.5e-5% / 9.8e-6% | 2565 | 2522 | 3562 |

Dune AMG needs 3% (ml8s1) to 39% (x20) more linear iterations than Hypre on the
CPU; the solution is the same. The Newton iterations differ from Hypre's on the
CPU by at most 3.0% on the GPU (x20) and 1.3% with Dune AMG (norne). Write-up:
`claude-docs/cpu_gpu_validation_2812.tex`; the msw1 trials are in
`results/validation/cpu_gpu_calibration/20261228` (NOTE.txt).

**Observed before Dune AMG was added (dev/system-cpr@209cc6edc, run 20261226_131743, main@09c53cb with
the `ps0` change).** Pass. Every run took its deck's committed steps (362
norne, 77 msw1, 87 ml8s1, 34 x20) without a failed step. Largest difference,
GPU vs CPU: cumulatives (field and wells) at the last report step and over all
report steps, and `FPR` over all report steps:
- norne: 6.2e-5% (well E-1H), 1.9e-4% (well E-1H), 5.7e-5%;
- msw1: 2.7e-6%, 4.1e-5%, 6.3e-6%;
- ml8s1: 1.3e-5%, 1.7e-5%, 1.1e-5%;
- x20: 3.1e-5%, 3.4e-5%, 9.8e-6%.

The final differences are 1 (msw1), 2 (ml8s1), 5 (x20) and 29 ulps (norne) of
the vector they come from. The norne one arises mostly in one step (day 2224
to 2227), which the CPU run converged in 3 Newton iterations and the GPU run in
4: Newton stopped at different points within the tolerance, and the
cumulative keeps the offset. The CPU run is the odd one out: both runs of
20261223_162625 also took 4 iterations there, and the GPU run agrees with them
within 1.7e-5%. On x20, too, the GPU run agrees with those runs (within
6.2e-6%) better than the CPU run does (2.5e-5%).

The values are computed from the stored single-precision numbers; `post()`
uses the `summary` tool's 9-digit decimals and can print a one-ulp difference
up to about 10% off.

Linear iterations, GPU against CPU: 0.0% on norne (13,751 both), -1.9% on
msw1, +1.0% on ml8s1, -1.7% on x20. The Hypre hierarchies differ, the solution
does not.

**Previous versions.**
- Until 26 Dec 2026: the same experiment with `post_smooth` 1, so System-CPR
  smoothed twice per application. Passed in run 20261223_162625: final
  differences at most 8.6e-6% (one ulp on every deck), 4.2e-5% over all report
  steps, `FPR` 1.2e-5%; linear iterations 0.2-1.1% apart on msw1, ml8s1 and
  norne, 7% on x20. Write-up: `claude-docs/cpu_gpu_validation_2312.tex`.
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
