#!/bin/bash
# Builds the slim colleague handoff zip: paper, scripts, configs, decks, result tables, fix patch.
# Model data lives in https://github.com/ElyesAhmed/msw-models (not zipped); no run logs or output.
set -e
cd "$(dirname "$0")/.."
N=cprw_system_cg_handoff
Z=$PWD/$N.zip
STAGE=$(mktemp -d)
mkdir -p $STAGE/$N/CG_paper $STAGE/$N/stress_case/results
cp README_HANDOFF.md $STAGE/$N/
cp CG_paper/{system_cprw_cg.tex,system_cprw_cg.pdf,system_cprw_cg_changes.pdf,system_cpr_ecmor_sn.tex,cprw_full.bib,sn-jnl.cls,sn-mathphys-num.bst,make_changes_pdf.sh,experiment_plan.md} $STAGE/$N/CG_paper/
cp stress_case/{*.py,*.sh,*.DATA,HANDOFF_tests.md} $STAGE/$N/stress_case/
cp -r stress_case/configs $STAGE/$N/stress_case/
cp -r stress_case/results/tables $STAGE/$N/stress_case/results/
cp stress_case/results/{*.csv,MANIFEST.md,system_reuse_fix.patch,campaign.log,HANDOFF_tests_2026-11-11.md} $STAGE/$N/stress_case/results/
rm -f $Z; (cd $STAGE && zip -qr $Z $N); rm -rf $STAGE
ls -la $Z
