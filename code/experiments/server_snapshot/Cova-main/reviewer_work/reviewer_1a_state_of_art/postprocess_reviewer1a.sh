#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK="$ROOT/Cova-main/reviewer_work/reviewer_1a_state_of_art"
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11
while [ ! -s "$WORK/results/scvi_pancreas.h5ad" ]; do sleep 30; done
while [ ! -s "$WORK/results/cca_embedding.rds" ] || [ ! -s "$WORK/results/rpca_embedding.rds" ] || [ ! -s "$WORK/results/harmony_embedding.rds" ] || [ ! -s "$WORK/results/mnn_embedding.rds" ]; do sleep 30; done
/home/toolkit/local/bin/Rscript "$WORK/run_cova_pancreas.R" "$ROOT" > "$WORK/cova_pancreas.log" 2>&1
/home/toolkit/local/bin/Rscript "$WORK/export_r_embeddings.R" "$WORK" > "$WORK/export_r_embeddings.log" 2>&1
export PYTHONPATH="$WORK/python_packages"
export LD_LIBRARY_PATH=/home/toolkit/alt/lib:/home/toolkit/alt/lib64
export NUMBA_DISABLE_JIT=1 NUMBA_DISABLE_CACHING=1 MPLCONFIGDIR="$WORK/cache/matplotlib"
exec /home/toolkit/alt/bin/python3.11 "$WORK/evaluate_pancreas.py" > "$WORK/evaluate_pancreas.log" 2>&1
