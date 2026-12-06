#!/bin/bash
# Merged vs per-well well solve (per_well_solve) on one backend.
# Usage: ACC=cpu|gpu ./run_perwell.sh [case...]   cases: spe1 nowells shutall msw1 norne
# Runs every case with three well solvers (umfpack, loopsolver+ilu0,
# preconditioner2inverseoperator+ilu0), each merged and per well, JOBS at a time.
# Logs: out_perwell_<acc>/<case>_<config>/log.txt, summary printed at the end.

HERE=$(cd "$(dirname "$0")" && pwd)
FLOW=${FLOW:-/home/vinicius/Dev/opm-syssolver/pr/opm-simulators/build/bin/flow_blackoil}
TESTS=${TESTS:-$HOME/Dev/opm-tests}
ACC=${ACC:-cpu}
JOBS=${JOBS:-6}
OUT=${OUT:-$HERE/out_perwell_$ACC}

declare -A DECK=(
    [spe1]=$TESTS/spe1/SPE1CASE1.DATA
    [nowells]=$TESTS/spe1/SPE1CASE2_NOWELLS.DATA
    [shutall]=$HERE/SPE1_SHUTALL.DATA
    [norne]=$TESTS/norne/NORNE_ATW2013.DATA
    [msw1]=$TESTS/sector01/SECTOR01_MSW1.DATA
)
CONFIGS=(syscpr_nohypre syscpr_nohypre_perwell
         syscpr_nohypre_wellilu0 syscpr_nohypre_wellilu0_perwell
         syscpr_nohypre_wellp2ilu0 syscpr_nohypre_wellp2ilu0_perwell)

cases=("$@")
[ ${#cases[@]} -eq 0 ] && cases=(spe1 nowells shutall msw1 norne)

for c in "${cases[@]}"; do
    for cfg in "${CONFIGS[@]}"; do
        echo "$c $cfg"
    done
done | xargs -P "$JOBS" -L 1 bash -c '
    o='"$OUT"'/$0_$1; mkdir -p "$o"
    declare -A DECK=('"$(for k in "${!DECK[@]}"; do printf '[%s]=%q ' "$k" "${DECK[$k]}"; done)"')
    { time '"$FLOW"' "${DECK[$0]}" --linear-solver='"$HERE"'/$1.json \
          --linear-solver-accelerator='"$ACC"' --matrix-add-well-contributions=false \
          --enable-ecl-output=false --threads-per-process=1 --output-dir="$o" ; } > "$o/log.txt" 2>&1
    echo ">> $0 $1 exit $?"'

echo
printf "%-48s %8s %8s %10s %10s\n" run newton linear "lin.solve" wall
for log in "$OUT"/*/log.txt; do
    name=$(basename "$(dirname "$log")")
    newton=$(grep -oP 'Overall Newton Iterations:\s+\K[0-9]+' "$log")
    linear=$(grep -oP 'Overall Linear Iterations:\s+\K[0-9]+' "$log")
    lst=$(grep -oP 'Linear solve time:\s+\K[0-9.]+' "$log")
    wall=$(grep -oP '^real\s+\K\S+' "$log")
    printf "%-48s %8s %8s %10s %10s\n" "$name" "$newton" "$linear" "$lst" "$wall"
done
