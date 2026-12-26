# Results from the opm-syssolver experiments for the System-CPRW paper

12 Dec 2026. Four things that may help the CG paper: a check of your AMG reuse fix on our code, our stationary
(fixed-operator) inexact well solves, GPU timings on Sector-MSW, and runs on your x20 fishbone decks with the fix.

## Setup

- Code: our `dev/system-cpr` stack (upstream master of 24 Oct 2026 plus our GPU backend, per-well solve and
  stage-0 branches), now with your reuse fix merged.
- CPU runs: AMD Ryzen 9 7900, 1 process, 1 thread. GPU runs: AMD Radeon PRO W7900 (HIP), Hypre BoomerAMG on the
  device. Timings are not comparable to your machine in absolute terms, only in trends.
- Our system_cpr configs, unless the name says otherwise: reservoir-only pressure stage (`add_wells=false`),
  DILU reservoir smoother, Hypre BoomerAMG pressure solve, UMFPACK well solve, GMRES(40), tol 0.005.
  `_addwells_rowsum` uses the CPRW pressure stage with `well_coarse_diagonal=row_sum` and the identity row off,
  close to your `system_cprw_equiv_noid`.
- Decks: `msw1` = `SECTOR01_MSW1`, `x20` = `SECTOR01X20_MSW2` (your Sector-MSW), `ml8s2` = your `SECTOR01_ML8_S2`
  (only the include paths differ), `norne` = `NORNE_ATW2013`.
- Benchmarks ran 1 repeat; CPU iteration counts are deterministic, and the CPU timing spread over 3 repeats was
  0.75% median (2.5% 90th percentile). GPU Hypre setup is not deterministic, so single GPU timings carry some noise.

## 1. Your reuse fix on our code

Our CPU system solver had the same bug. We applied your patch as is (branch `pr/system-cpr-reuse-setup`). With your
`configs/paper/cprw.json` and `system_cprw_equiv.json`:

| Deck | CPRW | System-CPRW equiv, before fix | System-CPRW equiv, after fix |
|---|---|---|---|
| SPE9 (Newton / linear) | 237 / 392 | 238 / 390 | 237 / 392 |
| Sector-MSW (steps / Newton / linear) | 40 / 305 / 820 | 49 / 337 / 1433 | 40 / 304 / 833 |

SPE9 reproduces your result exactly. On Sector-MSW the gap closes to 1.6% but is not exactly zero on our code base
(your `D_B_SECTOR_MSW` also shows 783 vs 782). Worth keeping in mind if the paper states exact equality for MSWs.

Our Dune-AMG system_cpr benchmarks on Sector-MSW improved by 24-32% in linear iterations after the fix; on the
small decks (msw1, ml8s2, Norne) the changes were smaller and went both ways (-14% to +4%).

## 2. Fixed versus variable inexact well solves

Your handoff lists "fixed versus variable inner operator" as an open control. Our `well_solver` benchmark has the
fixed side: stationary well solves that are a fixed linear operator, so they run under GMRES or BiCGStab without a
flexible outer method. Preconditioner: our System CPR (`system_cpr`, reservoir-only pressure stage, not
System-CPRW), DILU reservoir smoother, Hypre BoomerAMG pressure solve, GMRES(40), tol 0.005; only the well solve
varies (configs `syscpr_dilu_hypre_<well>_gmres40`, runs of 8-9 Dec, before the reuse fix, which does not affect
Hypre). Linear iterations (wall time in s), CPU:

| Well solve | msw1 | ml8s2 | norne | x20 |
|---|---|---|---|---|
| UMFPACK (exact) | 2106 (22.5) | 4123 (38.3) | 6920 (330.2) | 1299 (353.9) |
| one ILU0 application | 2106 (22.2) | 5380 (44.9) | 6916 (328.2) | 1299 (353.1) |
| 3 ILU0 sweeps | 2106 (22.2) | 4267 (38.8) | 6916 (330.8) | 1299 (344.0) |
| 10 ILU0 sweeps | 2106 (22.2) | 4343 (39.8) | 6916 (331.3) | 1299 (349.9) |
| 20 ILU0 sweeps | 2106 (22.2) | 4124 (38.4) | 6916 (331.1) | 1299 (352.6) |

- On single-branch MSWs (msw1, Sector-MSW) and standard wells (Norne), a single ILU0 application already gives the
  same iterations as UMFPACK: ILU0 on a well without branches is an exact factorization (no fill).
  **Corrected 17 Dec 2026:** this holds with GMRES(40) and Hypre as above, not in general. Under your
  BiCGStab(20) configurations (`system_cpr`, `system_cprw`), one ILU0 application costs +31 to +34% linear
  iterations on msw1 and Sector-MSW, and two ILU0 sweeps give UMFPACK's counts exactly. ILU0 has no fill on these
  wells, so it is exact only in exact arithmetic; we have not checked where the floating-point difference comes
  from.
- On the branched fishbone wells (ml8s2) ILU0 is no longer exact: one application costs 30% more linear iterations,
  3 sweeps nearly recover the exact count, 20 sweeps match it.
- Possible explanation for your `it1` breakdown on Sector-MSW (1504 -> 4759 linear iterations): DILU only modifies
  the diagonal, so it is not exact on a single-branch MSW, while ILU0 is. The breakdown may come from the choice of
  DILU more than from the inexactness itself. We have not tested this; one run of `system_cprw_inexact_it1` with
  ILU0 instead of DILU would decide it.
  **Corrected 17 Dec 2026: this explanation is wrong.** On a single-branch MSW numbered along the branch the well
  matrix is block tridiagonal, and there OPM's serial DILU equals ILU0 and the exact LU (in exact arithmetic). We ran
  the check on our binary with your files (msw1 and Sector-MSW, counts only). One inner FGMRES iteration breaks
  down with ILU0 as well (Sector-MSW: 5427 linear iterations with ILU0, 5573 with DILU, 1503 exact), and also with
  System-CPR. One fixed DILU or ILU0 application under the same FGMRES(20) costs only +2 to +12%. So the cause is
  the single inner Krylov iteration, not DILU; five inner iterations reproduce the exact counts. We have not found
  the mechanism; your `well_solve_stats` counters (inner residual after the iteration) would show it. Details:
  `claude-docs/benchmarks-december-26.tex`, section "Elyes's Krylov well solves".
- Cost of the well solve: on Sector-MSW (CPU) replacing UMFPACK by 3 ILU0 sweeps changes the run time by about 3%,
  close to the noise. Merged versus per-well solves and a leading well solve (stage 0) made no difference either.
  On these decks the well solve is not the CPU bottleneck, which limits what inexact well solves can gain here
  (relevant to Proposition 3 and your open item B4).

## 3. GPU on Sector-MSW

System-CPR runs fully on the GPU (reservoir smoother, Hypre pressure solve, and the well solve by block cyclic
reduction on the device). The GPU backend matches the CPU up to rounding (our `cpu_gpu` validation, within 5%);
with Hypre the GPU and CPU AMG setups differ, so counts differ more (within 10%; 1350 vs 1299 here). Sector-MSW:

| Configuration | Hardware | Linear | Wall (s) |
|---|---|---|---|
| CPRW (`paroverilu0`, Dune AMG, GMRES(40)) | CPU | 2044 | 211 |
| CPRW, BiCGStab | CPU | 840 | 227 |
| System-CPR, Hypre, UMFPACK well solve | CPU | 1299 | 354 |
| System-CPR, Hypre, UMFPACK well solve | GPU | 1350 | 188 |
| System-CPR, Hypre, cyclic-reduction well solve on the device | GPU | 1350 | 188 |
| System-CPR, Hypre with post_smooth 0, UMFPACK well solve | GPU | 1456 | 174 |

The system formulation is what makes the GPU path possible: the classic CPRW operator needs per-well solves inside
every operator application, while System-CPR only needs the well solve inside the preconditioner. On this deck the
GPU run beats CPU CPRW by 11-18%. Your paper has no GPU data; this could be a short remark or a future-work pointer.

## 4. Your x20 fishbone decks, with the fix

Same decks as yours (only the include paths differ), our fixed build, 1 repeat. Our CPRW BiCGStab config is your
`cprw.json` with maxiter 40 instead of 20, nothing else. Steps / cuts / Newton / linear, wall time in s:

| Configuration | Hardware | BHP_1M | X20_ML8_S2 (24 months) | X20_ML8_S1 (24 months) |
|---|---|---|---|---|
| CPRW, BiCGStab maxiter 20 (your `B2_*` tables) | your CPU | 68 / 7 / 608 / 1654, 333 s | 332 / 62 / 1988 / 7806, 1240 s | - |
| CPRW, BiCGStab maxiter 40 | CPU | 64 / 3 / 596 / 1703, 424 s | 219 / 11 / 1833 / 6640, 1430 s | 246 / 17 / 2124 / 6960, 1609 s |
| CPRW, GMRES(40) | CPU | 63 / 2 / 586 / 4890, 507 s | 204 / 9 / 1732 / 17505, 1641 s | 215 / 10 / 1843 / 18400, 1755 s |
| System-CPRW-like (Dune AMG, CPRW pressure stage, row_sum, no identity row, GMRES(40)) | CPU | 70 / 7 / 668 / 4892, 705 s | 202 / 10 / 1708 / 15087, 1969 s | 213 / 13 / 1842 / 16313, 2143 s |
| System-CPR, Hypre, GMRES(40) | GPU | 63 / 5 / 591 / 3541, 450 s | 216 / 10 / 1853 / 14402, 1499 s | 234 / 15 / 2067 / 16312, 1678 s |
| System-CPR, Hypre post_smooth 0, GMRES(40) | GPU | 68 / 4 / 620 / 3949, 445 s | 237 / 19 / 2063 / 17340, 1561 s | 215 / 12 / 1828 / 15259, 1383 s |

- The iteration limit matters a lot: with maxiter 40 instead of 20, CPRW on X20_ML8_S2 cuts 11 time steps instead of
  62 and needs 219 steps instead of 332. On BHP_1M the cuts drop from 7 to 3. The robustness differences in the
  paper's x20 tables are partly an effect of maxiter 20.
- With the fix and maxiter 40, the System-CPRW-like variant needs 11-14% fewer linear iterations than CPRW with the
  same outer solver (GMRES) on the 24-month decks (the same on BHP_1M), with similar cuts. On the CPU it is still 20-39% slower in wall time, because each
  iteration costs more (91-97 ms vs 59-62 ms).
- On the GPU, System-CPR is within -14% to +9% of the fastest CPU CPRW (BiCGStab). That is break-even, not the 18%
  gain we saw on Sector-MSW. The GPU's linear setup is 1.4-1.9x CPRW's, because Hypre redoes its full setup on every
  linear solve while CPRW reuses its AMG for 30. Reusing that setup is our next step.

## Other observations

- Outer solver: with maxiter 20, many of your step cuts are linear failures (for example 39 of 41 for `cprw_fgmres`
  on the 6-month x20 fishbone deck). We use GMRES with maxiter 40. On ml8s2, GMRES(40) gives fewer time steps than
  BiCGStab(40) for both CPRW and System-CPR (82-84 vs 100-103). Some robustness differences in the paper may come
  from the iteration limit.
- Physics: System-CPR changes cumulative production by less than 0.1% compared with CPRW (Norne 2B, msw1).
