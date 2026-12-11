# System-CPRW journal paper: test handoff

**Current handoff: `../README_HANDOFF.md` (13 Nov 2026).** This file keeps the detailed test protocols; its results before 13 Nov are superseded.

Status 13 Nov 2026. Target: Computational Geosciences, ECMOR 2026 collection, submission by 31 Dec 2026.
Paper: `CG_paper/system_cprw_cg.tex` (red-marked changes against ECMOR: `CG_paper/system_cprw_cg_changes.pdf`).
Background: `CG_paper/experiment_plan.md`. Everything for the runs is in `stress_case/`.

## Update 13 Nov 2026: root cause of the CPRW / System-CPRW gap

**System-CPRW never rebuilt its AMG hierarchy.** Classic CPRW follows `--cpr-reuse-setup=4 --cpr-reuse-interval=30`
(Flow defaults): every 30th linear solve it rebuilds the whole solver, with fresh AMG aggregation, and otherwise only
updates values. `ISTLSolverSystem::prepareSystemSolver` ignored this option: it rebuilt only when the well structure
changed, so the aggregation from the first linear system was kept for the whole run.

Evidence (Sector-MSW, `SECTOR01X20_MSW2`): CPRW and `system_cprw_equiv` gave identical residuals up to linear solve 30
and diverged right after the first CPRW rebuild. Classic CPRW with `--cpr-reuse-setup=3` (never rebuild) reproduced
`system_cprw_equiv` exactly (45 steps / 320 Newton / 1342 linear).

Fix: `results/system_reuse_fix.patch` (System solver applies the same reuse policy; uncommitted, on top of tag
`cg-paper-runs`). After the fix, `cprw` and `system_cprw_equiv` match exactly: Sector-MSW 42 / 307 / 783 both, SPE9
93 / 237 / 392 both. **Equivalence (Theorem 2) holds in the code.** B3 is closed; R2 is optional.

Consequences:
- Every System-* number before 13 Nov is confounded by the stale AMG. This includes the identity-row "collapse" and
  "path sensitivity" interpretations below, which are superseded. They are kept only as history.
- campaign3 (`campaign3.sh`, tables `results/tables/C_*.txt`) reruns all System comparisons on the fixed build, with
  default CPRW (`cprw.json`, BiCGStab) in every block.
- Default CPRW (BiCGStab) is the baseline to beat. `cprw_fgmres` is much weaker on the fishbone decks (6 months:
  7003 vs 3343 linear iterations) and must not be the only comparison.
- Sector-MSW: CPRW now wastes 0% of its linear work, so the ECMOR claim that full-space variants avoid 8% wasted work
  is dropped (B5(b)).

## Reading this handoff

The smoke-run numbers below are reported from the earlier campaign; they have not been independently rerun for this revision. Configuration fields were inspected locally. Similar full-simulation iteration totals are a useful diagnostic, but neither establish nor disprove the equivalence theorem. The frozen-system comparison is required for both standard and multisegment wells.

Recommended order: confirm data and build provenance (B2/B6), run the frozen-system checks (R2), add instrumentation (B4), then run the baseline tables and inexact sweeps.

## 0. Before you start (blocking)

| # | Item | Owner | Status |
|---|---|---|---|
| B1 | **Large-grid data.** Cloned from `git@github.com:Vomartins/msw-models.git` (commit `c099457`) to `cprw_system_paper_CG/msw-models/`, with all 39 LFS files pulled (sector01x20 about 480 MB). git-lfs is not installed system-wide; it was unpacked from the Ubuntu package (`apt-get download git-lfs`, `dpkg-deb -x`). Do not use `msw-models-main/` (zip download, LFS pointers only). In sector01x20 the active cells are in `GRID.GRDECL` (`ACTNUM.GRDECL` is empty). `SECTOR01X20_ML8_S2/_S1` are generated. | Elyes | done |
| B2 | **Freeze the code.** All runs on one opm-simulators commit and one build. Current: master `04f48b499` (10 Nov 2026), build `opm/build-mpi`, reports `flow 2027.04-pre`. Tag it (e.g. `cg-paper-runs`) and do not rebuild during the campaign. | Elyes | done: local tags `cg-paper-runs` in opm-common/grid/simulators/tests (unpushed); fix patch on top, see `results/MANIFEST.md` |
| B3 | **Equivalence gap for multisegment wells.** On `opm-tests/sector01/SECTOR01_MSW1.DATA`, CPRW needs 596 linear iterations, System-CPRW 981, and no coarse option closes the gap (`auto` 982, `row_sum` 985, `full` 901, no identity row 677). On SPE9 (standard wells only) the totals are close (392 vs 390). These full-simulation totals do not identify the cause or contradict Theorem 2 by themselves. Check the theorem assumptions and compare operators on a frozen system (R2 below) **before interpreting Tables 4-5**. Coarse-operator differences are one hypothesis. | Elyes / code | **closed 13 Nov**: stale AMG in the System solver, fixed (see Update) |
| B4 | **Timers.** Log time in the well solver, inner iterations and inner residual per linear solve (C1/C2 in `experiment_plan.md`). Without them the well-solve share, the main argument for inexact solves, cannot be reported. | code | open |
| B5 | **Decisions.** (a) Present System-CPRW without the identity coarse row as a variant, or only as an observation? (b) Keep, test or drop the claim that the full-space variants avoid wasted work (Table 4)? | authors | (a) identity off as a variant (paper ~line 322); (b) dropped |
| B6 | **Wrong commit in the papers.** Both the ECMOR paper and the CG appendix cite commit `81b296a68`, a November 2022 merge from before System-CPR existed (added June 2026; System-CPRW August 2026). Verify this reported provenance problem against the actual source repository and original run logs. Recover the commit/build that produced the historical results if possible. Use B2 only for new results; do not relabel historical ECMOR results with a new commit. If provenance cannot be recovered, state that explicitly. | authors | CG paper now cites `04f48b499` (1 MPI process, 1 thread); ECMOR results state unknown provenance |

## 1. Set-up

- Start flow with `mpirun -np 1 flow ...`. A direct start of this build hangs in `MPI_Init`.
- One process, `OMP_NUM_THREADS=1`, `--threads-per-process=1`. **Timing runs one at a time**: concurrent runs slowed
  single runs by 3-5x on this machine. Iteration counts are unaffected and may run in parallel.
- `run_matrix.py DECK --solvers <preset or json>... [--repeat 3] [--timeout 3600] [--csv results/CASE.csv] [--jobs 1]`
  runs every configuration, appends one CSV row per run (deck, config, repeat, flow version, steps, Newton, linear,
  wasted %, total/linear/setup time, step cuts, control switches, return code, wall time) and prints the medians.
  Override the binary with `FLOW=/path/to/flow`.
- Always use `--timeout`: weak inexact settings can stall (1 inner iteration on an MSW case reached 6909 time steps
  without finishing).
- `make_multilateral.py` builds the stress decks; `plot_model.py DECK` plots the wells.

## 2. Configurations: `configs/paper/`

| File | Method |
|---|---|
| `cpr`, `cprw`, `system_cpr`, `system_cprw` | the four `--linear-solver` presets, written out |
| `system_cprw_equiv` | Candidate matching configuration (`well_transfer=classic`, identity row on, `well_coarse_diagonal=auto`); validate with R2 before making equivalence claims |
| `system_cprw_noid` | identity coarse row for pressure-controlled wells off |
| `*_fgmres` | same with FGMRES outer (restart 20) |
| `system_cprw[_noid]_inexact_itN` | inner FGMRES + DILU, N = 1, 2, 3, 5, 10 iterations |
| `system_cprw[_noid]_inexact_tolT` | inner FGMRES + DILU to tolerance T = 1e-1 ... 1e-6 |
| `system_cprw[_noid]_inexact_it5_<transfer>` | `well_transfer` = classic, no_prolongation, full |

All 38 run on SPE9. **Use the JSON files, not the presets, in the paper runs**: a JSON file without
`well_identity_on_pressure_control` gets `false`, while `--linear-solver=system_cprw` sets `true`.
`configs/ecmor/` holds the ECMOR appendix listings for reference; `ecmor_system_cprw.json` no longer runs
(preconditioner type `system_cprw` was removed).

## 3. ECMOR cases to rerun (Tables 2-5)

**Rerun all four tables for the new journal campaign on one documented build.** Historical reproducibility remains unresolved: the cited commit is wrong (B6), System-CPRW was
rewritten afterwards (about 30 commits on its CPRW pressure stage), the classic CPRW changed for MSWs, and the preset
coarse solver changed (ECMOR: 3 loop-solver iterations, tol 1e-3; now: 1 iteration, tol 0.1).

| Table | Case and deck | Configurations (3 repeats each) | Notes |
|---|---|---|---|
| 2 | SPE9: `opm-tests/spe9/SPE9.DATA` (matches the ECMOR deck) | `cpr`, `cprw`, `system_cpr`, `system_cprw`, `system_cprw_equiv` | Seconds per run |
| 3 | Norne: `opm-tests/norne/NORNE_ATW2013.DATA` | same five | Several minutes per run |
| 4 | Sector-MSW: `msw-models/sector01x20/SECTOR01X20_MSW2.DATA` | same five, plus `system_cprw_noid` | Needs B3. Check that CPR and CPRW now differ (ECMOR had identical numbers; on the unrefined deck they now differ: 728 vs 596) |
| 5 | Sector-MSW, inexact well solves | Run 0 `system_cprw_fgmres` (exact, FGMRES), `system_cprw_inexact_it1`, `_it5` | Old Runs 4-5 (BiCGStab outer with a Krylov inner solver) are now rejected by the code: drop them, or use a stationary inner solver (`preconditioner2inverseoperator` + DILU) with BiCGStab |

Reported smoke results on the candidate build (linear iterations; ECMOR values in brackets). B2 still needs to be completed:

| Case | CPR | CPRW | System-CPR | System-CPRW | System-CPRW equiv |
|---|---|---|---|---|---|
| SPE9 | 847 (827) | 392 (383) | 860 (831) | 390 (413) | 390 |
| Norne | 4191 (3833) | 2245 (1842) | 4325 (3855) | 2226 (1939) | 2226 |
| Sector-MSW, unrefined (`SECTOR01_MSW1`) | 728 | 596 | 818 | 981 | 982 |

Standard-well totals are close (SPE9 392 vs 390, Norne 2245 vs 2226), while the MSW discrepancy is larger (B3). Equivalence remains unverified on frozen systems for all cases.
CPRW on Norne now needs more linear iterations than in ECMOR (2245 vs 1842), most likely because of the cheaper
coarse solve in the current presets; expect all published numbers to change. The Norne timings above are not usable
(other runs shared the machine); only iteration counts are.

### R2: frozen-system equivalence check

Save one Jacobian and right-hand side from SPE9 and one from the available unrefined Sector-MSW case. Preserve all four blocks, variable ordering, pressure restrictions/weights, active well controls and solver configuration. Verify what the matrix-dump option actually exports; a reduced matrix alone is insufficient.

1. Compare CPR/System-CPR and CPRW/`system_cprw_equiv` on the same frozen systems. Use exact well solves, matching fixed linear AMG/smoother operators, and the same right-preconditioned Krylov algorithm and stopping norm. Verify the implementation's preconditioning side and any scaling.
2. Start with the same reservoir guess and set `x_w^0 = A_ww^-1 (b_w - A_wr x_r^0)`. Match auxiliary vectors; in BiCGStab the shadow residual must have zero well component.
3. First check the consistency lemma on a few reservoir vectors: the full preconditioner applied to `(v,0)` should match `(M v, -A_ww^-1 A_wr M v)`. Compare coarse matrices, restrictions and smoother actions if this fails.
4. Record relative reservoir-iterate differences, true reservoir residual histories, full well residuals, and actual operator/preconditioner/well-solve counts. Compare raw or consistently normalized residuals. Expect agreement consistent with floating-point error and conditioning, not bit-identical output. Fix the comparison tolerance before interpreting results.
5. Repeat with an inconsistent full initial guess as a diagnostic. The theorem does not require equivalence in that experiment.

Deliverable: residual-history plots, iterate-error summary, and a diagnosis tied to specific assumptions or operator differences. Do not attribute the full-simulation gap to Newton paths until this check supports that explanation.

### Timing and nonlinear-failure diagnostics

Run three sequential repeats for reported timing configurations and report medians plus ranges. Separate well-factorization/setup time, well-solve application time, AMG setup/application, reservoir smoothing and operator work; document nested timers to avoid double counting. Count actual preconditioner applications because BiCGStab and FGMRES iterations perform different amounts of work.

Record true reservoir and well residuals at linear exit, termination reasons, iteration-limit events and time-step rejection reasons. Wasted linear work means work discarded with rejected time steps; it does not by itself indicate a failed linear solve. Test the proposed explanation for reduced wasted work, and scope any conclusion to cases supported by the new measurements.

## 4. New stress case (fishbone MSW producers)

Built by `make_multilateral.py` on sector01 (14k cells) and on sector01x20 (about 280k cells; the mother
bore keeps the same number of segments). Decks ready on sector01:

| Deck | Wells / branches / segments / connections | Command |
|---|---|---|
| `SECTOR01_ML6_S2` | 6 / 24 / 96 / 155 | `--wells 6` |
| `SECTOR01_ML8_S2` | 8 / 32 / 128 / 209 | `--wells 8 --orat 3000 --months 24` |
| `SECTOR01_ML8_S1` | 8 / 32 / 224 / 209 | `--wells 8 --cells-per-segment 1 --orat 3000 --months 24` |
| `SECTOR01X20_ML8_S2` | 8 / 32 / 128 / 2964 | `--model sector01x20 --wells 8 --orat 3000 --months 24` |
| `SECTOR01X20_ML8_S1` | 8 / 32 / 224 / 2964 | `--model sector01x20 --wells 8 --cells-per-segment 1 --orat 3000 --months 24` |

Smoke checks on the x20 grid (CPRW preset, two runs sharing the machine): `SECTOR01X20_MSW2` (ECMOR Tables 4-5) completes, 349 linearizations, 783 linear iterations, 260 s. `SECTOR01X20_ML8_S2` reached day 118 of 731 in the 600 s limit, with 5 step cuts (one linear-solver failure, four Newton-limit failures) and 2 control switches, so it is a hard case. Expect roughly 30-60 min per configuration run alone; budget T1 accordingly or use `--months 12`.

First decisive test on `SECTOR01X20_ML8_S2_6M` (x20 grid, 6 months, FGMRES outer for all, sequential single runs; a 4-process geomechanics job shared the machine, so times are indicative):

| Configuration | Steps | Newton | Linear | Wasted lin. | Step cuts (linear failures) | Total (s) |
|---|---|---|---|---|---|---|
| `cprw_fgmres` | 214 | 1231 | 7003 | 13.1% | 41 (39) | 716 |
| `system_cprw_fgmres` (identity row on) | 1019 | 1617 | 22157 | 37.2% | 412 (at least 100) | 1526 |
| `system_cprw_noid_fgmres` | 145 | 1252 | 5448 | 7.1% | 10 (4) | 688 |
| `system_cprw_noid_inexact_tol1e-2` | 145 | 1252 | 5448 | 7.1% | 10 (4) | 698 |

Matched check: `system_cprw_equiv_fgmres` (coarse diagonal `auto`, i.e. row sum for MSWs as in classic CPRW, identity row on) gives exactly the same counts as `system_cprw_fgmres` (1019 steps, 22157 linear, 412 cuts). The two diagonal options agree for these wells, so the coarse diagonal is not the cause: with matched options System-CPRW still deviates strongly from CPRW (B3 confirmed; R2 required).

*Superseded 13 Nov (stale AMG, see Update).* Identity-row diagnosis (11 Nov). (a) In the 6-month run, identity on and off are identical step by step until P02 switches to BHP (time step 13); the identity-on run then collapses. CPRW and System-CPRW already diverge at time step 4, before any switch, after identical steps 0-3. (b) Controlled test `SECTOR01X20_ML8_BHP_1M` (all producers on BHP from t=0, 1 month, counts only): CPRW and `system_cprw_equiv_fgmres` give identical per-step Newton and linear counts for the first two time steps (failure and retry included) with pressure-controlled MSWs, then drift apart (totals 3062 vs 3272 linear, 8 vs 16 cuts). `system_cprw_noid_fgmres` differs from the first system and needs 2422 linear, 5 cuts. Interpretation: no evidence of a bug in the identity-row path; the large CPRW/System-CPRW gap is sensitivity of a fragile nonlinear path to rounding-level differences; the identity-off variant is better from the first linear system onwards, so it is a genuine improvement. Iterate-level confirmation (R2) is still recommended.

*Superseded 13 Nov.* `system_cprw_fgmres` and `system_cprw_noid_fgmres` differ only in `well_identity_on_pressure_control`, so the identity row alone causes the collapse (this is likely the core of B3). Without it, System-CPRW is more robust than CPRW (10 vs 41 step cuts, 22% fewer linear iterations) but only about 4% faster. The inexact solve at tolerance 1e-2 gave identical iteration counts, so the inner solve was effectively exact; tighter caps (`itN`) are needed to see any effect.

Screen of public decks (FGMRES outer, runs in parallel, so only counts are valid; linear iterations, step cuts in brackets): Norne CPRW 4372 (0), System-CPRW 4327 (0), no identity row 4418 (0); Drogon history 787 / 743 / 743 (no cuts, no switches); model2 MSW group control 196 / 175 / 175; model3 MSW 335 (2) / 264 (1) / 264 (1); model3 multilateral 273 / 259 / 259. The decks without nonlinear difficulty show no meaningful difference; System-CPRW gains only on the multisegment decks with step cuts, and the identity row matters only on the x20 fishbone deck.

First results on `SECTOR01_ML8_S1` (sequential, single runs):

| Configuration | Steps | Newton | Linear | Wasted lin. | Total (s) |
|---|---|---|---|---|---|
| CPRW | 108 | 893 | 1674 | 2.2% | 23.2 |
| System-CPRW (preset) | 108 | 884 | 1841 | 3.6% | 23.0 |
| System-CPRW, no identity row | 104 | 841 | 1015 | 4.8% | 20.1 |
| System-CPRW, no identity row, inexact (FGMRES; inner BiCGStab + ILU0, 5 its, tol 1e-2) | 91 | 698 | 3023 | 6.5% | 18.0 |
| System-CPRW, identity row, same inexact solve | 149 | 991 | 5818 | 13.1% | 28.4 |

Preliminary observations: the reported counts differ between CPRW and System-CPRW; the cause remains unresolved pending R2. Turning the identity row off reduced iteration counts in this single run, but this is a distinct algorithmic variant and needs controlled repeats. One reported inexact run was faster (18.0 s versus 20.1 s for its exact no-identity counterpart), with a different nonlinear path and no exact-FGMRES control in this table. These data establish neither a reliable speedup nor the absence of one. The inexact rows used ad-hoc configurations (inner BiCGStab + ILU0) that are not in `configs/paper/`; rerun with the `configs/paper/` inexact files.

| ID | Test | Configurations | Decides |
|---|---|---|---|
| T1 | Four-method comparison on `SECTOR01X20_ML8_S2` and `_S1` | `cpr`, `cprw`, `system_cpr`, `system_cprw_equiv`, `system_cprw_noid`, and the `_fgmres` versions | New results subsection |
| T2 | Identity row on/off on all MSW decks, incl. Sector-MSW | Matched copies of one baseline JSON, differing only in `well_identity_on_pressure_control` | B5(a); existing equiv/noid files also differ in coarse diagonal |
| T3 | Inexact sweep (Proposition 3) | `*_inexact_itN`, `*_inexact_tolT`, identity on and off, `--timeout` | New figure: outer iterations and time vs inner accuracy |
| T4 | Keep or drop r_bhp | New controlled toggle: same operators and inexact solver, change only the restricted BHP coarse RHS | Proposition 3, item 2; requires instrumentation/configuration support |
| T5 | Scaling | x20 decks with `--wells 4/8` and `--laterals 1/2/3` | When inexact solves pay off (needs B4) |

### Controls for the new tests

- **Exact FGMRES baseline:** compare each inexact family with an exact-well FGMRES run using the same transfer, identity-row, coarse-diagonal and restart settings. The matched baselines are `system_cprw_fgmres` (identity on) and `system_cprw_noid_fgmres` (identity off): they differ from the inexact files only in the `well_solver` block (`contract_d`, `classic`, outer FGMRES restart 20, outer tol 5e-3, maxiter 20). `system_cprw_equiv_fgmres` uses `auto` and is not a matched baseline. Do not mix these settings when attributing an effect to inner accuracy.
- **T3 stopping controls:** the `itN` files use tolerance `1e-12`, so N is a cap rather than a guaranteed iteration count. The `it5_<transfer>` files use inner tolerance `1e-2`, so `it5_classic` is not identical to `it5`; compare transfers only among the three `it5_<transfer>` files. The tolerance files have a safety cap of 200 and inner restart 10. Log achieved true relative inner residuals and termination reasons, including safety-cap hits. Start inner solves from zero. Keep capped and tolerance-converged results distinguishable.
- **Direct perturbation check:** on a frozen system, measure the reservoir-residual perturbation and compare it with `A_rw A_ww^-1 delta_w`, using a direct reference solve. This checks Proposition 3's identity separately from performance trends.
- **T4 isolation:** `classic`, `no_prolongation` and `full` change transfer settings; they are separate variant experiments, not a demonstrated keep/drop-RHS switch. Implement or verify an explicit coarse-RHS-only toggle. Confirm that the inexact run has a nonzero restricted well residual and include an exact-solve control. Do not assume dropping the residual must worsen every case.
- **Fixed versus variable inner operator:** if tested, compare a fixed number of stationary DILU/ILU correction sweeps with an inner Krylov solve, with unchanged factors and zero initial guess. Treat BiCGStab success or failure as empirical evidence; it does not establish a general guarantee. Do not bypass the code's rejection of unsupported solver combinations.
- **FGMRES diagnostics:** state restart length (currently 20), optionally compare 10/20/40, and record the true exit residual beside the solver estimate.
- **Large-case evidence:** report well-block dimensions, nonzeros, factor fill where available, segment counts and the fraction of runtime in well setup/solves. A larger reservoir grid alone does not establish that the well solve is a bottleneck.

## 5. Deliverables

- One CSV per case in `stress_case/results/` (from `--csv`), 3 repeats for timing tables, 1 for sweeps.
- Keep the `run.log`, `.PRT` and `.DBG` of every run (they hold the property tree actually used).
- A short note per test: what changed relative to the expectation above.
- A run manifest with exact commits for the build dependencies, binary/build identity, model checksums, complete JSON files, hardware, MPI/thread settings and command lines.
- R2 plots and iterate differences; inner-accuracy plots; timing ranges and work counts; a short explanation of any failed or timed-out run. Keep timeouts out of successful-run timing medians and report them separately.
- Updated journal tables and scoped claims. Preserve historical ECMOR values with their actual provenance or an explicit provenance limitation.
