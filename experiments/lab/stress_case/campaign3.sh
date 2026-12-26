#!/bin/bash
# Campaign for the journal paper with the build of branch cg-paper-system-cprw
# (README_HANDOFF.md, section 0). Version of 22 Nov 2026. The 13 Nov version of this script
# produced results/C_A_* with the earlier build; those tables are not used in the paper.
#
# - Default CPRW (cprw.json, BiCGStab) is in every block. Blocks with FGMRES System runs also
#   have the FGMRES-matched cprw_fgmres.
# - All runs go one at a time, so the times are valid. For counts only, call run_matrix.py
#   directly with --jobs.
# - The inexact blocks switch on the well-solve counters of the System runs
#   (run_matrix.py --well-stats). They cost two norms of the well vectors per well solve.
# - A block is skipped if its table exists and was made with the same flow binary, configs,
#   deck and settings (the "key" line at the end of the table). A table from another build
#   or setup is kept: the block is skipped with a STALE line in the log, and you move the
#   table away to rerun it. If a run fails, the table stays as .tmp and the block runs again
#   next time, except in the inexact sweep, where a failing configuration is a result.
#
# Usage: ./campaign3.sh [BLOCK ...]      (no argument: all blocks, in the order below)
# Environment: FLOW (flow binary), OPM_TESTS (opm-tests checkout). The fishbone decks of this
# folder include files from ../msw-models, so keep a msw-models checkout next to stress_case.
# Estimated time, one run at a time: about 10 h, of which 4.5-5.5 h in the last block.
SELF=$(readlink -f "$0")
cd "$(dirname "$SELF")" || exit 1
export FLOW=${FLOW:-/home/ahmed/Documents/Projects/opm/build-mpi/opm-simulators/bin/flow}
T=${OPM_TESTS:-/home/ahmed/Documents/Projects/opm/src/opm-tests}
X=../msw-models/sector01x20
C=configs/paper
R=results
LOG=$R/campaign.log
OPTS=
WANT=("$@")
for b in "${WANT[@]}"; do
    grep -qE "block $b( |$)" "$SELF" || { echo "unknown block: $b" >&2; exit 1; }
done
FLOW_PATH=$(command -v "$FLOW") || { echo "flow not found: $FLOW" >&2; exit 1; }
FLOW_SHA=$(sha256sum "$FLOW_PATH" | cut -d' ' -f1)
mkdir -p $R/tables

block() {  # name deck repeat timeout configs...   (extra run_matrix.py options in $OPTS)
    local name=$1 deck=$2 rep=$3 to=$4; shift 4
    if [ ${#WANT[@]} -gt 0 ] && [[ " ${WANT[*]} " != *" $name "* ]]; then return 0; fi
    local tab=$R/tables/$name.txt csv=$R/$name.csv key
    key=$( { echo "$FLOW_SHA $rep $to $OPTS $*"; cat "$deck" "$@"; } | sha256sum | cut -c1-16)
    if [ -s "$tab" ]; then
        if grep -qx "key $key" "$tab"; then
            echo "$(date -Iseconds) skip $name" >> $LOG
        else
            echo "$(date -Iseconds) STALE $name: $tab is from another build or setup; move it away to rerun" >> $LOG
        fi
        return 0
    fi
    echo "$(date -Iseconds) start $name" >> $LOG
    rm -f $csv.tmp
    # run_matrix.py exits non-zero if a run failed, timed out or has no complete summary
    # (unless --allow-failed); the table and CSV then stay as .tmp.
    if python3 run_matrix.py "$deck" --solvers "$@" --repeat $rep --timeout $to $OPTS \
        --tag _$name --csv $csv.tmp > $tab.tmp 2>&1; then
        echo "key $key" >> $tab.tmp
        mv --backup=numbered $csv.tmp $csv
        mv --backup=numbered $tab.tmp $tab
        echo "$(date -Iseconds) done $name" >> $LOG
    else
        echo "$(date -Iseconds) FAILED $name (see $tab.tmp)" >> $LOG
    fi
}
cfg() { for c in "$@"; do printf '%s ' $C/$c.json; done; }

# Classic CPRW / System-CPRW x coarse diagonal of the MSWs (row sum, contract D) x coarse
# equation of pressure-controlled wells (trivial, contracted). Pairs with the same coarse
# matrix, which give the same iterates with exact well solves: cprw / system_cprw_equiv,
# cprw_noid / system_cprw_equiv_noid, cprw_contract_d / system_cprw,
# cprw_contract_d_noid / system_cprw_noid.
FACT=$(cfg cprw system_cprw_equiv cprw_noid system_cprw_equiv_noid \
           cprw_contract_d system_cprw cprw_contract_d_noid system_cprw_noid)
# Standard wells only (SPE9, Norne): the coarse diagonal option changes nothing there.
STD=$(cfg cpr system_cpr cprw system_cprw cprw_noid system_cprw_noid)
# Sector-MSW: Table 4 plus the matched pairs.
SMSW=$(cfg cpr system_cpr cprw system_cprw_equiv cprw_contract_d system_cprw \
           cprw_contract_d_noid system_cprw_noid)

# Table 5 and the classic control: fishbone S2 and S1 (about 20 s per run).
block F_FISH_S2 SECTOR01_ML8_S2.DATA 3 900 $FACT
block F_FISH_S1 SECTOR01_ML8_S1.DATA 3 900 $FACT
# Tables 2-4.
block F_SPE9 $T/spe9/SPE9.DATA 3 900 $STD
block F_SECTOR_MSW $X/SECTOR01X20_MSW2.DATA 3 3600 $SMSW
block F_NORNE $T/norne/NORNE_ATW2013.DATA 3 3600 $STD
# Table 6, and E4 (well_transfer classic / no_prolongation / full) at one and five inner
# iterations. The producers stay on rate control, so no_prolongation and full restrict their
# well residual.
OPTS=--well-stats block F_SECTOR_MSW_INEXACT $X/SECTOR01X20_MSW2.DATA 1 3600 \
    $(cfg cprw cprw_fgmres system_cprw system_cprw_fgmres \
          system_cprw_inexact_it1 system_cprw_inexact_it1_no_prolongation system_cprw_inexact_it1_full \
          system_cprw_inexact_it5 system_cprw_inexact_it5_no_prolongation system_cprw_inexact_it5_full)
# Inner accuracy sweep and E4 at five inner iterations on the x20 fishbone with all producers
# on BHP control. The identity row is off, so no_prolongation and full restrict the well
# residual of the producers. Two inner iterations failed in the 13 Nov runs; that is a result.
OPTS="--well-stats --allow-failed" block F_BHP_1M_INEXACT SECTOR01X20_ML8_BHP_1M.DATA 1 3600 \
    $(cfg cprw cprw_fgmres system_cprw_noid_fgmres \
          system_cprw_noid_inexact_it2 system_cprw_noid_inexact_it5 system_cprw_noid_inexact_it10 \
          system_cprw_noid_inexact_tol1e-1 system_cprw_noid_inexact_tol1e-2 system_cprw_noid_inexact_tol1e-4 \
          system_cprw_noid_inexact_it5_no_prolongation system_cprw_noid_inexact_it5_full)
# Refined fishbone, 24 months, rate to BHP control: default CPRW, System-CPRW, and the matched
# classic and System configurations with the contracted equation.
block F_X20_ML8_S2_24M SECTOR01X20_ML8_S2.DATA 3 10800 \
    $(cfg cprw system_cprw cprw_contract_d_noid system_cprw_noid)
# CPRW* baselines for F_BHP_1M_INEXACT, which has System-CPRW* but no classic CPRW* run: is the
# gain of System-CPRW* over CPRW there from the contracted equation or from the full-space form?
# system_cprw_noid_fgmres is repeated so that the matched FGMRES pair is timed in the same block.
OPTS=--well-stats block F_BHP_1M_STAR SECTOR01X20_ML8_BHP_1M.DATA 1 3600 \
    $(cfg cprw_contract_d_noid cprw_contract_d_noid_fgmres system_cprw_noid system_cprw_noid_fgmres)

# Added 23 Nov after the review: unstarred classic CPRW with contract D on the refined fishbone,
# so that cprw_contract_d -> cprw_contract_d_noid changes only the coarse equation of the
# pressure-controlled wells (as system_cprw -> system_cprw_noid does).
block F_X20_ML8_S2_24M_CD SECTOR01X20_ML8_S2.DATA 3 10800 $(cfg cprw_contract_d)
# Default CPRW in the same setting as F_BHP_1M_STAR (the baseline rule of AGENTS.md).
OPTS=--well-stats block F_BHP_1M_STAR_CPRW SECTOR01X20_ML8_BHP_1M.DATA 1 3600 $(cfg cprw)

[ ${#WANT[@]} -gt 0 ] || echo "$(date -Iseconds) campaign3 finished" >> $LOG
