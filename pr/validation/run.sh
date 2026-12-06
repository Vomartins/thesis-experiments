#!/bin/bash
# Reproduce the GPU system solver validation runs (CPU vs GPU, same JSON).
# Usage: ./run.sh [case...]   cases: spe1 nowells shutall norne msw1 hypre  (default: all but hypre)
# Logs: out/<case>_<cpu|gpu>/log.txt, summary printed at the end.
# JSON=<file> picks another solver config, OUT=<dir> another output directory, e.g.
#   JSON=$PWD/syscpr_nohypre_stage0.json OUT=$PWD/out_stage0 ./run.sh spe1

HERE=$(cd "$(dirname "$0")" && pwd)
FLOW=${FLOW:-/home/vinicius/Dev/opm-syssolver/pr/opm-simulators/build/bin/flow_blackoil}
TESTS=${TESTS:-$HOME/Dev/opm-tests}
JSON=${JSON:-$HERE/syscpr_nohypre.json}
OUT=${OUT:-$HERE/out}

declare -A DECK=(
    [spe1]=$TESTS/spe1/SPE1CASE1.DATA
    [nowells]=$TESTS/spe1/SPE1CASE2_NOWELLS.DATA
    [shutall]=$HERE/SPE1_SHUTALL.DATA
    [norne]=$TESTS/norne/NORNE_ATW2013.DATA
    [msw1]=$TESTS/sector01/SECTOR01_MSW1.DATA
)

COMMON=(--matrix-add-well-contributions=false
        --enable-ecl-output=false
        --threads-per-process=1)

run() {  # run <name> <deck> <linear-solver> <accelerator>
    local o=$OUT/$1_$4
    mkdir -p "$o"
    echo ">> $1 on $4"
    { time "$FLOW" "$2" --linear-solver="$3" --linear-solver-accelerator="$4" \
          "${COMMON[@]}" --output-dir="$o" ; } > "$o/log.txt" 2>&1
    echo "   exit $?"
}

cases=("$@")
[ ${#cases[@]} -eq 0 ] && cases=(spe1 nowells shutall norne)

for c in "${cases[@]}"; do
    if [ "$c" = hypre ]; then
        # Default GPU system_cpr config (Hypre coarse solver) and upstream's
        # plain GPU CPR: both abort in HYPRE_BoomerAMGSolve on this machine.
        run hypre_syscpr "${DECK[spe1]}" system_cpr gpu
        OLD=("${COMMON[@]}"); COMMON=(--matrix-add-well-contributions=true --enable-ecl-output=false --threads-per-process=1)
        run hypre_cpr "${DECK[spe1]}" cpr_trueimpes gpu
        COMMON=("${OLD[@]}")
        continue
    fi
    for acc in cpu gpu; do
        run "$c" "${DECK[$c]}" "$JSON" "$acc"
    done
done

echo
printf "%-22s %8s %8s %10s %10s\n" run newton linear "lin.solve" wall
for log in "$OUT"/*/log.txt; do
    name=$(basename "$(dirname "$log")")
    newton=$(grep -oP 'Overall Newton Iterations:\s+\K[0-9]+' "$log")
    linear=$(grep -oP 'Overall Linear Iterations:\s+\K[0-9]+' "$log")
    lst=$(grep -oP 'Linear solve time:\s+\K[0-9.]+' "$log")
    wall=$(grep -oP '^real\s+\K\S+' "$log")
    printf "%-22s %8s %8s %10s %10s\n" "$name" "${newton:-FAIL}" "${linear:--}" "${lst:--}" "${wall:--}"
done
