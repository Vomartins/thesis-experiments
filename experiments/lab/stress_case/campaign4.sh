#!/bin/bash
# Short timing set on the fixed build for paper Tables 2-4 (campaign3 was stopped as too long).
# SPE9 x3; Norne and Sector-MSW x1, sequential. Classic cpr/cprw times for Norne/Sector-MSW x3
# are in B_NORNE / B_SECTOR_MSW (classic code unchanged by the fix).
cd "$(dirname "$0")"
T=${OPM_TESTS:-/home/ahmed/Documents/Projects/opm/src/opm-tests}
X=../msw-models/sector01x20
C=configs/paper; R=results; LOG=$R/campaign.log
block() { local name=$1 deck=$2 rep=$3; shift 3; local tab=$R/tables/$name.txt
  [ -s "$tab" ] && return; echo "$(date -Iseconds) start $name" >> $LOG
  python3 run_matrix.py "$deck" --solvers "$@" --jobs 1 --repeat $rep --timeout 3600 \
    --tag _$name --csv $R/$name.csv > $tab.tmp 2>&1 && mv $tab.tmp $tab
  echo "$(date -Iseconds) done $name" >> $LOG; }
cfg() { for c in "$@"; do printf '%s ' $C/$c.json; done; }
block D_B_SPE9 $T/spe9/SPE9.DATA 3 $(cfg cpr cprw system_cpr system_cprw system_cprw_equiv system_cprw_noid)
block D_B_SECTOR_MSW $X/SECTOR01X20_MSW2.DATA 1 $(cfg cprw system_cpr system_cprw system_cprw_noid)
block D_B_NORNE $T/norne/NORNE_ATW2013.DATA 1 $(cfg system_cpr system_cprw system_cprw_noid)
echo "$(date -Iseconds) campaign4 finished" >> $LOG
