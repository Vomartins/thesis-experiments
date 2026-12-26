# Old solver configs → generated configs

Every solver JSON that existed before the reorganization (Dec 2026), and its
counterpart in `experiments/lab/configs/` under the name grammar of
`make-configs.sh`. The old files are kept next to their results in this
archive, and in the first commit of the opm-syssolver repo (bcb46ef).

- **identical**: same content as the generated config.
- **equivalent**: same settings; only the spelling differs (`"1.0"` vs
  `"1"`, or a tol that has no effect).
- **nearest**: the generated config with the same axes. The old file differs
  in the listed keys (old→new). Abbreviations: p = preconditioner,
  rs = reservoir_solver, cs = coarsesolver.
- **dropped**: not expressible in the grammar. The settings are no longer
  used: `opmilu0` and `jac` smoothers from the early GPU port, and Krylov well
  solves preconditioned with `paroverilu0`, which the BiCGStab/GMRES + ILU0
  well solve replaces.

Only the configs named in an `experiments/lab/*/*/experiment.conf` are actually
generated; the names in this table that no experiment uses can be generated on
demand with `experiments/lab/configs/make-configs.sh <name>`.

Two systematic changes:
- Hypre configs no longer set `use_gpu`. It then follows the accelerator, which
  is what the old cpu/gpu file pairs did by hand.
- `(f)gmres` now always sets `restart` = `maxiter`. The old files without
  `restart` used OPM's default.

| Old file (under archive/) | Generated name | Status |
|---|---|---|
| `benchmark/experiment1/base_default_properties.json` | `cprw_paroverilu0_amg_bicgstab20_tol0.001` | was plain cpr (no wells); nearest is OPM default cprw; nearest; old differs in p.add_wells: false→true; p.type: cpr→cprw; p.well_coarse_diagonal: None→row_sum |
| `benchmark/experiment1/base_properties.json` | — | dropped: not expressible (unknown well solver 'bicgstabparoverilu0') |
| `benchmark/experiment1/properties/cpu_systemsolver_hypre.json` | `syscpr_ilu0_hypre_umfpack_fgmres100_ps0_v2_tol0.001` | nearest; old differs in p.rs.p.cs.p.use_gpu: False→None; p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→ilu0; p.well_solver.maxiter: 1→20; p.well_solver.p.type: paroverilu0→ilu0 (+2 more) |
| `benchmark/experiment1/properties/cpu_systemsolver_no_hypre.json` | `syscpr_ilu0_amg_umfpack_fgmres100_ps0_v2_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→ilu0; p.well_solver.maxiter: 100→20; p.well_solver.p.type: paroverilu0→ilu0; p.well_solver.tol: 1e-6→1e-3 (+1 more) |
| `benchmark/experiment1/properties/default_bicgstab.json` | `cprw_paroverilu0_amg_bicgstab20_tol0.001` | was plain cpr (no wells); nearest is OPM default cprw; nearest; old differs in p.add_wells: false→true; p.type: cpr→cprw; p.well_coarse_diagonal: None→row_sum |
| `benchmark/experiment1/properties/default_flexgmres.json` | `cprw_paroverilu0_amg_fgmres20_tol0.001` | was plain cpr (no wells); nearest is OPM default cprw; nearest; old differs in p.add_wells: false→true; p.type: cpr→cprw; p.well_coarse_diagonal: None→row_sum; restart: None→20 |
| `benchmark/experiment1/properties/default_gmres.json` | `cprw_paroverilu0_amg_gmres20_tol0.001` | was plain cpr (no wells); nearest is OPM default cprw; nearest; old differs in p.add_wells: false→true; p.type: cpr→cprw; p.well_coarse_diagonal: None→row_sum; restart: None→20 |
| `benchmark/experiment1/properties/gpu_systemsolver.json` | — | dropped: not expressible (unknown smoother 'opmilu0') |
| `benchmark/experiment1/properties/gpu_systemsolver_hypre_cpu.json` | — | dropped: not expressible (unknown smoother 'opmilu0') |
| `benchmark/experiment1/properties/gpu_systemsolver_hypre_gpu.json` | — | dropped: not expressible (unknown smoother 'opmilu0') |
| `benchmark/experiment1/properties/gpu_systemsolver_no_hypre.json` | — | dropped: not expressible (unknown smoother 'opmilu0') |
| `benchmark/experiment1/properties/gpu_systemsolver_verbose.json` | — | dropped: not expressible (unknown smoother 'opmilu0') |
| `benchmark/experiment1/properties/systemsolver_bicgstab_bicgstab.json` | — | dropped: not expressible (unknown well solver 'bicgstabparoverilu0') |
| `benchmark/experiment1/properties/systemsolver_bicgstab_dilu.json` | `syscpr_paroverilu0_amg_bicgstabdilu_bicgstab20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0 |
| `benchmark/experiment1/properties/systemsolver_bicgstab_ilu0.json` | `syscpr_paroverilu0_amg_bicgstabilu0_bicgstab20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0 |
| `benchmark/experiment1/properties/systemsolver_bicgstab_umfpack.json` | `syscpr_paroverilu0_amg_umfpack_bicgstab20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; p.well_solver.p.type: paroverilu0→ilu0 |
| `benchmark/experiment1/properties/systemsolver_flexgmres_dilu.json` | `syscpr_paroverilu0_amg_bicgstabdilu_fgmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; restart: None→20 |
| `benchmark/experiment1/properties/systemsolver_flexgmres_flexgmres.json` | — | dropped: not expressible (unknown well solver 'fgmresparoverilu0') |
| `benchmark/experiment1/properties/systemsolver_flexgmres_ilu0.json` | `syscpr_paroverilu0_amg_bicgstabilu0_fgmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; restart: None→20 |
| `benchmark/experiment1/properties/systemsolver_flexgmres_umfpack.json` | `syscpr_paroverilu0_amg_umfpack_fgmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; p.well_solver.p.type: paroverilu0→ilu0; restart: None→20 |
| `benchmark/experiment1/properties/systemsolver_gmres_dilu.json` | `syscpr_paroverilu0_amg_bicgstabdilu_gmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; restart: None→20 |
| `benchmark/experiment1/properties/systemsolver_gmres_gmres.json` | — | dropped: not expressible (unknown well solver 'gmresparoverilu0') |
| `benchmark/experiment1/properties/systemsolver_gmres_ilu0.json` | `syscpr_paroverilu0_amg_bicgstabilu0_gmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; restart: None→20 |
| `benchmark/experiment1/properties/systemsolver_gmres_umfpack.json` | `syscpr_paroverilu0_amg_umfpack_gmres20_ps0_tol0.001` | nearest; old differs in p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→paroverilu0; p.well_solver.p.type: paroverilu0→ilu0; restart: None→20 |
| `benchmark/experiment2/properties/cpu_systemsolver_hypre.json` | `syscpr_ilu0_hypre_umfpack_fgmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.use_gpu: False→None; p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→ilu0; p.well_solver.maxiter: 1→20; p.well_solver.p.type: paroverilu0→ilu0 (+2 more) |
| `benchmark/experiment2/properties/default_fgmres.json` | `cprw_paroverilu0_amg_fgmres100_v2_tol1e-06` | nearest; old differs in p.well_coarse_diagonal: None→row_sum; restart: None→100 |
| `benchmark/experiment2/properties/systemsolver_hypre_exact_well.json` | `syscpr_ilu0_hypre_umfpack_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+15 more) |
| `benchmark/experiment2/properties/systemsolver_hypre_krylov_well.json` | — | dropped: not expressible (unknown well solver 'gmresparoverilu0') |
| `benchmark/experiment2/properties/systemsolver_hypre_linear_well.json` | `syscpr_ilu0_hypre_loopilu0m3_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+11 more) |
| `benchmark/experiment2/properties/systemsolver_hypre_linear_well_dilu.json` | `syscpr_ilu0_hypre_loopdilum3_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+11 more) |
| `benchmark/hypre/syscpr_hypre_cpu_stage0_well_ilu0_10.json` | `syscpr_dilu_hypre_loopilu0m10_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: false→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_cpu_stage0_well_ilu0_20.json` | `syscpr_dilu_hypre_loopilu0m20_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: false→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_cpu_stage0_well_ilu0_3.json` | `syscpr_dilu_hypre_loopilu0m3_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: false→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_cpu_stage0_well_umfpack.json` | `syscpr_dilu_hypre_umfpack_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: false→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_gpu_stage0_well_ilu0_10.json` | `syscpr_dilu_hypre_loopilu0m10_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: true→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_gpu_stage0_well_ilu0_20.json` | `syscpr_dilu_hypre_loopilu0m20_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: true→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_gpu_stage0_well_ilu0_3.json` | `syscpr_dilu_hypre_loopilu0m3_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: true→None; restart: None→20 |
| `benchmark/hypre/syscpr_hypre_gpu_stage0_well_umfpack.json` | `syscpr_dilu_hypre_umfpack_gmres20_ps0_stage0` | nearest; old differs in p.rs.p.cs.p.use_gpu: true→None; restart: None→20 |
| `benchmark/sim-comparison/properties/baseline_gmres.json` | `cprw_paroverilu0_amg_gmres100_v2_tol1e-06` | nearest; old differs in p.well_coarse_diagonal: None→row_sum; restart: None→100 |
| `benchmark/sim-comparison/properties/systemsolver_hypre_exact_well.json` | `syscpr_ilu0_hypre_umfpack_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+14 more) |
| `benchmark/sim-comparison/properties/systemsolver_hypre_linear_well_10.json` | `syscpr_ilu0_hypre_loopilu0m10_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+11 more) |
| `benchmark/sim-comparison/properties/systemsolver_hypre_linear_well_3.json` | `syscpr_ilu0_hypre_loopilu0m3_gmres100_ps0_v2_tol1e-06` | nearest; old differs in p.rs.p.cs.p.agg_interp_type: None→6; p.rs.p.cs.p.agg_num_levels: None→0; p.rs.p.cs.p.agg_trunc_factor: None→0.3; p.rs.p.cs.p.coarsen_type: None→8; p.rs.p.cs.p.interp_type: None→6 (+11 more) |
| `pr-validation/cprw_default_gmres40.json` | `cprw_paroverilu0_amg_gmres40` | identical |
| `pr-validation/syscpr_duneamg_gmres40.json` | `syscpr_dilu_amg_umfpack_gmres40` | identical |
| `pr-validation/syscpr_duneamg_ps0_addwells_gmres40.json` | `syscpr_dilu_amg_umfpack_gmres40_ps0_addwells_rowsum` | identical |
| `pr-validation/syscpr_duneamg_ps0_gmres40.json` | `syscpr_dilu_amg_umfpack_gmres40_ps0` | identical |
| `pr-validation/syscpr_hypre.json` | `syscpr_dilu_hypre_umfpack_bicgstab20` | equivalent |
| `pr-validation/syscpr_hypre_bicgstab40.json` | `syscpr_dilu_hypre_umfpack_bicgstab40` | identical |
| `pr-validation/syscpr_hypre_gmres40.json` | `syscpr_dilu_hypre_umfpack_gmres40` | identical |
| `pr-validation/syscpr_hypre_gpuwell_cr_gmres40.json` | `syscpr_dilu_hypre_cr_gmres40` | identical |
| `pr-validation/syscpr_hypre_gpuwell_loop3_gmres40.json` | `syscpr_dilu_hypre_loopilu0m3_gmres40` | identical |
| `pr-validation/syscpr_hypre_gpuwell_p2io_gmres40.json` | `syscpr_dilu_hypre_p2ioilu0_gmres40` | identical |
| `pr-validation/syscpr_hypre_ps0_gmres40.json` | `syscpr_dilu_hypre_umfpack_gmres40_ps0` | identical |
| `pr-validation/syscpr_hypre_stage0_bicgstab40.json` | `syscpr_dilu_hypre_umfpack_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_stage0_gmres40.json` | `syscpr_dilu_hypre_umfpack_gmres40_stage0` | identical |
| `pr-validation/syscpr_hypre_wellilu0.json` | `syscpr_dilu_hypre_loopilu0m10_bicgstab20` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m10_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m10_bicgstab40` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m10_gmres40.json` | `syscpr_dilu_hypre_loopilu0m10_gmres40` | identical |
| `pr-validation/syscpr_hypre_wellilu0m10_stage0_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m10_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m10_stage0_gmres40.json` | `syscpr_dilu_hypre_loopilu0m10_gmres40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m20_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m20_bicgstab40` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m20_gmres40.json` | `syscpr_dilu_hypre_loopilu0m20_gmres40` | identical |
| `pr-validation/syscpr_hypre_wellilu0m20_stage0_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m20_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m20_stage0_gmres40.json` | `syscpr_dilu_hypre_loopilu0m20_gmres40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m3_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m3_bicgstab40` | identical |
| `pr-validation/syscpr_hypre_wellilu0m3_gmres40.json` | `syscpr_dilu_hypre_loopilu0m3_gmres40` | identical |
| `pr-validation/syscpr_hypre_wellilu0m3_stage0_bicgstab40.json` | `syscpr_dilu_hypre_loopilu0m3_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_hypre_wellilu0m3_stage0_gmres40.json` | `syscpr_dilu_hypre_loopilu0m3_gmres40_stage0` | identical |
| `pr-validation/syscpr_nohypre.json` | `syscpr_dilu_ilu0_umfpack_bicgstab20` | equivalent |
| `pr-validation/syscpr_nohypre_bicgstab40.json` | `syscpr_dilu_ilu0_umfpack_bicgstab40` | equivalent |
| `pr-validation/syscpr_nohypre_gmres.json` | `syscpr_dilu_ilu0_umfpack_gmres20` | nearest; old differs in restart: None→20 |
| `pr-validation/syscpr_nohypre_gmres40.json` | `syscpr_dilu_ilu0_umfpack_gmres40` | identical |
| `pr-validation/syscpr_nohypre_perwell.json` | `syscpr_dilu_ilu0_umfpack_bicgstab20_perwell` | equivalent |
| `pr-validation/syscpr_nohypre_stage0.json` | `syscpr_dilu_ilu0_umfpack_bicgstab20_stage0` | equivalent |
| `pr-validation/syscpr_nohypre_stage0_bicgstab40.json` | `syscpr_dilu_ilu0_umfpack_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_nohypre_stage0_gmres.json` | `syscpr_dilu_ilu0_umfpack_gmres20_stage0` | nearest; old differs in restart: None→20 |
| `pr-validation/syscpr_nohypre_stage0_gmres40.json` | `syscpr_dilu_ilu0_umfpack_gmres40_stage0` | identical |
| `pr-validation/syscpr_nohypre_wellilu0.json` | `syscpr_dilu_ilu0_loopilu0m10_bicgstab20` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_bicgstab40.json` | `syscpr_dilu_ilu0_loopilu0m10_bicgstab40` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_gmres.json` | `syscpr_dilu_ilu0_loopilu0m10_gmres20` | nearest; old differs in restart: None→20 |
| `pr-validation/syscpr_nohypre_wellilu0_gmres40.json` | `syscpr_dilu_ilu0_loopilu0m10_gmres40` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_perwell.json` | `syscpr_dilu_ilu0_loopilu0m10_bicgstab20_perwell` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_stage0.json` | `syscpr_dilu_ilu0_loopilu0m10_bicgstab20_stage0` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_stage0_bicgstab40.json` | `syscpr_dilu_ilu0_loopilu0m10_bicgstab40_stage0` | equivalent |
| `pr-validation/syscpr_nohypre_wellilu0_stage0_gmres.json` | `syscpr_dilu_ilu0_loopilu0m10_gmres20_stage0` | nearest; old differs in restart: None→20 |
| `pr-validation/syscpr_nohypre_wellilu0_stage0_gmres40.json` | `syscpr_dilu_ilu0_loopilu0m10_gmres40_stage0` | equivalent |
| `pr-validation/syscpr_nohypre_wellp2ilu0.json` | `syscpr_dilu_ilu0_p2ioilu0_bicgstab20` | nearest; old differs in p.well_solver.tol: 0.005→1e-3 |
| `pr-validation/syscpr_nohypre_wellp2ilu0_perwell.json` | `syscpr_dilu_ilu0_p2ioilu0_bicgstab20_perwell` | nearest; old differs in p.well_solver.tol: 0.005→1e-3 |
| `root/gpu_systemsolver.json` | `syscpr_ilu0_ilu0_umfpack_gmres100_ps0_tol0.001` | nearest; old differs in p.reservoir_smoother.p.relaxation: None→1; p.rs.p.cs.p.relaxation: None→1; p.rs.p.finesmoother.relaxation: None→1; p.rs.p.finesmoother.type: jac→ilu0; restart: None→100 |
| `root/systemsolve_system_default.json` | `cprw_paroverilu0_amg_bicgstab20` | nearest; old differs in p.add_wells: false→true; p.well_coarse_diagonal: None→row_sum |
| `root/systemsolve_system_standard.json` | `syscpr_paroverilu0_amg_umfpack_bicgstab20_ps0` | nearest; old differs in p.well_solver.maxiter: 1→20; p.well_solver.p.type: paroverilu0→ilu0; p.well_solver.tol: 0.0050000000000000001→1e-3 |
| `root/systemsolve_system_strict.json` | `syscpr_paroverilu0_amg_umfpack_bicgstab100_ps0_tol0.001` | nearest; old differs in p.well_solver.maxiter: 1→20; p.well_solver.p.type: paroverilu0→ilu0; p.well_solver.tol: 0.0050000000000000001→1e-3 |
| `root/systemsolve_system_strict_tol.json` | `cprw_paroverilu0_amg_bicgstab100_tol0.001` | was plain cpr (no wells); nearest is OPM default cprw; nearest; old differs in p.type: cpr→cprw; p.verbosity: 3→0; p.well_coarse_diagonal: None→row_sum; system_solver.maxiter: 100→None; system_solver.p.reservoir_smoother.maxiter: 1→None (+50 more) |
| `root/systemsolve_system_systemsolve.json` | — | dropped: not expressible (unknown well solver 'fgmresparoverilu0') |
