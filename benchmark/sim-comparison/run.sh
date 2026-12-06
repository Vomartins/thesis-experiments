#!/bin/bash
set -u

ID=$(date +%m%d%H%M%S)

SRC_DIR=/home/vinicius/Dev/opm-syssolver
OPM_DIR=${SRC_DIR}/opm-simulators
BENCH_DIR=${SRC_DIR}/benchmark/sim-comparison
DECK=${HOME}/Dev/opm-tests/norne/NORNE_ATW2013_2B_MSW.DATA
DBG_FILE="${DECK%.DATA}.DBG"

PROP_DIR=${BENCH_DIR}/properties
DATA_DIR=${BENCH_DIR}/data
IMG_DIR=${BENCH_DIR}/images

mkdir -p "${DATA_DIR}" "${IMG_DIR}"

# Collect all solver JSON files from properties/
SOLVER_JSONS=("${PROP_DIR}"/*.json)
if [ ${#SOLVER_JSONS[@]} -eq 0 ]; then
  echo "ERROR: no JSON files found in ${PROP_DIR}"
  exit 1
fi

echo "=== sim-comparison run ${ID} ==="
echo "Deck   : ${DECK}"
echo "Solvers: ${#SOLVER_JSONS[@]} configurations"
echo

DBG_FILES=()

for SOLVER_JSON in "${SOLVER_JSONS[@]}"; do
  SOLVER_NAME=$(basename "${SOLVER_JSON}" .json)
  LOG=${DATA_DIR}/${ID}_${SOLVER_NAME}.log
  DBG_COPY=${DATA_DIR}/${ID}_${SOLVER_NAME}.DBG

  echo "--- Running ${SOLVER_NAME} ---"

  {
    echo "==================== RUN METADATA ===================="
    echo "run id        : ${ID}"
    echo "timestamp     : $(date -Is)"
    echo "solver config : ${SOLVER_NAME}"
    echo "deck          : ${DECK}"
    echo "linear solver : ${SOLVER_JSON}"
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
    echo "(linear solver JSON definition printed by flow below)"

  } > "${LOG}"

  "${OPM_DIR}/build/bin/flow_blackoil" \
    "${DECK}" \
    --linear-solver="${SOLVER_JSON}" \
    >> "${LOG}" 2>&1

  RC=$?
  if [ ${RC} -ne 0 ]; then
    echo "  WARNING: flow exited with code ${RC} for ${SOLVER_NAME}"
  fi

  # Copy the DBG file (overwritten each run by flow in the deck directory)
  if [ -f "${DBG_FILE}" ]; then
    cp "${DBG_FILE}" "${DBG_COPY}"
    DBG_FILES+=("${DBG_COPY}")
    echo "  Saved log -> ${LOG}"
    echo "  Saved DBG -> ${DBG_COPY}"
  else
    echo "  WARNING: DBG file not found at ${DBG_FILE}"
  fi

  echo
done

# Run comparison if we have at least 2 DBG files
if [ ${#DBG_FILES[@]} -ge 5 ]; then
  echo "=== Running comparison ==="

  python3 "${BENCH_DIR}/compare_dbg.py" "${ID}"

  echo
  echo "Figures saved to ${IMG_DIR}/${ID}"
else
  echo "WARNING: fewer than 2 DBG files collected, skipping comparison."
fi

echo "=== Done ==="
