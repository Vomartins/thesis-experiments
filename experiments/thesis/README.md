# Thesis experiments

Every experiment in the thesis, with what is needed to reproduce it. The
methodology is in `../lab/README.md`; how an experiment gets here is in
`../README.md`.

| Experiment | Runs | Code | Write-up |
|---|---|---|---|
| `validation/solution` | 20261225_233217 | stack A | `claude-docs/solution_validation_convergence_check_2512.tex` |
| `validation/solution_default_tol` (its companion with OPM's default tolerances) | 20261226_003700 | stack A | same |

## Code

**Stack A** (from the runs' `metadata.txt`), built by `../../build.sh`
(Release):

| Repository | Commit | Where |
|---|---|---|
| opm-simulators | `209cc6edcd63052cb16f39d39d25d17719faa180` | branch `dev/system-cpr` of github.com/Vomartins/opm-simulators |
| opm-common | `872f599504cad045e13666c62673a419e8da2e00` + `stack/opm-common-findhypre.patch` | OPM/opm-common; the patch is local commit `5ad8d4e95`, build system only |
| opm-grid | `4536a1203efd1234ccbf5768030baafffd4e2645` | OPM/opm-grid |
| Hypre | 2.32.0 (`cb7597ffd`) + `stack/hypre-wave32.patch` | hypre-space/hypre; configured by `stack/build-hypre-hip-w32-nounified.sh` (then `make`, `make install`), installed in `../../install/hypre-w32-nounified` |
| opm-tests | `ce0f557738f561f0acbaa66f61fc571b62123a2a` | OPM/opm-tests, next to opm-syssolver (`~/Dev/opm-tests`) |

The runs' metadata says opm-syssolver `e31554f-dirty`: the `ps0` change was
committed afterwards, as 89a4d4c. It says opm-tests is dirty because reference
results were deleted from that checkout, not deck files.

`validation/solution` runs on the CPU with Dune AMG, so it links Hypre but
does not solve with it.

## Decks

`stack/decks.sha256` lists every opm-tests file the decks read. Check a
checkout with

```bash
cd ~/Dev/opm-tests && sha256sum --quiet -c <this folder>/stack/decks.sha256
```

- norne, msw1: in opm-tests.
- ml8s1: `decks/multilateral/SECTOR01_ML8_S1.DATA`, from
  github.com/ElyesAhmed/msw-models (commit d1464ed), derived from Equinor data
  (Open Database License). It includes files of `sector01` through the symlink
  `decks/sector01`.
- x20 (`sector01x20/`, 480 MB) is **not** in opm-tests upstream, nor in this
  repository: it is untracked in the local opm-tests checkout. Keep a backup.

## Reproduce

```bash
cd experiments/thesis
./run.sh validation/solution
./run.sh validation/solution_default_tol
```

Each campaign takes about an hour with 4 runs at a time. The CPU runs are
deterministic: a rerun gives the same summary vectors, except `TCPU`.

The write-up, from the stored runs:

```bash
V=results/validation
python3 validation/solution/report/gen_2512.py \
    $V/solution/20261225_233217 $V/solution_default_tol/20261226_003700 \
    validation/solution/report/template_2512.tex \
    ../../claude-docs/solution_validation_convergence_check_2512.tex
```

`results/` holds only the campaigns in the table above, the newest of each
experiment. The script also reads three older runs, to compare with them:
`solution/20261218_151515`, `solution/20261222_203617` and
`solution_default_tol/20261223_200551`. They are in
`../lab/results/validation/`, with the calibration runs of the time-step lists
(`solution_convergence/20261218`); keep them there.

`results/` is not in git. Write-ups made before the split (26 Dec 2026) give
paths as `experiments/...`; they are now `experiments/thesis/...` for the
runs above and `experiments/lab/...` for all others.
