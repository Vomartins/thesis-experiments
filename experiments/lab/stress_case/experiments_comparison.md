# stress_case vs experiments/: comparison

Written 11 Dec 2026 from `HANDOFF_tests.md`, `results/MANIFEST.md`, the campaign scripts, the configs and
`results/tables/` (stress_case), and our `experiments/` runs. Their experiments are by Elyes, whose
scripts are in this folder.

## 1. What their experiments are

They are for the **System-CPRW journal paper** (Computational Geosciences, ECMOR 2026 collection, due 31 Dec).
The paper rests on two claims:
- **Theorem 2:** CPRW and System-CPRW give the same iterates when the well solve is exact.
- **Proposition 3:** inexact well solves can be used inside the system preconditioner.

**Setup**
- CPU only, 1 MPI process, 1 thread, Ryzen 9 9950X3D.
- Upstream master `04f48b499` plus an uncommitted fix patch.
- Pressure (coarse) solve: Dune AMG only.
- Outer solver: BiCGStab with maxiter 20 (OPM's CPR preset), or FGMRES(20).

**What they vary**
- Method: `cpr`, `cprw`, `system_cpr`, `system_cprw`, plus matched variants of each.
- Identity coarse row for pressure-controlled wells: on or off (`noid`).
- Coarse diagonal of the well rows: `row_sum` or `contract_d`.
- `well_transfer`: classic, no_prolongation or full.
- Inexact well solves: inner FGMRES with DILU, capped at 1, 2, 3, 5 or 10 iterations, or run to tolerances
  from 1e-1 to 1e-6.

**Decks:** SPE9, Norne, Sector-MSW (`SECTOR01X20_MSW2`), the fishbone ML8 S1/S2 decks (sector01), the x20
fishbone decks (24 months, 6 months, and all-BHP for 1 month), model3, and a screen of Drogon and model2.

**Main findings**
1. **Stale AMG bug (13 Nov).** System-CPRW ignored `--cpr-reuse-setup`. Classic CPRW rebuilds the AMG every
   30 linear solves; the system solver only updated the values in place, so it kept the aggregation from the
   first linear system for the whole run. After their fix, the equivalence holds exactly:
   - Sector-MSW: 783 vs 782 linear iterations.
   - SPE9: 392 vs 392.
   - Norne, System-CPR vs CPR: 4191 vs 4191.
2. **Identity row off** (`noid`) is a real improvement on the fishbone decks. On ML8_S2, `system_cprw_noid`
   needs 911 linear iterations against 1682 for CPRW, and runs about 14% faster (16.9 s vs 19.8 s). On SPE9 it
   is slightly worse (427 vs 392).
3. **Inexact well solves:**
   - Capped at 5 iterations (`it5`): identical to the exact solve.
   - Capped at 1 iteration (`it1`): breaks down on Sector-MSW (4759 vs 1504 linear iterations, 2.3x the time).
   - On the all-BHP x20 deck: caps of 1 and 2 iterations fail and a cap of 3 times out; the tolerance sweep
     makes almost no difference.
4. Default CPRW (BiCGStab) is the baseline to beat.

**Caveat on their tables:** the `A_*` tables and the System rows of the `B_*` tables predate the fix, so they
are invalid by their own rule. The valid ones are `C_*` and `D_*`. The large-grid (x20) fishbone results for
System-CPRW (`B_X20_ML8_S2_24M`, `B_ML8_BHP_1M`, `A_INEXACT_*`) exist **only from before the fix**. The
campaign3 blocks that would redo them have no tables here.

## 2. How the two studies line up

| | Theirs | Ours |
|---|---|---|
| Code | master + reuse patch | `dev/system-cpr` |
| Hardware | CPU | CPU and GPU (W7900, HIP) |
| Pressure solve | Dune AMG | Dune AMG and Hypre BoomerAMG |
| Pressure stage | CPRW stage (reservoir + wells) | reservoir only; CPRW stage only in `addwells_rowsum` |
| Outer solver | BiCGStab(maxit 20), FGMRES(20) | GMRES(40), BiCGStab(40), FGMRES(40) |
| Inexact well solve | inner Krylov (FGMRES + DILU) | stationary ILU0 (once, or 3/10/20 sweeps); also BiCGStab + ILU0 inside FGMRES |
| Shared decks | Norne, Sector-MSW (our `x20`), ML8_S2 (only the include paths differ from ours) | same |

The two deck lists overlap only in part, so comparisons are limited to those three decks. Timings also come
from different machines (theirs Ryzen 9 9950X3D, ours Ryzen 9 7900), so only the trends compare, not the
absolute seconds.

## 3. What our experiments add to theirs

**a) Their bug is in our code too, and it confounds some of our results.**
- `ISTLSolverSystem::prepareSystemSolver` on `dev/system-cpr` still calls only `sysPrecond_->update()`
  (`opm/simulators/linalg/system/ISTLSolverSystem.hpp`).
- Dune AMG's `update()` calls `recalculateHierarchy()`, which keeps the old aggregation.
- So all our `syscpr_*_amg_*` rows are suspect. That includes the x20 coarse_solver numbers (2952 linear
  iterations vs 2044 for CPRW) and the November conclusion that CPRW beats system_cpr on x20 on the CPU.
- Their `system_cprw_equiv` went from 1342 to 783 linear iterations with the fix, and our gap has the same shape.
- Our **Hypre** rows are not affected: `HyprePreconditioner::update()` reruns `HYPRE_BoomerAMGSetup` on every
  linear solve. The flip side is that we pay a full AMG setup on every solve, where CPRW reuses its AMG for 30.
  Reusing the Hypre setup is a possible speed-up for us.

**b) A GPU result.** Their study is CPU only. Ours shows:
- The GPU backend matches the CPU (validation `cpu_gpu`).
- A device well solve (cyclic reduction).
- On x20, system_cpr with Hypre on the GPU takes **188 s**, against 215 s for CPRW on our CPU. This is the
  strongest practical argument for the system formulation, and their paper has no data on it.

**c) Hypre as the pressure solve.** On x20 it needs 1299 linear iterations, against 2044 for CPRW (GMRES).

**d) Fixed versus variable inexact well solves.** Their handoff lists this comparison as still to do ("Fixed
versus variable inner operator"), and our `well_solver` benchmark already has it:
- On single-branch MSWs (msw1, x20) and on Norne, one ILU0 application gives **identical** iteration counts to
  UMFPACK. ILU0 is exact on a well with no branches.
- On the branched fishbone ml8s2, one ILU0 costs +30% linear iterations (5380 vs 4123), 3 sweeps nearly
  recover the exact count, and 20 sweeps match it.
- These stationary solves are fixed operators, so they work under GMRES and BiCGStab, while inner Krylov solves
  need FGMRES. Our BiCGStab/GMRES runs with a Krylov inner solve exit with an error, which matches their note
  that the code rejects that combination.
- This suggests their `it1` breakdown on Sector-MSW comes from choosing **DILU**, which is not exact on a well
  with no branches, more than from inexactness as such. That is a hypothesis worth one check, not something we
  have shown.
- **Corrected 17 Dec 2026.** Both claims above are wrong in general. (1) ILU0 has no fill on wells without
  branches, so it is exact only in exact arithmetic: under the paper's BiCGStab(20) one ILU0 application costs
  +31 to +34% linear iterations on msw1 and x20, and two sweeps match UMFPACK. (2) The `it1` breakdown is not
  caused by DILU: one inner FGMRES iteration with ILU0 breaks down the same way, and one fixed DILU application
  under the same FGMRES(20) costs only +2 to +11%. See `claude-docs/benchmarks-december-26.tex`, section "Elyes's Krylov well solves".

**e) How much the well solve costs.** On x20 CPU, replacing UMFPACK with 3 ILU0 sweeps changes linear-solve
time by about 3% (266 s -> 257 s). Merged vs per-well solves and stage-0 make no difference either. On these
decks the well solve is not the CPU bottleneck, which limits the payoff Proposition 3 can claim. This answers
part of their open item B4 (well-solve timers).

**f) A third outer solver.** We ran GMRES(40) as well, with 3 repeats on all four decks. On ml8s2, GMRES gives
fewer time steps than BiCGStab for both CPRW and system_cpr (82-84 vs 100-103). We use maxiter 40; they use 20,
and many of their step cuts are linear failures (for example 39 of 41 for `cprw_fgmres` on the 6-month x20
fishbone deck). Some of their "robustness" differences may therefore come from the iteration limit.

**g) Physics check.** Validation `solution` shows system_cpr's cumulative production within 0.1% of CPRW's
(Norne 2B, msw1). This supports their argument that different nonlinear paths do not change the results.

**h) Partial agreement on the CPRW-stage variant.** Our `addwells_rowsum` config is close to their
`system_cprw_equiv_noid` (row_sum, identity row off by JSON default). On ml8s2 it is our best system_cpr and
beats CPRW (34.3 s vs 36.7 s; 3396 vs 4540 linear iterations), which agrees with their `noid` result. Our x20
number for it is confounded by the stale AMG.

## 4. What only they have

- System-CPRW variants: identity row, coarse diagonal, `well_transfer`.
- The equivalence check, and SPE9.
- The large-grid x20 fishbone stress decks, the 24-month runs and the all-BHP deck.
- The inner-Krylov accuracy sweeps.

Neither study has runs on the x20 fishbone decks with the fix applied. We have the decks in `decks.conf`
(`x20ml8s2`, `x20ml8bhp_1m`) but never ran them, so GPU runs there would be a new data point for the paper.

## Suggested next steps
1. Port their `system_reuse_fix.patch` to `pr/gpu-system-solver` and `dev/system-cpr`.
2. Rerun the Dune-AMG rows of `benchmark/coarse_solver`.
3. Send them our ILU0-vs-UMFPACK and GPU x20 results.

## Update 12 Dec 2026

**Step 1.** The fix only touches `ISTLSolverSystem.hpp` (CPU system solver), which comes unchanged from upstream
master, so it went on its own branch `pr/system-cpr-reuse-setup` (off `upstream/master`, worktree
`pr/opm-simulators-reuse`), merged into `dev/system-cpr`, instead of `pr/gpu-system-solver`. The GPU solver needs
no change: its backend reports `hasPerfectUpdate = false`, and its coarse solve is Hypre, which redoes its setup on
every update.

Check with their `cprw.json` / `system_cprw_equiv.json`, single runs:

| Deck | CPRW | System-CPRW equiv, Dec 6 binary | System-CPRW equiv, fixed |
|---|---|---|---|
| SPE9 (Newton / linear) | 237 / 392 | 238 / 390 | 237 / 392 |
| SECTOR01X20_MSW2 (steps / Newton / linear) | 40 / 305 / 820 | 49 / 337 / 1433 | 40 / 304 / 833 |

SPE9 matches exactly, as in their runs. On Sector-MSW the gap closes to 1.6%, not to the exact match their
MANIFEST reports (their own `D_B_SECTOR_MSW` also differs by one iteration, 783 vs 782).

Side finding: `build.sh` passed `-DCMAKE_CXX_COMPILER=hipcc`, which on a configured build directory wiped the
CMake cache and dropped `CONVERT_CUDA_TO_HIP`; only clean builds worked. Fixed in `340a2da`.

**Step 2.** `benchmark/coarse_solver` Dune-AMG rows rerun on the fixed build (run `20261211_234244`, CPU, 1 repeat),
against the stale runs `20261208_022506` / `20261208_211006`:

| x20 | Linear, stale | Linear, fixed | Wall s, stale | Wall s, fixed |
|---|---|---|---|---|
| `cprw_paroverilu0_amg_gmres40` | 2044 | 2044 | 215.3 | 211.4 |
| `syscpr_dilu_amg_umfpack_gmres40` | 2952 | 2120 | 483.5 | 359.4 |
| `..._ps0` | 3473 | 2657 | 456.1 | 374.4 |
| `..._ps0_addwells_rowsum` | 2855 | 1946 | 342.2 | 267.9 |

- The fix matters most on x20: 24-32% fewer linear iterations, 18-26% less wall time.
- On msw1, ml8s2 and Norne the changes are smaller and go both ways: -14% to +4% in linear iterations,
  -10% to +7% in time.
- With the CPRW-type pressure stage, system_cpr now needs fewer linear iterations than CPRW on x20 (1946 vs 2044),
  but is still 27% slower in wall time. The gap is now per-iteration cost (93 vs 60 ms per linear iteration),
  not iteration count. The November statement that CPRW beats system_cpr on x20 CPU still holds, by a smaller
  margin (211 s vs 268 s, was 215 s vs 342 s).

**x20 fishbone decks** (`benchmark/fishbone_x20`, run `20261212_014030`, fixed build, 1 repeat). Full table in
`experiments/benchmark/fishbone_x20/README.md`. The decks are the paper's (only the include paths differ). Wall s
(cuts):

| Config | bhp_1m | s2 (24 months) | s1 (24 months) |
|---|---|---|---|
| CPRW BiCGStab(40), CPU | **424** (3) | **1430** (11) | 1609 (17) |
| CPRW GMRES(40), CPU | 507 (2) | 1641 (9) | 1755 (10) |
| System CPR, Dune AMG, ps0 addwells rowsum, CPU | 705 (7) | 1969 (10) | 2143 (13) |
| System CPR, Hypre, GPU | 450 (5) | 1499 (10) | 1678 (15) |
| System CPR, Hypre ps0, GPU | 445 (4) | 1561 (19) | **1383** (12) |

- **maxiter.** The paper's `cprw.json` differs from our `cprw_paroverilu0_amg_bicgstab40` only in maxiter (20 vs 40).
  On s2, maxiter 40 cuts the chops from 62 to 11 and the steps from 332 to 219. On bhp_1m it cuts the chops from 7
  to 3. This confirms point (f) above: many of the paper's cuts are linear failures that maxiter 40 avoids.
- **GPU.** Against CPRW BiCGStab(40), GPU System CPR ranges from -14% (s1, ps0) to +5-9% (s2, bhp_1m): no clear win,
  unlike on Sector-MSW (-18%). Its linear setup is 1.4-1.9x CPRW's, because Hypre redoes its setup on every solve.
- **CPU System CPR** (≈ `system_cprw_noid` with GMRES) needs 11-14% fewer linear iterations than CPRW GMRES on s2 and s1, with similar
  cuts. It is still 20-39% slower, at 91-97 ms per iteration against 59-62 ms. With maxiter 40, CPRW no longer
  suffers the many cuts that made `system_cprw_noid_fgmres` beat `cprw_fgmres` in the paper's (pre-fix) 24-month run.
