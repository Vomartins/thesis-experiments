#!/bin/bash
# Time the UMFPACK calls of matched classic CPRW and System-CPRW runs: the well-block solves and
# factorizations, split by call site (linear solver or well model), and the AMG coarsest-level
# solve. Runs one at a time with the default binding, like the timing runs of campaign3.sh.
#
#   ./well_solve_profile.sh            all cases
#   ./well_solve_profile.sh fish ...   only the named cases (fish, smsw, bhp)
#   KEEP=1 ./well_solve_profile.sh     run only the profiles that are missing
#
# Output: out_umfprof_<case>_<config>/ (flow output, run.log, umfprof.txt) and
# results/tables/W_WELL_SOLVES.txt (summary by well_solve_profile.py).
set -u
cd "$(dirname "$(readlink -f "$0")")"
export FLOW=${FLOW:-/home/ahmed/Documents/Projects/opm/build-mpi/opm-simulators/bin/flow}
X=../msw-models/sector01x20
SO=$PWD/tools/umfprof.so
[ "$SO" -nt tools/umfprof.c ] || gcc -O2 -Wall -shared -fPIC -o "$SO" tools/umfprof.c -ldl || exit 1

declare -A DECK=([fish]=SECTOR01_ML8_S2.DATA [smsw]=$X/SECTOR01X20_MSW2.DATA [bhp]=SECTOR01X20_ML8_BHP_1M.DATA)
declare -A CFGS=([fish]="cprw cprw_contract_d_noid system_cprw_noid" [smsw]="cprw cprw_contract_d system_cprw"
                 [bhp]="cprw cprw_contract_d_noid system_cprw_noid")
CASES=("$@"); [ ${#CASES[@]} -gt 0 ] || CASES=(fish smsw bhp)

dirs=()
for c in "${CASES[@]}"; do
    [ -n "${DECK[$c]:-}" ] || { echo "unknown case $c (fish, smsw, bhp)"; exit 1; }
    for cfg in ${CFGS[$c]}; do
        out=out_umfprof_${c}_$cfg
        # KEEP=1: reuse a finished profile of the same binary instead of running it again
        if [ -n "${KEEP:-}" ] && [ -s "$out/umfprof.txt" ]; then dirs+=("$out"); continue; fi
        rm -rf "$out"; mkdir -p "$out"
        echo "$(date -Iseconds) $out"
        OMP_NUM_THREADS=1 mpirun -np 1 -x OMP_NUM_THREADS -x LD_PRELOAD="$SO" -x UMFPROF_OUT="$PWD/$out/umfprof.txt" \
            "$FLOW" "${DECK[$c]}" --output-dir="$out" --linear-solver=configs/paper/$cfg.json \
            --threads-per-process=1 > "$out/run.log" 2>&1 || echo "  rc=$? (see $out/run.log)"
        dirs+=("$out")
    done
done
mkdir -p results/tables
python3 well_solve_profile.py "${dirs[@]}" | tee results/tables/W_WELL_SOLVES.txt
echo "flow $FLOW sha256 $(sha256sum "$FLOW" | cut -c1-64)" >> results/tables/W_WELL_SOLVES.txt
