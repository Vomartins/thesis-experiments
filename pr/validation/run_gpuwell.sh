#!/bin/bash
# GPU well solve (branch pr/gpu-system-well-solve): host UMFPACK well solve
# versus device block-ILU0 well solve, GMRES(40), Hypre coarse solver, GPU.
# Logs: out_gpuwell/<model>_<variant>/log.txt
# VARIANTS selects a subset of umfpack p2io loop3 cr.
HERE=$(cd "$(dirname "$0")" && pwd)
FLOW=${FLOW:-/home/vinicius/Dev/opm-syssolver/pr/opm-simulators-gpuwell/build/bin/flow_blackoil}
TESTS=${TESTS:-$HOME/Dev/opm-tests}
OUT=${OUT:-$HERE/out_gpuwell}
export LD_LIBRARY_PATH=/home/vinicius/Dev/opm-syssolver/install/hypre-w32-nounified/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}

declare -A DECK=(
    [msw1]=$TESTS/sector01/SECTOR01_MSW1.DATA
    [norne]=$TESTS/norne/NORNE_ATW2013.DATA
    [x20]=$TESTS/sector01x20/SECTOR01X20_MSW2.DATA
)
declare -A JSONS=(
    [umfpack]=$HERE/syscpr_hypre_gmres40.json
    [p2io]=$HERE/syscpr_hypre_gpuwell_p2io_gmres40.json
    [loop3]=$HERE/syscpr_hypre_gpuwell_loop3_gmres40.json
    [cr]=$HERE/syscpr_hypre_gpuwell_cr_gmres40.json
)

models=("$@")
[ ${#models[@]} -eq 0 ] && models=(msw1 norne x20)
for m in "${models[@]}"; do
    for v in ${VARIANTS:-umfpack p2io loop3 cr}; do
        o=$OUT/${m}_$v
        mkdir -p "$o"
        echo ">> $m $v"
        { time "$FLOW" "${DECK[$m]}" --linear-solver="${JSONS[$v]}" --linear-solver-accelerator=gpu \
              --matrix-add-well-contributions=false --enable-ecl-output=false \
              --threads-per-process=1 --output-dir="$o" ; } > "$o/log.txt" 2>&1
        echo "   exit $?"
    done
done

printf "\n%-16s %6s %8s %8s %10s %8s\n" run steps newton linear lin.solve ms/it
for log in "$OUT"/*/log.txt; do
    name=$(basename "$(dirname "$log")")
    ts=$(grep -oP 'Number of timesteps:\s+\K[0-9]+' "$log")
    nw=$(grep -oP 'Overall Newton Iterations:\s+\K[0-9]+' "$log")
    li=$(grep -oP 'Overall Linear Iterations:\s+\K[0-9]+' "$log")
    ls=$(grep -oP 'Linear solve time:\s+\K[0-9.]+' "$log")
    msit=$( [ -n "$li" ] && [ "$li" -gt 0 ] && echo "scale=2; 1000*$ls/$li" | bc )
    printf "%-16s %6s %8s %8s %10s %8s\n" "$name" "$ts" "$nw" "$li" "$ls" "$msit"
done
