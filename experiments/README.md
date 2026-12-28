# Experiments

| Folder | Holds |
|---|---|
| `lab/` | All ongoing work: every experiment that is not in the thesis, and its results. |
| `thesis/` | The experiments that are in the thesis, with everything needed to reproduce them. |

Both have the same layout (`run.sh`, `configs/`, `tools/`, `decks/`,
`<group>/<experiment>/`, `results/<group>/<experiment>/<id>/`) and are run the
same way, from inside the folder:

```bash
cd experiments/lab    && ./run.sh validation/cpu_gpu
cd experiments/thesis && ./run.sh validation/solution
```

The methodology (layers, config names, provenance, timing, adding an
experiment) is in `lab/README.md`. What the thesis holds, and the code it was
run with, is in `thesis/README.md`.

`thesis/` has its own copy of the runner, tools, configs and decks, limited to
what its experiments use. This is on purpose: changes in `lab/` cannot change
a thesis experiment. Fix a bug in both.

## Moving an experiment from lab to thesis

When the experiment is validated and its section is written:

1. `git mv lab/<group>/<name> thesis/<group>/<name>`.
2. Move the campaign the section uses, from `lab/results/<group>/<name>/<id>`
   to the same path in `thesis/results/`. Only that campaign goes there, the
   newest; older runs stay in the lab. When a newer campaign replaces it in
   the thesis, move the old one back to the lab.
3. Copy its report script and template from the run's `report/` (not in git)
   to `thesis/<group>/<name>/report/`. If the script reads other runs, make
   it read them from `../lab/results/`.
4. Add what it needs and the thesis does not have yet: decks (`decks.conf`,
   `decks/`, `stack/decks.sha256`) and tools. If `run.sh`, a tool or
   `make-configs.sh` changed in the lab since the last move, update the thesis
   copy and check that the experiments already there still give their results.
5. Run `configs/make-configs.sh --all` in both folders. The lab drops the
   configs that only this experiment used.
6. Check it: the configs equal the `config.json` of the campaign's runs, the
   report script reproduces the write-up, and one deck rerun gives the
   campaign's results.
7. Add it to `thesis/README.md`, with its run ids and the code versions.
