#!/usr/bin/env bash
set -euo pipefail
WORK=$(cd "$(dirname "$0")" && pwd)
source "$WORK/../evaluation_env.sh"
mkdir -p "$WORK/pbmc/results" "$WORK/pbmc/logs"
exec 9>"$WORK/pbmc/run.lock"
flock -n 9 || exit 0
/home/toolkit/local/bin/Rscript "$WORK/export_pbmc_benchmark.R" "$WORK"
/home/toolkit/alt/bin/python3.11 "$WORK/run_pbmc_benchmark.py"
