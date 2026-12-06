#!/bin/bash

# INSTALL_DIR="$(pwd)/install"
# mkdir -p "$INSTALL_DIR"

#export CMAKE_PREFIX_PATH="$INSTALL_DIR:$CMAKE_PREFIX_PATH"

NUM_PROCESS=${1}

GPU_ARCH="gfx1100"

if [ -d "/opt/rocm/bin" ] && [[ ":$PATH:" != *":/opt/rocm/bin:"* ]]; then
    export PATH="${PATH}:/opt/rocm/bin"
fi
export CMAKE_PREFIX_PATH="/opt/rocm;/opt/hypre"

declare -a modules=(opm-common opm-grid opm-simulators)

for repo in "${modules[@]}";
do
	echo "=== === === Building module: $repo === === ==="
	rm -rf $repo/build
	mkdir -p $repo/build
	cd $repo/build

	# cmake -DOpenMP_CXX_FLAGS=-fopenmp -DOpenMP_C_FLAGS=-fopenmp -DOpenMP_CXX_LIB_NAMES=omp -DOpenMP_C_LIB_NAMES=omp ..
	# cmake -DCMAKE_BUILD_TYPE=Release \
 #          -DUSE_OPENMP=ON \
 #          ..

	# if [  $repo = "opm-simulators" ]; then
	# 	make -j ${NUM_PROCESS} flow_blackoil
	# else
	# 	make -j ${NUM_PROCESS}
	# fi

	if [ $repo = "opm-simulators" ]; then
        cmake -DCMAKE_CXX_COMPILER=hipcc \
                    -DCMAKE_BUILD_TYPE=Release \
                    -DCONVERT_CUDA_TO_HIP=ON \
                    -DCMAKE_HIP_ARCHITECTURES=gfx1100 \
                    -DBUILD_TESTING=OFF \
                    -DUSE_HYPRE=ON \
                    -DHYPRE_DIR=/opt/hypre \
                    -DHYPRE_INCLUDE_DIRS=/opt/hypre/include \
                    -DHYPRE_LIBRARY=/opt/hypre/lib/libHYPRE.so \
                    ..
        make -j $NUM_PROCESS flow_blackoil
    else
        # opm-common and opm-grid have no GPU code; build with the default host
        # compiler (g++) to avoid hipcc/clang rejecting x86-only flags such as
        # -fcf-protection that the system CMake config injects.
        cmake -DCMAKE_BUILD_TYPE=Release \
                    -DBUILD_TESTING=OFF \
                    ..
        make -j $NUM_PROCESS
    fi

	cd ../..
done
