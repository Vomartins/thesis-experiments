# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a research extension of the [Open Porous Media (OPM)](https://opm-project.org/) flow simulator, focused on benchmarking and evaluating linear system solver configurations for petroleum reservoir simulation. The main research contribution is the **full system solver with System CPR preconditioner** (`system_cpr`: reservoir smoother, reservoir pressure solve, well solve), on CPU and GPU (HIP, gfx1100).

opm-syssolver itself is a git repo holding only the build script, `experiments/`, docs and archive docs. The OPM trees are separate repos and are git-ignored.

## Layout

```
build.sh                  builds the experiment stack (or a PR worktree)
opm-common/ opm-grid/ opm-simulators/   experiment stack; opm-simulators on dev/system-cpr
pr/opm-simulators*        git worktrees of opm-simulators for upstream PR branches (PR work only)
pr/notes/                 PR description drafts and build logs
install/hypre-w32*        patched Hypre builds (wave32; -nounified is the one linked)
experiments/lab/          ongoing work: configs, runner, tools, validation/, benchmark/, paper/, results/
experiments/thesis/       experiments in the thesis, frozen copy of what they need (same layout)
archive/                  pre-Dec-2026 results (pruned) + README.md and CONFIG_MAP.md
docs/                     porting_to_gpu.md (GPU porting rules, must follow), CONTRIBUTING.md
claude-docs/              LaTeX write-ups
```

`dev/system-cpr` = `pr/gpu-system-solver` + merges of `pr/system-cpr-per-well-solve`, `pr/gpu-system-well-solve` and `pr/system-cpr-stage0`. Feature work goes on the `pr/*` branches (in the `pr/` worktrees); merge them into `dev/system-cpr` again for experiments.

## Build

```bash
./build.sh                       # Release, all modules, nproc jobs
./build.sh -c -j 12              # clean build
./build.sh -t RelWithDebInfo opm-simulators
./build.sh -s pr/opm-simulators-gpuwell opm-simulators   # build a PR worktree against the root deps
./build.sh -T "test_GpuSystemTypes test_setuppropertytree" opm-simulators   # plus test targets
```

opm-common and opm-grid build with g++. opm-simulators builds with hipcc for gfx1100 (`CONVERT_CUDA_TO_HIP=ON`) and links Hypre from `install/hypre-w32-nounified`, because `/opt/hypre`'s GPU AMG is broken on gfx1100. opm-common is on local branch `syssolver` (upstream + FindHYPRE.cmake hint fix).

### Run tests
```bash
cd opm-simulators/build
ctest -R <test_name>     # use ctest: some tests read JSON fixtures from the test directory
```

## Running Simulations

Use the experiment runner (`experiments/README.md`: lab vs thesis and how to move an experiment; `experiments/lab/README.md`: the methodology). New work goes in `lab/`; change `thesis/` only to add a finished experiment or fix a bug:

```bash
cd experiments/lab                # or experiments/thesis
./run.sh validation/cpu_gpu
./run.sh benchmark/well_solver "x20"      # filter cases
DRY_RUN=1 ./run.sh benchmark/outer_solver
configs/make-configs.sh --all             # after editing an experiment.conf
```

Configs are generated from their names, e.g. `syscpr_dilu_hypre_cr_gmres40`. The grammar is at the top of `experiments/lab/configs/make-configs.sh`; never hand-edit a config JSON. Common defaults: tol 0.005, GMRES(40), dilu smoother, umfpack well solve.

Direct use:
```bash
./opm-simulators/build/bin/flow_blackoil <DECK.DATA> --linear-solver=system_cpr \
    --linear-solver-accelerator=cpu|gpu --matrix-add-well-contributions=false
./opm-simulators/build/bin/flow_blackoil <DECK.DATA> --linear-solver=experiments/lab/configs/<name>.json ...
```

The system solver is selected by `--linear-solver` alone (`--use-system-solver` was removed upstream). Only the 3-equation black-oil model is supported.

## Architecture

### Module Dependency Chain
```
opm-common  →  opm-grid  →  opm-simulators
```

### Solver Configuration JSON Structure
```json
{
  "solver": "bicgstab|gmres|flexgmres", "maxiter": "40", "restart": "40", "tol": "0.005",
  "preconditioner": {
    "type": "system_cpr",
    "leading_well_solve": "false", "per_well_solve": "false",
    "reservoir_smoother": { "solver": "loopsolver", "preconditioner": { "type": "dilu" } },
    "reservoir_solver":   { "solver": "loopsolver", "preconditioner": { "type": "cpr", "coarsesolver": { ... } } },
    "well_solver": { "solver": "umfpack|cyclic_reduction|loopsolver|preconditioner2inverseoperator|bicgstab",
                     "preconditioner": { "type": "ilu0" } }
  }
}
```

### Key Source Locations in opm-simulators
- `opm/simulators/linalg/system/` — SystemMatrix, SystemPreconditioner (CPU, and GPU via Backend traits), WellMatrixMerger
- `opm/simulators/linalg/gpuistl/GpuSystem*.hpp`, `ISTLSolverGPUSystem.hpp`, `GpuWellCyclicReduction.hpp` — GPU backend and device well solve
- `opm/simulators/linalg/setupPropertyTree.cpp` — `setupSystemCPR` (built-in defaults)
- `opm/simulators/wells/` — well modeling

## Key Dependencies
- DUNE modules (≥ 2.9), CMake ≥ 3.23, OpenMP, ROCm (hipcc, gfx1100)
- Hypre 2.32 patched for wave32: `install/hypre-w32-nounified`
- Python 3 with matplotlib; `jq`
- Test decks in `~/Dev/opm-tests`
