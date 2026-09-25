#!/usr/bin/env bash
set -euo pipefail
WORK=$(cd "$(dirname "$0")" && pwd)
source "$WORK/../evaluation_env.sh"
exec 9>"$WORK/evaluation.lock"
flock -n 9 || exit 0
/home/toolkit/local/bin/Rscript "$WORK/export_r_embeddings.R" "$WORK"
/home/toolkit/alt/bin/python3.11 "$WORK/evaluate_pancreas.py"
