#!/bin/bash
# Follows campaign4: Table 5 (inexact well solves, Sector-MSW) x1 and the small fishbone decks x3, fixed build.
cd "$(dirname "$0")"
X=../msw-models/sector01x20
C=configs/paper; R=results; LOG=$R/campaign.log
block() { local name=$1 deck=$2 rep=$3; shift 3; local tab=$R/tables/$name.txt
  [ -s "$tab" ] && return; echo "$(date -Iseconds) start $name" >> $LOG
  python3 run_matrix.py "$deck" --solvers "$@" --jobs 1 --repeat $rep --timeout 3600 \
    --tag _$name --csv $R/$name.csv > $tab.tmp 2>&1 && mv $tab.tmp $tab
  echo "$(date -Iseconds) done $name" >> $LOG; }
cfg() { for c in "$@"; do printf '%s ' $C/$c.json; done; }
until grep -q "campaign4 finished" $LOG; do sleep 20; done
block D_B_ML8_S1 SECTOR01_ML8_S1.DATA 3 $(cfg cprw system_cprw system_cprw_noid)
block D_B_ML8_S2 SECTOR01_ML8_S2.DATA 3 $(cfg cprw system_cprw system_cprw_noid)
block D_B_SECTOR_MSW_INEXACT $X/SECTOR01X20_MSW2.DATA 1 \
    $(cfg system_cprw_fgmres system_cprw_inexact_it1 system_cprw_inexact_it5 system_cprw_noid_fgmres system_cprw_noid_inexact_it5)
echo "$(date -Iseconds) campaign4b finished" >> $LOG
