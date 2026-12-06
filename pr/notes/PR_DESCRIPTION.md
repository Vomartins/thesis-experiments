Title: GPU backend for the system_cpr preconditioner

This PR adds a GPU version of the full system solver with System CPR
preconditioner (#7111). It is selected with

    --linear-solver=system_cpr --linear-solver-accelerator=gpu --matrix-add-well-contributions=false

The reservoir sub-solvers (smoother and CPR) run on the GPU. The well
sub-solver stays on the CPU and is configured by `well_solver`, as on the CPU
path. Both the default direct solve (UMFPACK) and an approximate solve
(`loopsolver` with ILU0 and a fixed number of iterations) work. The well
system is small, so moving its right-hand side and solution between host and
device costs little. Only sequential runs are supported.

## Commits

1. **OPM_HOST_DEVICE on `GroupStateHelper::wellState()`.** Without this,
   hipcc fails to compile when it is used as the C++ compiler.
2. **Non-square matrices in `GpuSparseMatrixGeneric`.** This adds an
   optional column count and `M()`. It is only allowed for scalar CSR, and
   it is needed for the 3x4 and 4x3 coupling blocks.
3. **Backend and block-type template parameters.** The CPU classes are
   edited in place rather than duplicated. `SystemPreconditioner` gets a
   trailing `Backend` traits parameter, which defaults to `CpuSystemBackend`.
   `SystemMatrix` gets a trailing `Blocks` parameter, which defaults to the
   CPU block types. Existing code that uses
   `SystemPreconditioner<Scalar, ResOp, ResComm>` and `SystemMatrix<Scalar>`
   does not change, and CPU behaviour does not change. This commit builds on
   its own.
4. **GPU backend**, in `gpuistl/` and registered through
   `ADD_CUDA_OR_HIP_FILE` like `ISTLSolverGPUISTL`:
   - `GpuSystemTypes.hpp`: `GpuSystemVector`, plus `GpuSystemMatrix` as an
     alias of `SystemMatrix` over device blocks. A is block-sparse. B, C and
     D are stored as scalar CSR, because their blocks are non-square and they
     are empty when no well is open. `GpuSystemVector` is a separate type
     because `SystemVector` is a `Dune::MultiTypeBlockVector`, which cannot
     hold GPU vectors.
   - `GpuSystemBackend.hpp`: the GPU traits, and the `GpuSystemPreconditioner`
     alias of `SystemPreconditioner`. The reservoir solvers go through
     `FlexibleSolverWrapper`, and the well solver (a CPU `FlexibleSolver`)
     runs on a host copy of D. Members that only one backend uses are
     `ConditionalStorage`, so the CPU instantiation keeps its upstream layout.
   - `ISTLSolverGPUSystem.hpp`: merges and uploads the well blocks. While the
     well structure is unchanged only the values are uploaded. When the
     structure changes it calls `updateForChangedWellStructure()`.
   - Registers `system_cpr` for the GPU system operator.
     `FlexibleSolverWrapper` is now instantiated for `Dune::Communication<int>`.
   - The reservoir smoother, reservoir solver and well solver are configured
     as on the CPU, through the `reservoir_smoother`, `reservoir_solver` and
     `well_solver` sections of a JSON file. The reservoir sub-solvers can use
     any preconditioner available for GPU operators (e.g. `ilu0`, `dilu`,
     `jac`, or `cpr` with an AMG or ILU0 coarse solve). The well solver can
     use any CPU configuration (e.g. `umfpack`, or `loopsolver` with `ilu0`).
   - The CPU defaults in `setupSystemCPR` (`paroverilu0` smoother, Dune AMG
     coarse solve) are not available for GPU operators. With the GPU
     accelerator, the built-in `system_cpr` configuration (no JSON file)
     therefore uses a `dilu` reservoir smoother and the GPU AMG backend
     (Hypre or AMGX) for the CPR coarse solve.
   - New test `test_GpuSystemTypes`. It compares `SystemMatrix` over GPU
     blocks against `SystemMatrix` over CPU blocks, including the case with
     no wells.

## Not supported on GPU (yet)

- The CPRW pressure stage (`add_wells`) throws an error.
- MPI runs are not supported.
- `flexgmres` is not available for GPU operators, so use `bicgstab` or
  `gmres`.

## Testing

Tested with ROCm 7.1.1 on gfx1100, a HIP build (`CONVERT_CUDA_TO_HIP=ON`).
The CUDA build was not tested.

- `test_GpuSystemTypes`, `test_setuppropertytree`, `test_WellMatrixMerger`
  and `test_SystemCprwPressureStage` pass.
- In the first four tables, CPU and GPU runs use the same JSON
  configuration, so both run the same algorithm: a DILU smoother, and either
  an ILU0 or a Hypre BoomerAMG coarse solve.

| Case | Newton (CPU / GPU) | Linear (CPU / GPU) | Linear solve time (CPU / GPU) |
|---|---|---|---|
| SPE1CASE1 | 368 / 366 | 1543 / 1554 | |
| SPE1CASE2_NOWELLS | 16 / 16 | 33 / 33 | |
| SPE1CASE1, all wells shut for year 2, then reopened | 132 / 130 | 462 / 466 | |
| NORNE_ATW2013 | 2092 / 2104 | 19701 / 19885 | 564 s / 326 s |

The same configuration, but with an approximate well solver (`loopsolver`
with ILU0 and 10 iterations) instead of UMFPACK:

| Case | Newton (CPU / GPU) | Linear (CPU / GPU) | Linear solve time (CPU / GPU) |
|---|---|---|---|
| SPE1CASE1 | 373 / 368 | 1573 / 1542 | |
| SPE1CASE2_NOWELLS | 16 / 16 | 33 / 33 | |
| SPE1CASE1, all wells shut for year 2, then reopened | 136 / 133 | 479 / 459 | |
| NORNE_ATW2013 | 2154 / 2138 | 20529 / 20198 | 585 s / 326 s |

With Hypre BoomerAMG instead of ILU0 as the coarse solve (same BoomerAMG
options on CPU and GPU), and UMFPACK as the well solver:

| Case | Newton (CPU / GPU) | Linear (CPU / GPU) | Linear solve time (CPU / GPU) |
|---|---|---|---|
| SPE1CASE1 | 330 / 326 | 533 / 529 | |
| SPE1CASE2_NOWELLS | 16 / 16 | 11 / 12 | |
| SPE1CASE1, all wells shut for year 2, then reopened | 118 / 114 | 156 / 152 | |
| NORNE_ATW2013 | 1480 / 1468 | 3684 / 3604 | 198 s / 165 s |

The same, with `loopsolver` with ILU0 and 10 iterations as the well solver:

| Case | Newton (CPU / GPU) | Linear (CPU / GPU) | Linear solve time (CPU / GPU) |
|---|---|---|---|
| SPE1CASE1 | 336 / 328 | 536 / 530 | |
| SPE1CASE2_NOWELLS | 16 / 16 | 11 / 12 | |
| SPE1CASE1, all wells shut for year 2, then reopened | 122 / 117 | 156 / 149 | |
| NORNE_ATW2013 | 1503 / 1487 | 3766 / 3716 | 204 s / 168 s |

The built-in configuration (`--linear-solver=system_cpr`, no JSON file) is
different on the two backends: on the CPU it uses a `paroverilu0` smoother and
Dune AMG, and on the GPU a `dilu` smoother and Hypre BoomerAMG. Both were run
with the Hypre build described below:

| Case | Newton (CPU / GPU) | Linear (CPU / GPU) | Linear solve time (CPU / GPU) |
|---|---|---|---|
| SPE1CASE1 | 324 / 327 | 573 / 605 | |
| SPE1CASE2_NOWELLS | 16 / 16 | 0 / 11 | |
| SPE1CASE1, all wells shut for year 2, then reopened | 115 / 118 | 161 / 176 | |
| NORNE_ATW2013 | 1469 / 1472 | 4242 / 3991 | 111 s / 138 s |

Upstream's `--linear-solver=cpr_trueimpes --linear-solver-accelerator=gpu`
also runs SPE1CASE1 with this build (326 Newton, 488 linear iterations).

**Hypre on AMD RDNA GPUs:** with the Hypre 2.32.0 HIP build, GPU BoomerAMG
aborts in `HYPRE_BoomerAMGSolve` (error code 1) or hangs on this machine. This
happens with upstream's GPU `cpr_trueimpes` and with Hypre's own `ij` test
driver too, so it is not caused by this PR. The cause is that Hypre sets
`HYPRE_WARP_SIZE` to 64 for every HIP target, but RDNA GPUs such as gfx1100
run in wave32. The runs above use a Hypre build patched locally to use a warp
size of 32. That build also leaves out `--enable-unified-memory`, because on
GPUs without XNACK managed memory is not migrated to the device and Hypre is
several times slower. CUDA builds and wave64 AMD GPUs (CDNA) should not be
affected by the warp size problem.

🤖 Written with the assistance of [Claude Code](https://claude.com/claude-code)
