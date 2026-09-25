#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK="$ROOT/Cova-main/reviewer_work/reviewer_2_l2_ablation"
mkdir -p "$WORK/logs" "$WORK/results"
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11
export LD_LIBRARY_PATH=/home/toolkit/alt/lib:/home/toolkit/alt/lib64
export RETICULATE_USE_UV=0
exec /home/toolkit/local/bin/Rscript "$WORK/run_l2_ablation.R" "$ROOT"
