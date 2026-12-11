# Run manifest (CG paper campaign)

Created 2026-11-11T14:29:12+01:00. All repos tagged `cg-paper-runs` locally (not pushed).

## Code
- opm-common: 7d592ae23c78f965d27399fa4111c6e3666b5cc1
- opm-grid: 3a6406b343698ba4499dce9e5b8064bbff719d39
- opm-simulators: 04f48b4995601c86c4e9f2ebf2ffdb1e00e2c3f8
- opm-tests: 7e5761126e7ea66c69831092d00dc53a388cd7dd
- msw-models (git@github.com:Vomartins/msw-models.git): c0994572d178a961e71bc2d216042e11d71b36ba
- Build: /home/ahmed/Documents/Projects/opm/build-mpi, Release, -O3 -DNDEBUG, c++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0; flow binary 2026-11-10 14:26:15, sha256 4717783a7b57b2a8
- MPI: libopenmpi40 5.0.10-1

## Hardware and settings
- Model name: AMD Ryzen 9 9950X3D 16-Core Processor, 32 threads, 59 GB RAM, Linux 7.0.0-38-generic
- `mpirun -np 1 flow DECK --output-dir=... --linear-solver=CONFIG.json --threads-per-process=1`, OMP_NUM_THREADS=1 (see run_matrix.py)
- Timing runs one at a time; count-only runs in parallel are marked as such.

## Inputs (sha256, first 16 hex)
- SECTOR01_ML6_S2.DATA 49f20c8fbe6a5835
- SECTOR01_ML8_S1.DATA 30137656db8f7f64
- SECTOR01_ML8_S2.DATA 8365d2e890b6bbbf
- SECTOR01_MULTILAT.DATA 0e8edc55c7c65f17
- SECTOR01X20_ML8_BHP_1M.DATA 86da36368d82d885
- SECTOR01X20_ML8_S1.DATA 3e16e79a67ab16a6
- SECTOR01X20_ML8_S2_6M.DATA 6478fedd5bb6c549
- SECTOR01X20_ML8_S2.DATA 652542746cf23b67
- configs/paper/cpr_fgmres.json 5996c89ee1ae127c
- configs/paper/cpr.json 4d28c499c647c538
- configs/paper/cprw_fgmres.json c3fe1173f83d35ee
- configs/paper/cprw.json 37198a656d1bf855
- configs/paper/system_cpr_fgmres.json 6f0349cd37cea72e
- configs/paper/system_cpr.json 56785d58ebf9187a
- configs/paper/system_cprw_equiv_fgmres.json eedaa7bd0152b2ef
- configs/paper/system_cprw_equiv.json d8e22de75fdfd797
- configs/paper/system_cprw_fgmres.json d1d7665097533db0
- configs/paper/system_cprw_inexact_it10.json 2f5107a906afcb04
- configs/paper/system_cprw_inexact_it1.json d15aa63d53d3fefc
- configs/paper/system_cprw_inexact_it2.json 450b8972f212ba31
- configs/paper/system_cprw_inexact_it3.json e2396dbd9dba6ea1
- configs/paper/system_cprw_inexact_it5_classic.json 6be579cfcbe99719
- configs/paper/system_cprw_inexact_it5_full.json 22f1f6a14c892602
- configs/paper/system_cprw_inexact_it5.json af7b813125bf5159
- configs/paper/system_cprw_inexact_it5_no_prolongation.json a25fb5cb3eb88381
- configs/paper/system_cprw_inexact_tol1e-1.json b6a2ba114dadb73b
- configs/paper/system_cprw_inexact_tol1e-2.json 08f1b80cc96ce394
- configs/paper/system_cprw_inexact_tol1e-3.json 8d302fd791f16982
- configs/paper/system_cprw_inexact_tol1e-4.json b07d9a77695b9e5e
- configs/paper/system_cprw_inexact_tol1e-6.json 35f20ef35db0281a
- configs/paper/system_cprw.json d13a10fd177f080f
- configs/paper/system_cprw_noid_fgmres.json 89d2e342ac8018d3
- configs/paper/system_cprw_noid_inexact_it10.json d965ad1ba5e9cae6
- configs/paper/system_cprw_noid_inexact_it1.json 0f07b9b87e2ebfc4
- configs/paper/system_cprw_noid_inexact_it2.json cbddc0eb72cba42b
- configs/paper/system_cprw_noid_inexact_it3.json 54ec1ade2e72ca26
- configs/paper/system_cprw_noid_inexact_it5_classic.json e504684079d4d0e9
- configs/paper/system_cprw_noid_inexact_it5_full.json 31d9292cdf8817a9
- configs/paper/system_cprw_noid_inexact_it5.json 0e077f71ff1af725
- configs/paper/system_cprw_noid_inexact_it5_no_prolongation.json 27d04d1126248d8c
- configs/paper/system_cprw_noid_inexact_tol1e-1.json 2983148b4ddc1c66
- configs/paper/system_cprw_noid_inexact_tol1e-2.json a86c92a6b5e04f5b
- configs/paper/system_cprw_noid_inexact_tol1e-3.json 5f918a75a8a75892
- configs/paper/system_cprw_noid_inexact_tol1e-4.json 53edc14cf1fcf5a5
- configs/paper/system_cprw_noid_inexact_tol1e-6.json c522db0410d55958
- configs/paper/system_cprw_noid.json 3f8bb6e81dc16128
- msw-models/sector01x20/INCLUDE/GRID.GRDECL 82118ce41db7e60f

## 2026-11-13: System-CPRW AMG reuse fix (campaign3)

All System-* results before this date ran with an AMG hierarchy that was never rebuilt:
`ISTLSolverSystem::prepareSystemSolver` ignored `--cpr-reuse-setup`, while classic CPRW
(default `--cpr-reuse-setup=4 --cpr-reuse-interval=30`) rebuilds it every 30 linear solves.
Fix: `results/system_reuse_fix.patch` (uncommitted, applied on top of tag `cg-paper-runs`,
opm-simulators 04f48b499), flow rebuilt in build-mpi on 2026-11-13. Old binary kept as
`results/flow_04f48b499_prefix`. Classic cpr/cprw code is unchanged by the patch.
Check after fix: SECTOR01X20_MSW2, cprw vs system_cprw_equiv = 42/307/783 both
(was 45/320/1342 for system_cprw_equiv before the fix); SPE9 93/237/392 both.
Tables from this build are `results/tables/C_*.txt` (campaign3.sh).

campaign3 was stopped after its Phase A counts (C_A_ML8_S1/S2, C_A_MODEL3_MSW) as too long for now;
it is resumable and handed off (README_HANDOFF.md). Paper tables come from campaign4.sh / campaign4b.sh
(D_* tables, fixed build) and, for classic cpr/cprw, the B_* tables (classic code unchanged).
Decks now include model files by relative path (../msw-models/...); the sector01 INCLUDE files there are
byte-identical to opm-tests/sector01/INCLUDE, so results are unchanged.
