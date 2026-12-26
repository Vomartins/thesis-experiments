#!/bin/bash
# CG paper run campaign on the frozen build (tag cg-paper-runs, see results/MANIFEST.md).
# Phase A: iteration-count runs, several at a time (timings not valid).
# Phase B: timing runs, strictly one at a time, 3 repeats.
# Resumable: a block whose table file exists is skipped. Log: results/campaign.log
cd "$(dirname "$0")"
T=${OPM_TESTS:-/home/ahmed/Documents/Projects/opm/src/opm-tests}
X=../msw-models/sector01x20
C=configs/paper
R=results
LOG=$R/campaign.log
mkdir -p $R/tables

block() {  # name deck jobs repeat timeout configs...
    local name=$1 deck=$2 jobs=$3 rep=$4 to=$5; shift 5
    local tab=$R/tables/$name.txt
    if [ -s "$tab" ]; then echo "$(date -Iseconds) skip $name" >> $LOG; return; fi
    echo "$(date -Iseconds) start $name" >> $LOG
    python3 run_matrix.py "$deck" --solvers "$@" --jobs $jobs --repeat $rep --timeout $to \
        --tag _$name --csv $R/$name.csv > $tab.tmp 2>&1 && mv $tab.tmp $tab
    echo "$(date -Iseconds) done $name" >> $LOG
}
cfg() { for c in "$@"; do printf '%s ' $C/$c.json; done; }
ID3=$(cfg cprw_fgmres system_cprw_fgmres system_cprw_noid_fgmres)

# ---------------- Phase A: counts only, in parallel ----------------
block A_ML8_S1 SECTOR01_ML8_S1.DATA 3 1 3600 $ID3 &
block A_ML8_S2 SECTOR01_ML8_S2.DATA 3 1 3600 $ID3 &
block A_MODEL3_MSW $T/model3/2_MSWWELL_MODEL3.DATA 3 1 3600 $ID3 &
block A_INEXACT_IT SECTOR01X20_ML8_BHP_1M.DATA 5 1 3600 \
    $(cfg system_cprw_noid_inexact_it1 system_cprw_noid_inexact_it2 system_cprw_noid_inexact_it3 \
          system_cprw_noid_inexact_it5 system_cprw_noid_inexact_it10) &
wait
block A_INEXACT_TOL SECTOR01X20_ML8_BHP_1M.DATA 5 1 3600 \
    $(cfg system_cprw_noid_inexact_tol1e-1 system_cprw_noid_inexact_tol1e-2 system_cprw_noid_inexact_tol1e-3 \
          system_cprw_noid_inexact_tol1e-4 system_cprw_noid_inexact_tol1e-6)

# ---------------- Phase B: timings, one run at a time ----------------
ECMOR=$(cfg cpr cprw system_cpr system_cprw system_cprw_equiv system_cprw_noid)
block B_SPE9 $T/spe9/SPE9.DATA 1 3 3600 $ECMOR
block B_ML8_BHP_1M SECTOR01X20_ML8_BHP_1M.DATA 1 3 7200 $ID3
block B_X20_ML8_S2_24M SECTOR01X20_ML8_S2.DATA 1 3 10800 $(cfg cprw_fgmres system_cprw_noid_fgmres)
block B_X20_ML8_S2_24M_ID SECTOR01X20_ML8_S2.DATA 1 1 10800 $(cfg system_cprw_fgmres)
block B_NORNE $T/norne/NORNE_ATW2013.DATA 1 3 7200 $ECMOR
block B_SECTOR_MSW $X/SECTOR01X20_MSW2.DATA 1 3 7200 $ECMOR
block B_SECTOR_MSW_INEXACT $X/SECTOR01X20_MSW2.DATA 1 3 7200 \
    $(cfg system_cprw_fgmres system_cprw_inexact_it1 system_cprw_inexact_it5 system_cprw_noid_fgmres system_cprw_noid_inexact_it5)
echo "$(date -Iseconds) campaign finished" >> $LOG
