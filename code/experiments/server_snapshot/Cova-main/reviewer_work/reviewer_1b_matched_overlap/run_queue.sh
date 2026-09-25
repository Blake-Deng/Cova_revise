#!/usr/bin/env bash
set -euo pipefail
TASK_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$TASK_DIR/../evaluation_env.sh"
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11
export XDG_CACHE_HOME="$TASK_DIR/cache"
export NUMBA_CACHE_DIR="$TASK_DIR/cache/numba"
export NUMBA_NUM_THREADS=4 OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p "$XDG_CACHE_HOME" "$NUMBA_CACHE_DIR"
exec /home/toolkit/alt/bin/python3.11 "$TASK_DIR/run_queue.py" "$@"
