# Archive: results from before the reorganization (Dec 2026)

Read-only record of the experiments run between April and December 2026,
before `experiments/` existed. Paths are kept relative to the old layout, so a
reference in `claude-docs/` maps by prefix:

| Old path in docs | Here |
|---|---|
| `benchmark/...` | `archive/benchmark/...` |
| `pr/validation/...` | `archive/pr-validation/...` |
| root `run.sh`, `experiment_hypre.sh`, `run-hypre-gpu.sh`, `rebuild.sh`, `build-profile.sh`, `systemsolve_system_*.json`, `gpu_systemsolver.json` | `archive/root/` |

Older docs (June 2026) cite `benchmark/logs/`, `benchmark/properties/` and
`benchmark/output_*`. Those paths had already been removed before December
2026 and are not here.

**Pruned (Dec 2026, 10 GB → 0.8 GB).**
- Deleted:
  - ECL outputs (`*.UNRST *.SMSPEC *.UNSMRY *.ESMRY *.EGRID *.INIT *.RFT`);
  - the experiment2 matrix dumps (`*.mtx`, written by exp/ extraction code that
    is not in the experiment stack);
  - `benchmark/experiment1/output/`;
  - `__pycache__`.
- Kept: logs, PRT, DBG, INFOSTEP/INFOITER, summaries, db, figures.
- The rocprofv3 kernel trace is gzipped.

**Provenance caveat.** Only `benchmark/experiment2`, `benchmark/hypre` and
`benchmark/sim-comparison` logged the opm-simulators commit. The
`pr-validation/out*` runs did not; the code is inferred below from the
worktree each script used and from the dates.

## What each old experiment measured, and where it went

| Old | When | Code | Measured | New experiment |
|---|---|---|---|---|
| `benchmark/experiment1` | Apr–Jul 2026 | CPU system solver before upstream merge (PR #7111) | Outer bicgstab/flexgmres/gmres × well solver (umfpack, BiCGStab+dilu/ilu0, Krylov) vs CPR; SECTOR01_MSW1, NORNE_ATW2013 1A/1B/2A/3A MSW; tol 1e-3, maxiter 20 | benchmark/outer_solver |
| `benchmark/experiment2` | Sep–Oct 2026 | `gpu_system_port_v2` @ 059d0f9c9-dirty | Residual histories (verbosity 2, tol 1e-6) on MSW-3D; matrix dumps for a spectral analysis | benchmark/convergence |
| `benchmark/sim-comparison` | Sep–Oct 2026 | `gpu_system_port_v2` @ 059d0f9c9-dirty | Well production rates of system_cpr (exact/linear well) vs CPRW baseline, NORNE_ATW2013_2B_MSW | validation/solution |
| `benchmark/hypre` | 7–8 Nov 2026 | `pr/system-cpr-stage0` @ 80b40b231-dirty | Hypre CPU vs GPU coarse solve with stage0 and ILU0 well solve (3/10/20 sweeps), SECTOR01_MSW1 and NORNE; `run_*.out` are the wave32 / unified-memory investigation (claude-docs/gpu_hypre_*.tex) | benchmark/coarse_solver, benchmark/well_solver |
| `pr-validation/out`, `out_prev_*` | 21–25 Oct 2026 | pr/gpu-system-solver (v2/v3) | GPU vs CPU iteration counts: SPE1, SPE1CASE2_NOWELLS, SPE1_SHUTALL | validation/cpu_gpu |
| `pr-validation/out_base`, `out_stage0`, `out_msw1_nohypre*` | 3 Nov 2026 | pr/system-cpr-stage0 (WIP) | First stage0 and ILU0-well checks | validation/well_solve, benchmark/well_solver |
| `pr-validation/out_hypre*`, `out_default_hypre` | 10 Nov 2026 | pr/opm-simulators | system_cpr with Hypre after the wave32 fix | benchmark/coarse_solver |
| `pr-validation/out_perwell_cpu` | 11–12 Nov 2026 | pr/system-cpr-per-well-solve (uncommitted) | Merged vs per-well well solve, CPU | validation/well_solve |
| `pr-validation/out_stage0_cmp*`, `out_norne*_cmp`, `out_norne_hypre_wellilu0`, `out_sector01x20_*` | 25–26 Nov 2026 | pr/opm-simulators-stage0 (`build/`, `build-hypre/`) | Stage 0, outer solver, coarse solve, CPRW comparison on SECTOR01_MSW1, NORNE, SECTOR01X20_MSW2. Ad-hoc commands; see claude-docs/system_cpr_stage0_outer_solver_benchmarks.tex | benchmark/outer_solver, benchmark/coarse_solver, benchmark/well_solver |
| `pr-validation/out_gpuwell` | 2–3 Dec 2026 | pr/gpu-system-well-solve (e86fa6293 and earlier) | Host UMFPACK vs device ILU0 vs cyclic reduction well solve, GPU, GMRES(40), Hypre; MSW1, NORNE, X20 | validation/well_solve, benchmark/well_solver |
| `pr-validation/out_rocprof` | 3 Dec 2026 | pr/gpu-system-well-solve | rocprofv3 of the device well solve (claude-docs/gpu_system_cpr_device_well_solve.tex) | not carried over (manual profiling) |

Old configs and their generated counterparts: [CONFIG_MAP.md](CONFIG_MAP.md).
