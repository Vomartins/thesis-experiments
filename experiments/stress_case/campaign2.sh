#!/bin/bash
# Default OPM CPRW (BiCGStab, configs/paper/cprw.json) on every deck that so far had only
# the FGMRES variants. Counts now (parallel); timings after campaign.sh finishes (sequential).
cd "$(dirname "$0")"
T=${OPM_TESTS:-/home/ahmed/Documents/Projects/opm/src/opm-tests}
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
# ---------------- counts, in parallel ----------------
block A2_ML8_S1 SECTOR01_ML8_S1.DATA 1 1 3600 $C/cprw.json &
block A2_ML8_S2 SECTOR01_ML8_S2.DATA 1 1 3600 $C/cprw.json &
block A2_MODEL3_MSW $T/model3/2_MSWWELL_MODEL3.DATA 1 1 3600 $C/cprw.json &
wait
# ---------------- timings, after the main campaign ----------------
until grep -q "campaign finished" $LOG; do sleep 300; done
block B2_X20_ML8_S2_6M SECTOR01X20_ML8_S2_6M.DATA 1 3 7200 $C/cprw.json $C/cprw_fgmres.json $C/system_cprw_noid_fgmres.json
block B2_ML8_BHP_1M SECTOR01X20_ML8_BHP_1M.DATA 1 3 7200 $C/cprw.json
block B2_X20_ML8_S2_24M SECTOR01X20_ML8_S2.DATA 1 3 10800 $C/cprw.json
echo "$(date -Iseconds) campaign2 finished" >> $LOG
