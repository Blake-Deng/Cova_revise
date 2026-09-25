#!/usr/bin/env bash
set -euo pipefail
cd /home/dt2024/dt2024020307/Feng_bioinformatics
source Cova-main/reviewer_work/evaluation_env.sh
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11 RETICULATE_USE_UV=0
export NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
work=Cova-main/reviewer_work/reviewer_2_l2_sweep_11
mkdir -p "$work/logs" "$work/results"
exec 9> "$work/pipeline.lock"
flock -n 9 || exit 1
exec >> "$work/logs/pipeline.log" 2>&1
trap 'code=$?; printf "%s\n" "$code" > "$work/results/pipeline_exit_code.txt"; date' EXIT
date
printf 'PHASE: 48 embeddings, 8 parallel R jobs, 2 threads each\n'
pids=()
for dataset in PBMC pancreas; do
  for pre in 0 1; do
    for post in 0 1; do
      /home/toolkit/local/bin/Rscript "$work/run_weights.R" "$PWD" "$dataset" "$pre" "$post" > "$work/logs/embedding_${dataset}_pre${pre}_post${post}.log" 2>&1 &
      pids+=("$!")
    done
  done
done
failed=0
for job_pid in "${pids[@]}"; do
  wait "$job_pid" || failed=1
done
if [ "$failed" -ne 0 ]; then
  printf 'FAILED: embedding worker; inspect embedding logs\n'
  exit 1
fi
printf 'PHASE: evaluation, 12 parallel workers, 1 thread each\n'
/home/toolkit/alt/bin/python3.11 "$work/evaluate_sweep.py" --workers 12
printf 'PHASE: rendering editable presentation and author R figures\n'
bash Cova-main/reviewer_work/build_weight_sweep_11/run_all.sh
/home/toolkit/alt/bin/python3.11 "$work/package_results.py"
printf 'PHASE: experiments and figure export complete\n'
date
