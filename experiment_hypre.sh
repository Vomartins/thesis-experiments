#!/bin/bash

echo "Running simulation without hypre"
./run.sh cpu no_hypre exp1 sector01 SECTOR01_MSW1
echo "Running simulation with hypre"
./run.sh cpu hypre exp1 sector01 SECTOR01_MSW1
echo "Running simulation without hypre on GPU"
./run.sh gpu no_hypre exp1 sector01 SECTOR01_MSW1
echo "Running simulation with hypre on GPU"
./run.sh gpu hypre exp1 sector01 SECTOR01_MSW1
