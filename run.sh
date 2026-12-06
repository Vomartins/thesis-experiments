#!/bin/bash

ID=$(date +%m%d%H%M%S)

HARDWARE_TYPE=${1} # {cpu/gpu}
SOLVER_TYPE=${2} # {hypre/no_hypre}
LOG_NAME=${3} # {baseline/op1/op2/..} not checked, use only for output files
MODEL_DIR=${4} # {norne/spe1/sector01/..} not directly checked, but only runs if dir's available in opm-tests
MODEL_NAME=${5} # {NORNE_ATW2013/NORNE_ATW2013_2A_MSW/SPE1CASE1/SECTOR01_MSW1/..} not directly checked, but only runs if deck's available in opm-tests


DECK=${MODEL_DIR}/${MODEL_NAME}.DATA

if [ $HARDWARE_TYPE = "cpu" ]; then
    if [ $SOLVER_TYPE = "hypre" ]; then
        /home/vinicius/Dev/opm-syssolver/opm-simulators/build/bin/flow_blackoil \
            /home/vinicius/Dev/opm-tests/${DECK} \
            --linear-solver-accelerator=cpu \
            --linear-solver=/home/vinicius/Dev/opm-syssolver/benchmark/experiment1/properties/cpu_systemsolver_hypre.json \
            --output-dir=/home/vinicius/Dev/opm-syssolver/benchmark/output/cpu \
            > /home/vinicius/Dev/opm-syssolver/benchmark/logs/${ID}_cpu_${MODEL_NAME}_${LOG_NAME}_hypre.log 2>&1
    else
        /home/vinicius/Dev/opm-syssolver/opm-simulators/build/bin/flow_blackoil \
            /home/vinicius/Dev/opm-tests/${DECK} \
            --linear-solver-accelerator=cpu \
            --linear-solver=/home/vinicius/Dev/opm-syssolver/benchmark/experiment1/properties/cpu_systemsolver_no_hypre.json \
            --output-dir=/home/vinicius/Dev/opm-syssolver/benchmark/output/cpu \
            > /home/vinicius/Dev/opm-syssolver/benchmark/logs/${ID}_cpu_${MODEL_NAME}_${LOG_NAME}_no_hypre.log 2>&1
    fi
elif [ $HARDWARE_TYPE = "gpu" ]; then
    if [ $SOLVER_TYPE = "hypre" ]; then
        /home/vinicius/Dev/opm-syssolver/opm-simulators/build/bin/flow_blackoil \
            /home/vinicius/Dev/opm-tests/${DECK} \
            --linear-solver-accelerator=gpu \
            --linear-solver=/home/vinicius/Dev/opm-syssolver/benchmark/experiment1/properties/gpu_systemsolver_hypre_cpu.json \
            --output-dir=/home/vinicius/Dev/opm-syssolver/benchmark/output/gpu \
            > /home/vinicius/Dev/opm-syssolver/benchmark/logs/${ID}_gpu_${MODEL_NAME}_${LOG_NAME}_hypre.log 2>&1
    else
        /home/vinicius/Dev/opm-syssolver/opm-simulators/build/bin/flow_blackoil \
            /home/vinicius/Dev/opm-tests/${DECK} \
            --linear-solver-accelerator=gpu \
            --linear-solver=/home/vinicius/Dev/opm-syssolver/benchmark/experiment1/properties/gpu_systemsolver_no_hypre.json \
            --output-dir=/home/vinicius/Dev/opm-syssolver/benchmark/output/gpu \
            > /home/vinicius/Dev/opm-syssolver/benchmark/logs/${ID}_gpu_${MODEL_NAME}_${LOG_NAME}_no_hypre.log 2>&1
    fi
else
    echo "invalid Hardware type"
fi
