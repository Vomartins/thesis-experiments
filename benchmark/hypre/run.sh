#!/bin/bash
# Run every system_cpr + Hypre config in this directory on one deck.
# The accelerator is taken from the file name (syscpr_hypre_<cpu|gpu>_*.json).
# Usage: ./run.sh [filter]   e.g. ./run.sh cpu   or   ./run.sh ilu0_10
# DECK=<file> picks another deck, FLOW=<binary> another flow build.
# HYPRE_LIB=<dir> picks the libHYPRE flow loads (default: the wave32 build without
# unified memory, which is slow on this GPU since XNACK is off;
# HYPRE_LIB= uses flow's own, /opt/hypre, whose GPU backend is broken on gfx1100).
# Everything goes to results/<id>_<model>/:
#   <config>/log.txt       metadata + full flow stdout/stderr + timing
#   <config>/<config>.json the solver config used
#   <config>/*.PRT *.DBG *.INFOSTEP *.INFOITER, ECL output (SMSPEC/UNSMRY/UNRST/...)
#   summary.txt            iteration/timing table of all configs
set -u

ID=$(date +%m%d%H%M%S)

SRC_DIR=/home/vinicius/Dev/opm-syssolver/pr
BENCH_DIR=$(cd "$(dirname "$0")" && pwd)
FLOW=${FLOW:-${SRC_DIR}/opm-simulators/build/bin/flow_blackoil}
DECK=${DECK:-${HOME}/Dev/opm-tests/sector01/SECTOR01_MSW1.DATA}
MODEL=$(basename "${DECK}" .DATA)
HYPRE_LIB=${HYPRE_LIB-/home/vinicius/Dev/opm-syssolver/install/hypre-w32-nounified/lib}
[ -n "${HYPRE_LIB}" ] && export LD_LIBRARY_PATH=${HYPRE_LIB}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}
HYPRE_SO=$(ldd "${FLOW}" | grep -oP 'libHYPRE\S* => \K\S+')
RESULTS_DIR=${BENCH_DIR}/results/${ID}_${MODEL}
FILTER=${1:-}

COMMON=(--matrix-add-well-contributions=false
        --threads-per-process=1
        --output-extra-convergence-info=steps,iterations,performance)

SOLVER_JSONS=()
for f in "${BENCH_DIR}"/syscpr_hypre_*.json; do
  [[ -z "${FILTER}" || "$(basename "${f}")" == *"${FILTER}"* ]] && SOLVER_JSONS+=("${f}")
done
if [ ${#SOLVER_JSONS[@]} -eq 0 ]; then
  echo "ERROR: no JSON files matching '${FILTER}' in ${BENCH_DIR}"
  exit 1
fi

echo "=== hypre run ${ID} ==="
echo "Deck   : ${DECK}"
echo "Flow   : ${FLOW}"
echo "Hypre  : ${HYPRE_SO}"
echo "Solvers: ${#SOLVER_JSONS[@]} configurations"
echo "Results: ${RESULTS_DIR}"
echo

RUN_DIRS=()

for SOLVER_JSON in "${SOLVER_JSONS[@]}"; do
  SOLVER_NAME=$(basename "${SOLVER_JSON}" .json)
  ACC=$(echo "${SOLVER_NAME}" | grep -oP '^syscpr_hypre_\K(cpu|gpu)')
  OUT=${RESULTS_DIR}/${SOLVER_NAME}
  LOG=${OUT}/log.txt
  mkdir -p "${OUT}"
  RUN_DIRS+=("${OUT}")
  cp "${SOLVER_JSON}" "${OUT}/"

  echo "--- Running ${SOLVER_NAME} (${ACC}) ---"

  {
    echo "==================== RUN METADATA ===================="
    echo "run id        : ${ID}"
    echo "timestamp     : $(date -Is)"
    echo "solver config : ${SOLVER_NAME}"
    echo "accelerator   : ${ACC}"
    echo "deck          : ${DECK}"
    echo "linear solver : ${SOLVER_JSON}"
    echo "flow          : ${FLOW}"
    echo "hypre library : ${HYPRE_SO}"
    echo "flow options  : ${COMMON[*]} --linear-solver-accelerator=${ACC}"
    echo
    echo "-------------------- repositories --------------------"
    for repo in opm-common opm-grid opm-simulators; do
      d=${SRC_DIR}/${repo}
      sha=$(git -C "${d}" rev-parse --short HEAD)
      [ -n "$(git -C "${d}" status --porcelain | head -c1)" ] && sha="${sha}-dirty"
      printf '%-15s: %s @ %s\n' "${repo}" \
        "$(git -C "${d}" rev-parse --abbrev-ref HEAD)" "${sha}"
    done
    echo
    echo "=============== ${SOLVER_JSON} ==============="
    cat "${SOLVER_JSON}"
    echo
    echo
    echo "================= SIMULATOR OUTPUT ================="
  } > "${LOG}"

  { time "${FLOW}" \
      "${DECK}" \
      --linear-solver="${SOLVER_JSON}" \
      --linear-solver-accelerator="${ACC}" \
      "${COMMON[@]}" \
      --output-dir="${OUT}" ; } >> "${LOG}" 2>&1

  RC=$?
  echo "exit code     : ${RC}" >> "${LOG}"
  if [ ${RC} -ne 0 ]; then
    echo "  WARNING: flow exited with code ${RC} for ${SOLVER_NAME}"
  fi
  echo "  Saved -> ${OUT}"
  echo
done

{
echo "run id: ${ID}   deck: ${DECK}"
echo
printf "%-42s %8s %8s %10s %10s\n" run newton linear "lin.solve" wall
for d in "${RUN_DIRS[@]}"; do
  log=${d}/log.txt
  name=${d#"${RESULTS_DIR}/syscpr_hypre_"}
  newton=$(grep -oP 'Overall Newton Iterations:\s+\K[0-9]+' "${log}")
  linear=$(grep -oP 'Overall Linear Iterations:\s+\K[0-9]+' "${log}")
  lst=$(grep -oP 'Linear solve time:\s+\K[0-9.]+' "${log}")
  wall=$(grep -oP '^real\s+\K\S+' "${log}")
  printf "%-42s %8s %8s %10s %10s\n" "${name}" "${newton:-FAIL}" "${linear:--}" "${lst:--}" "${wall:--}"
done
} | tee "${RESULTS_DIR}/summary.txt"

echo "=== Done ==="
