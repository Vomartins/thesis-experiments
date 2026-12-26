#!/bin/bash

cd src

# Set ROCm environment
export ROCM_PATH=/opt/rocm-7.1.1
export PATH=$ROCM_PATH/bin:$PATH
export HIP_PATH=$ROCM_PATH

# Configure using autotools (the only path that supports HIP in v2.32.0)
cd ~/hypre-w32/src
./configure \
    --prefix=/home/vinicius/Dev/opm-syssolver/install/hypre-w32-nounified \
    --with-hip \
    --with-gpu-arch="gfx1100" \
    --with-MPI \
    --with-MPI-include="/usr/lib/x86_64-linux-gnu/openmpi/include" \
    --with-MPI-lib-dirs="/usr/lib/x86_64-linux-gnu/openmpi/lib" \
    --with-MPI-libs="mpi" \
    --with-openmp \
    --with-blas-lib-dirs="/usr/lib/x86_64-linux-gnu/openblas-pthread" \
    --with-blas-libs="openblas" \
    --with-lapack-lib-dirs="/usr/lib/x86_64-linux-gnu/openblas-pthread" \
    --with-lapack-libs="openblas" \
    --enable-rocsparse \
    --enable-rocrand \
    --enable-shared \
    CC=/opt/rocm-7.1.1/bin/hipcc \
    CXX=/opt/rocm-7.1.1/bin/hipcc \
    CFLAGS="-I/usr/lib/x86_64-linux-gnu/openmpi/include" \
    CXXFLAGS="-I/usr/lib/x86_64-linux-gnu/openmpi/include -std=c++17" \
    HIPFLAGS="-std=c++17" \
    HIPCXXFLAGS="-std=c++17" \
    2>&1 | tee configure.log


# configure does not add the OpenMP runtime to the HIP link line (the /opt/hypre
# build had this edited in by hand); without it libHYPRE.so fails to link.
sed -i 's|^\(HYPRE_HIP_LIBS *=.*-lrocrand\)$|\1 -fopenmp=libomp|' config/Makefile.config

# gfx1100 (RDNA3) runs wave32: make HYPRE_WARP_SIZE 32 (see utilities/device_utils.h).
# Set in HYPRE_config.h so host code, device code and users of the installed
# headers all agree on the warp size.
grep -q HYPRE_HIP_WAVE32 HYPRE_config.h || echo '#define HYPRE_HIP_WAVE32 1' >> HYPRE_config.h
