#!/usr/bin/env bash
set -eu
cd /home/dt2024/dt2024020307/Feng_bioinformatics/Cova-main/reproduction
export LD_LIBRARY_PATH=/home/toolkit/local_py311/lib:${LD_LIBRARY_PATH:-}
export MPLBACKEND=Agg
# The official script requests 30 threads; give it that limit explicitly.
export NUMBA_NUM_THREADS=30
exec /home/toolkit/local_py311/bin/python3.11 ../src/step09_ai_drawUmap.py
