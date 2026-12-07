#!/bin/bash
# Runs basic and efficient on every file in Datapoints/ and saves outputs in results/.
# Then collects problem size, time and memory into results/results.csv for the graphs.
# Usage (from 570_final_project): ./run_all.sh

cd "$(dirname "$0")"
mkdir -p results

for i in $(seq 1 15); do
  ./basic.sh "Datapoints/in$i.txt" "results/basic_out$i.txt"
  ./efficient.sh "Datapoints/in$i.txt" "results/efficient_out$i.txt"
  echo "in$i done"
done

python3 collect_results.py
