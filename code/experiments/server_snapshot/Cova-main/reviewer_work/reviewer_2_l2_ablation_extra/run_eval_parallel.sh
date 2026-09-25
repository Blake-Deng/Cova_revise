#!/usr/bin/env bash
set -euo pipefail
cd /home/dt2024/dt2024020307/Feng_bioinformatics
source Cova-main/reviewer_work/evaluation_env.sh
for method in pancreas_pre0_post0_w03 pancreas_pre0_post0_w07 pancreas_pre0_post1_w03 pancreas_pre0_post1_w07 pancreas_pre1_post0_w03 pancreas_pre1_post0_w07 pancreas_pre1_post1_w03 pancreas_pre1_post1_w07; do
  /home/toolkit/alt/bin/python3.11 Cova-main/reviewer_work/reviewer_2_l2_ablation_extra/evaluate_extra.py pancreas "$method" > "Cova-main/reviewer_work/reviewer_2_l2_ablation_extra/eval_${method}.log" 2>&1 &
done
wait
