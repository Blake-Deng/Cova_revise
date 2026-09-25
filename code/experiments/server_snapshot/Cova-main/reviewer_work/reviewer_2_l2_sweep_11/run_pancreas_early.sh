#!/usr/bin/env bash
# Start the heavier second pancreas group while the main queue evaluates PBMC.
# Per-method flock in evaluate_sweep.py prevents duplicate metric calculations.
set -euo pipefail
cd /home/dt2024/dt2024020307/Feng_bioinformatics
source Cova-main/reviewer_work/evaluation_env.sh
work=Cova-main/reviewer_work/reviewer_2_l2_sweep_11
pids=()
for post in 0 1; do
  for token in 00 02 04 06 08 09; do
    method="pancreas_pre1_post${post}_w${token}"
    /home/toolkit/alt/bin/python3.11 "$work/evaluate_sweep.py" --method "$method" > "$work/logs/early_${method}.log" 2>&1 &
    pids+=("$!")
  done
done
failed=0
for job_pid in "${pids[@]}"; do wait "$job_pid" || failed=1; done
exit "$failed"
