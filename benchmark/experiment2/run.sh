#!/bin/bash
set -u

ID=$(date +%m%d%H%M%S)
HARDWARE_TYPE=${1}

SRC_DIR=/home/vinicius/Dev/opm-syssolver
OPM_DIR=${SRC_DIR}/opm-simulators
BENCH_DIR=${SRC_DIR}/benchmark/experiment2
DECK=${HOME}/Dev/opm-tests/msw/MSW-3D.DATA
SOLVER_JSON=${2:-}
if [ -n "${SOLVER_JSON}" ]; then
    LOG=${BENCH_DIR}/logs/${ID}_${HARDWARE_TYPE}_custom.log
else
    LOG=${BENCH_DIR}/logs/${ID}_${HARDWARE_TYPE}_default.log
fi

{
  echo "==================== RUN METADATA ===================="
  echo "run id        : ${ID}"
  echo "timestamp     : $(date -Is)"
  echo "hardware      : ${HARDWARE_TYPE}"
  echo "deck          : ${DECK}"
  echo "linear solver : ${SOLVER_JSON:-<opm default>}"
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
  if [ ! -n "${SOLVER_JSON}" ]; then
    # Append linear solver config from .DBG file (generated next to the deck)
    DBG_FILE="${DECK%.DATA}.DBG"
    if [ -f "${DBG_FILE}" ]; then
      {
        echo
        echo "============= LINEAR SOLVER CONFIG (from .DBG) ============="
        sed -n '/Property tree for linear solvers/,/^}/p' "${DBG_FILE}"
      } >> "${LOG}"
    fi
  fi
  if [ -n "${SOLVER_JSON}" ]; then
    echo "=============== ${SOLVER_JSON} ==============="
    cat "${SOLVER_JSON}"
    echo
  fi


} > "${LOG}"

SOLVER_ARGS=()
if [ -n "${SOLVER_JSON}" ]; then
  SOLVER_ARGS+=(--linear-solver="${SOLVER_JSON}")
  SOLVER_ARGS+=(--linear-solver-accelerator="${HARDWARE_TYPE}")
fi

"${OPM_DIR}/build/bin/flow_blackoil" \
  "${DECK}" \
  ${SOLVER_ARGS[@]+"${SOLVER_ARGS[@]}"} \
  >> "${LOG}" 2>&1
