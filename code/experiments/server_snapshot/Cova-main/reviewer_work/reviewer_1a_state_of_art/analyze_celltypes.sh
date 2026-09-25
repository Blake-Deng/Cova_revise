#!/usr/bin/env bash
set -euo pipefail
WORK=$(cd "$(dirname "$0")" && pwd)
source "$WORK/../evaluation_env.sh"
mkdir -p "$WORK/celltype_analysis"
exec 9>"$WORK/celltype_analysis/run.lock"
flock -n 9 || exit 0
/home/toolkit/alt/bin/python3.11 "$WORK/analyze_celltypes.py"
