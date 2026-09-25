#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK="$ROOT/Cova-main/reviewer_work/reviewer_2_l2_ablation"
mkdir -p "$WORK/results" "$WORK/logs"
source "$WORK/../evaluation_env.sh"
exec 9>"$WORK/evaluation.lock"
flock -n 9 || exit 0
/home/toolkit/local/bin/Rscript "$WORK/export_pbmc_meta.R" "$ROOT"
/home/toolkit/local/bin/Rscript "$WORK/export_embeddings.R" "$WORK"
/home/toolkit/alt/bin/python3.11 "$WORK/evaluate_l2_ablation.py"
