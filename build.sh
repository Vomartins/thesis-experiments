#!/bin/bash
# Build the experiment stack (opm-common -> opm-grid -> opm-simulators).
#
# Usage: ./build.sh [-j N] [-t TYPE] [-c] [-s SIM_DIR] [-T "TARGETS"] [MODULE...]
#   -j N        parallel jobs (default: nproc)
#   -t TYPE     CMAKE_BUILD_TYPE: Release (default), RelWithDebInfo, Debug
#   -c          clean build (remove the build directory first)
#   -s SIM_DIR  opm-simulators tree to build (default: ./opm-simulators), e.g.
#               pr/opm-simulators-gpuwell; it always uses the root opm-common
#               and opm-grid builds
#   -T TARGETS  extra opm-simulators targets, e.g. "test_GpuSystemTypes";
#               turns BUILD_TESTING on
#   MODULE...   subset of: opm-common opm-grid opm-simulators (default: all)
#
# opm-common/opm-grid build with g++ (hipcc rejects x86-only flags such as
# -fcf-protection from the system CMake config); opm-simulators builds with
# hipcc for gfx1100 and links the wave32, non-unified-memory Hypre in
# install/hypre-w32-nounified (/opt/hypre's GPU AMG is broken on gfx1100).
set -eu

ROOT=$(cd "$(dirname "$0")" && pwd)
JOBS=$(nproc)
TYPE=Release
CLEAN=0
SIM_DIR=${ROOT}/opm-simulators
TARGETS=""
HYPRE_DIR=${ROOT}/install/hypre-w32-nounified
GPU_ARCH=gfx1100

while getopts "j:t:cs:T:h" opt; do
    case ${opt} in
        j) JOBS=${OPTARG} ;;
        t) TYPE=${OPTARG} ;;
        c) CLEAN=1 ;;
        s) SIM_DIR=$(cd "${OPTARG}" && pwd) ;;
        T) TARGETS=${OPTARG} ;;
        *) sed -n '2,15p' "$0"; exit 1 ;;
    esac
done
shift $((OPTIND - 1))
modules=("$@")
[ ${#modules[@]} -eq 0 ] && modules=(opm-common opm-grid opm-simulators)

if [ -d /opt/rocm/bin ] && [[ ":$PATH:" != *":/opt/rocm/bin:"* ]]; then
    export PATH="${PATH}:/opt/rocm/bin"
fi
export CMAKE_PREFIX_PATH="/opt/rocm"

for module in "${modules[@]}"; do
    case ${module} in
        opm-simulators) src=${SIM_DIR} ;;
        opm-common|opm-grid) src=${ROOT}/${module} ;;
        *) echo "unknown module: ${module}"; exit 1 ;;
    esac
    echo "=== === === Building ${module} (${TYPE}) in ${src} === === ==="
    [ ${CLEAN} -eq 1 ] && rm -rf "${src}/build"
    mkdir -p "${src}/build"
    cd "${src}/build"

    if [ "${module}" = opm-simulators ]; then
        testing=OFF
        [ -n "${TARGETS}" ] && testing=ON
        # Full path: the cache stores the resolved path, and a bare "hipcc"
        # counts as a compiler change, which wipes the cache and drops the
        # other -D options (CONVERT_CUDA_TO_HIP falls back to OFF).
        cmake -DCMAKE_CXX_COMPILER="$(command -v hipcc)" \
              -DCMAKE_BUILD_TYPE="${TYPE}" \
              -DCONVERT_CUDA_TO_HIP=ON \
              -DCMAKE_HIP_ARCHITECTURES=${GPU_ARCH} \
              -DBUILD_TESTING=${testing} \
              -DUSE_HYPRE=ON \
              -DHYPRE_DIR="${HYPRE_DIR}" \
              -DHYPRE_INCLUDE_DIRS="${HYPRE_DIR}/include" \
              -DHYPRE_LIBRARY="${HYPRE_DIR}/lib/libHYPRE.so" \
              -Dopm-common_DIR="${ROOT}/opm-common/build" \
              -Dopm-grid_DIR="${ROOT}/opm-grid/build" \
              ..
        # shellcheck disable=SC2086
        make -j "${JOBS}" flow_blackoil ${TARGETS}
    else
        deps=()
        [ "${module}" = opm-grid ] && deps=(-Dopm-common_DIR="${ROOT}/opm-common/build")
        cmake -DCMAKE_BUILD_TYPE="${TYPE}" \
              -DBUILD_TESTING=OFF \
              ${deps[@]+"${deps[@]}"} \
              ..
        make -j "${JOBS}"
    fi
    cd "${ROOT}"
done
