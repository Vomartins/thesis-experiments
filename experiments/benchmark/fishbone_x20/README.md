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
