#!/usr/bin/env bash
EVAL_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PATH=/home/toolkit/local/bin:/home/toolkit/alt/bin:/usr/local/bin:/usr/bin:/bin:$PATH
export LD_LIBRARY_PATH=/home/toolkit/alt/lib:/home/toolkit/alt/lib64
export PYTHONPATH="$EVAL_ROOT:$EVAL_ROOT/reviewer_1a_state_of_art/python_packages"
export NUMBA_DISABLE_JIT=0 NUMBA_DISABLE_CACHING=0 NUMBA_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export NUMBA_CACHE_DIR="$EVAL_ROOT/.numba_cache"
export MPLCONFIGDIR="$EVAL_ROOT/.matplotlib" MPLBACKEND=Agg
export PYTHONUNBUFFERED=1 LC_ALL=C LANG=C
mkdir -p "$NUMBA_CACHE_DIR" "$MPLCONFIGDIR"
