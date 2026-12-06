#!/bin/bash

MODEL=${1}
LOC=${2}
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

BASE_DIR="/home/vinicius/Dev/opm-syssolver"

for solver in bicgstab flexgmres gmres;
do
    jq --arg solver "${solver}" '.solver = $solver' base_default_properties.json > properties/default_${solver}.json

    for well_solver in umfpack dilu ilu0;
    do
        if [ "${well_solver}" == "umfpack" ]; then
            jq --arg solver "${solver}" --arg well_solver "${well_solver}" '.solver = $solver | .preconditioner.well_solver.solver = $well_solver | .preconditioner.well_solver.preconditioner.type = "paroverilu0" | .preconditioner.well_solver.preconditioner.relaxation = 1' base_properties.json > properties/systemsolver_${solver}_${well_solver}.json
        else
            jq --arg solver "${solver}" --arg well_solver "${well_solver}" '.solver = $solver | .preconditioner.well_solver.preconditioner.type = $well_solver' base_properties.json > properties/systemsolver_${solver}_${well_solver}.json
        fi

        echo "Running ${MODEL} with solver ${solver} and well solver ${well_solver}"
        ${BASE_DIR}/opm-simulators/build/bin/flow_blackoil ~/Dev/opm-tests/${LOC}/${MODEL}.DATA --linear-solver=${BASE_DIR}/benchmark/experiment1/properties/systemsolver_${solver}_${well_solver}.json > logs/${TIMESTAMP}_${MODEL}_${solver}_${well_solver}.log 2>&1

    done
    echo "Running ${MODEL} with OPM Default and solver ${solver}"
    ${BASE_DIR}/opm-simulators/build/bin/flow_blackoil ~/Dev/opm-tests/${LOC}/${MODEL}.DATA --linear-solver=${BASE_DIR}/benchmark/experiment1/properties/default_${solver}.json > logs/${TIMESTAMP}_${MODEL}_default_${solver}.log 2>&1
done

python3 summaries.py logs/ ${MODEL} ${TIMESTAMP} summaries/${TIMESTAMP}_${MODEL}_summaries.txt

python3 data-extract.py 1 summaries/${TIMESTAMP}_${MODEL}_summaries.txt db/${TIMESTAMP}_${MODEL}_summaries
