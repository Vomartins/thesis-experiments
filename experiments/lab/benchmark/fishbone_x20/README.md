# benchmark/fishbone_x20

**Question.** How does System CPR on the GPU do on the x20 fishbone decks,
the stress case of the System-CPRW paper (../../stress_case), against CPRW
and the best System CPR on the CPU?

**Background.**
- On SECTOR01X20_MSW2 (two single-branch MSWs) System CPR with Hypre ps0 on
  the GPU was 18% faster than CPRW on the CPU (coarse_solver).
- The fishbone decks have 8 multilateral producers (32 branches, 2964
  connections on 281k cells). They switch from rate to BHP control and cut
  time steps, so they are much harder (see decks/multilateral/README.md).
- In the paper runs (Ryzen 9 9950X3D, BiCGStab with maxiter 20), CPRW took
  1240 s with 62 time-step cuts on `x20ml8s2`. The System-CPRW runs there
  predate the AMG reuse fix.
- The well blocks are branched, so ILU0 is not exact and cyclic reduction
  falls back to host UMFPACK. The well solve is UMFPACK everywhere.

**Fixed.** Smoother dilu, well solve umfpack, tol 0.005, maxiter 40.
**Varied.**
- GPU: System CPR with Hypre, with and without `ps0`.
- CPU: System CPR with Dune AMG, ps0 and the CPRW pressure stage
  (`addwells`, `rowsum`; identity row off, close to the paper's
  `system_cprw_noid`); CPRW with GMRES(40), and with BiCGStab(40) as in
  OPM's default.

**Decks.** `x20ml8bhp_1m` (all producers on BHP from the start, 1 month),
`x20ml8s2` and `x20ml8s1` (rate to BHP, 24 months).
**Scope.** 1 repeat for time (about 5 h). CPU runs are deterministic; GPU
Hypre is not, so a single GPU timing carries a few per cent of noise.
**Reported.** As in outer_solver: time steps, Newton and linear iterations
(wasted), linear solve and simulation time, ms per linear iteration. Also
the time-step cuts, which drive the cost on these decks.

**Results (run 20261212_014030, 12 Dec 2026, `dev/system-cpr@8284929e6`,
with the AMG reuse fix).** Wall time in s; cuts = time-step chops.

| Deck | Config | Acc | Steps | Cuts | Newton | Linear (wasted) | Lin. setup s | Lin. solve s | Wall s |
|---|---|---|---|---|---|---|---|---|---|
| bhp_1m | CPRW BiCGStab(40) | cpu | 64 | 3 | 596 | 1703 (10.9%) | 66.5 | 217.7 | **423.6** |
| bhp_1m | CPRW GMRES(40) | cpu | 63 | 2 | 586 | 4890 (7.3%) | 66.6 | 301.2 | 506.7 |
| bhp_1m | System CPR, Dune AMG, ps0 addwells rowsum | cpu | 70 | 7 | 668 | 4892 (20.9%) | 61.9 | 472.7 | 705.0 |
| bhp_1m | System CPR, Hypre | gpu | 63 | 5 | 591 | 3541 (17.5%) | 113.0 | 243.9 | 450.2 |
| bhp_1m | System CPR, Hypre ps0 | gpu | 68 | 4 | 620 | 3949 (14.8%) | 119.7 | 228.7 | 444.8 |
| s2 | CPRW BiCGStab(40) | cpu | 219 | 11 | 1833 | 6640 (6.4%) | 209.2 | 796.9 | **1430.3** |
| s2 | CPRW GMRES(40) | cpu | 204 | 9 | 1732 | 17505 (8.1%) | 194.4 | 1037.5 | 1641.1 |
| s2 | System CPR, Dune AMG, ps0 addwells rowsum | cpu | 202 | 10 | 1708 | 15087 (9.9%) | 160.0 | 1373.7 | 1968.7 |
| s2 | System CPR, Hypre | gpu | 216 | 10 | 1853 | 14402 (8.4%) | 346.7 | 858.7 | 1499.3 |
| s2 | System CPR, Hypre ps0 | gpu | 237 | 19 | 2063 | 17340 (18.5%) | 387.8 | 842.3 | 1561.3 |
| s1 | CPRW BiCGStab(40) | cpu | 246 | 17 | 2124 | 6960 (12.5%) | 245.0 | 868.2 | 1608.8 |
| s1 | CPRW GMRES(40) | cpu | 215 | 10 | 1843 | 18400 (12.8%) | 209.4 | 1107.1 | 1755.3 |
| s1 | System CPR, Dune AMG, ps0 addwells rowsum | cpu | 213 | 13 | 1842 | 16313 (14.4%) | 171.9 | 1495.6 | 2143.2 |
| s1 | System CPR, Hypre | gpu | 234 | 15 | 2067 | 16312 (14.8%) | 385.1 | 967.0 | 1678.1 |
| s1 | System CPR, Hypre ps0 | gpu | 215 | 12 | 1828 | 15259 (11.6%) | 341.7 | 743.7 | **1383.1** |

- GPU System CPR against CPRW BiCGStab(40), the fastest CPU method: -14%
  (s1, ps0) to +5-9% (s2, bhp_1m). There is no consistent win, and the best
  GPU variant depends on the deck: ps0 is best on s1 and bhp_1m but cuts 19
  steps on s2. That is a smaller gain than on SECTOR01X20_MSW2 (-18%).
- The GPU linear setup is 1.4-1.9x CPRW's (Hypre redoes its full setup on
  every solve; CPRW reuses its AMG for 30). The GPU solve time is close to
  CPRW's. Reusing the Hypre setup is the obvious next step.
- CPRW BiCGStab(40) beats CPRW GMRES(40) by 9-20% here, the opposite of
  SECTOR01X20_MSW2 (227 s vs 211 s).
- CPU System CPR (addwells rowsum) needs fewer linear iterations than CPRW
  GMRES on s2 and s1 (15087 vs 17505, 16313 vs 18400) with similar cuts, but
  costs 91-97 ms per iteration against 59-62 ms, so it is 20-39% slower than
  CPRW GMRES and 33-66% slower than CPRW BiCGStab.
- Paper comparison: same decks (only the include paths differ), and the
  paper's `cprw.json` differs from `cprw_paroverilu0_amg_bicgstab40` only in
  maxiter (20 vs 40). On s2, maxiter 40 reduces the cuts from 62 to 11 and
  the steps from 332 to 219 (Newton 1988 -> 1833, linear 7806 -> 6640).
  On bhp_1m it reduces the cuts from 7 to 3 (steps 68 -> 64). Times are not
  comparable across the two machines.
