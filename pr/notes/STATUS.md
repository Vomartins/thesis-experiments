# Status of the PR work (30 December 2026)

Current PR: [OPM/opm-simulators#7615](https://github.com/OPM/opm-simulators/pull/7615),
"GPU backend for the system_cpr preconditioner". Draft, no comments or reviews.

- Branch: `pr/gpu-system-solver`, on the `personal` remote (Vomartins)
- Worktree: `pr/opm-simulators-gpusystem`
- Head: `80f48e4bd`, the fix on top of `5c4889c20` (the merge of upstream/master
  `41b8d4cf8` made on GitHub)

The merge commit `5c4889c20` does not compile. This is fixed in `80f48e4bd`,
pushed on 30 December.

## Problems in the merge

1. **`system/SystemPreconditioner.hpp`: compile error.** Upstream `b84c3168f`
   moved the method bodies to `SystemPreconditioner_impl.hpp`. The merge kept
   the PR's bodies in the header and upstream's bodies, which have no `Backend`
   parameter, in `_impl.hpp`. `SystemPreconditioner.cpp` fails with 13 errors;
   upstream and the PR head before the merge (`80b40b231`) both pass the same
   check.
2. **`ISTLSolverRuntimeOptionProxy.hpp`: breaks CUDA builds only.** Both
   `#elif HAVE_CUDA` and `#else` were kept, so a CUDA build included no GPU
   solver header. HIP builds do not show this.

## Fix (`80f48e4bd`, 4 files)

- `SystemPreconditioner.hpp`: declarations only, duplicate includes removed.
- `SystemPreconditioner_impl.hpp`: the PR's `Backend` bodies, code unchanged.
- `gpuistl/GpuSystemPreconditioner.cpp`: includes the `_impl` header.
- `ISTLSolverRuntimeOptionProxy.hpp`: stray `#elif` removed.

## Checks on the fixed code

HIP build (gfx1100, Hypre `w32-nounified`) against opm-common `30e705ab1` (plus
the local FindHYPRE patch) and opm-grid `e180df63`:

- `flow_blackoil` builds.
- `test_GpuSystemTypes`, `test_setuppropertytree`, `test_WellMatrixMerger` and
  `test_SystemCprwPressureStage` pass.
- SPE1CASE1 with the built-in `system_cpr` configuration:

| | Newton | Linear | In PR description |
|---|---|---|---|
| CPU | 324 | 573 | 324 / 573 |
| GPU | 329 | 599 | 327 / 605 |

Not checked: a CUDA compile (only the proxy's include selection was), MPI
runs, Norne, decks without wells or with shut wells.

## Folders

| Folder | Branch | Content | Merging it with `5c4889c20` |
|---|---|---|---|
| `opm-simulators` (root) | `dev/system-cpr` | experiment stack | conflict in `SystemPreconditioner.hpp` |
| `pr/opm-simulators-gpusystem` | `pr/gpu-system-solver` | PR 7615 | - |
| `pr/opm-simulators` | `pr/system-cpr-per-well-solve` | per-well well solve | no text conflict |
| `pr/opm-simulators-gpuwell` | `pr/gpu-system-well-solve` | well solve on the GPU | conflict in `SystemPreconditioner.hpp` |
| `pr/opm-simulators-stage0` | `pr/system-cpr-stage0` | leading well solve (WIP) | no text conflict |
| `pr/opm-simulators-paroverilu0` | `pr/gpu-paroverilu0` | `paroverilu0` on the GPU | no text conflict |
| `pr/opm-simulators-reuse` | `pr/system-cpr-reuse-setup` | `--cpr-reuse-setup` fix; based on upstream, not on the PR | no text conflict |

Changed today: the merge had been pulled into the root tree, which was on
`pr/gpu-system-solver`. The root is back on `dev/system-cpr` (`209cc6edc`), and
the PR branch has its own worktree. No other folder was changed.

`pr/opm-simulators` has a misleading name; `opm-simulators-perwell` would fit
the others. It was not renamed: its build directory stores absolute paths and
would need a clean build.

## Next steps

1. Before building the PR with `build.sh -s`: it uses the root opm-common and
   opm-grid, which on 30 December were 479 and 207 commits behind upstream.
   Building the merged PR against them was not tried. Updating them also
   changes the experiment stack.
2. Update the branches based on the PR (per-well, gpuwell, stage0,
   paroverilu0). The conflicts above were tested against the merge without the
   fix. With the fix, expect conflicts in every branch that edits method bodies
   in `SystemPreconditioner.hpp` (per-well, gpuwell, stage0): those edits now
   belong in `SystemPreconditioner_impl.hpp`.
3. Minor: the GPU solver ignores the new upstream JSON option
   `partial_volume_limit` for true-IMPES weights. It always uses the default
   (5.0), which is also the CPU default. `ISTLSolverGPUSystem.hpp` would have
   to pass `TrueImpesWeightsOptions` to `getTrueImpesWeights`.
