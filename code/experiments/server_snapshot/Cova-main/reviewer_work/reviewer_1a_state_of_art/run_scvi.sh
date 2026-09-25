#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK="$ROOT/Cova-main/reviewer_work/reviewer_1a_state_of_art"
export LD_LIBRARY_PATH=/home/toolkit/tools/saw-8.2.2/anaconda_3.10/lib
export PYTHONPATH="$WORK/python_packages"
export NUMBA_DISABLE_JIT=1 NUMBA_DISABLE_CACHING=1
export MPLCONFIGDIR="$WORK/cache/matplotlib"
mkdir -p "$WORK/cache/matplotlib" "$WORK/results"
exec /home/toolkit/tools/saw-8.2.2/anaconda_3.10/bin/python "$WORK/run_scvi.py"
