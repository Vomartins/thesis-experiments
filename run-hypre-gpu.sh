#!/bin/bash

ID=$(date +%m%d%H%M%S)

LOG_NAME=${1} # {baseline/op1/op2/..} not checked, use only for output files
MODEL_DIR=${2} # {norne/spe1/sector01/..} not directly checked, but only runs if dir's available in opm-tests
MODEL_NAME=${3} # {NORNE_ATW2013/NORNE_ATW2013_2A_MSW/SPE1CASE1/SECTOR01_MSW1/..} not directly checked, but only runs if deck's available in opm-tests

DECK=${MODEL_DIR}/${MODEL_NAME}.DATA

/home/vinicius/Dev/opm-syssolver/opm-simulators/build/bin/flow_blackoil \
    /home/vinicius/Dev/opm-tests/${DECK} \
    --use-system-solver=true \
    --linear-solver-accelerator=gpu \
    --linear-solver=/home/vinicius/Dev/opm-syssolver/benchmark/properties/gpu_systemsolver_hypre_gpu.json \
    --output-dir=/home/vinicius/Dev/opm-syssolver/benchmark/output/gpu \
    2>&1 | tee /home/vinicius/Dev/opm-syssolver/benchmark/logs/${ID}_gpu_${MODEL_NAME}_${LOG_NAME}_hypre.log
