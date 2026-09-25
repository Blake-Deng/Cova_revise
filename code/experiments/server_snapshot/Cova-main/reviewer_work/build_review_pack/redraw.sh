#!/usr/bin/env bash
set -euo pipefail
PACK=$(cd "$(dirname "$0")/.." && pwd)
if [ -f "$PACK/../evaluation_env.sh" ]; then
  source "$PACK/../evaluation_env.sh"
  RSCRIPT_BIN=${RSCRIPT_BIN:-/home/toolkit/local/bin/Rscript}
else
  RSCRIPT_BIN=${RSCRIPT_BIN:-Rscript}
fi
"$RSCRIPT_BIN" "$PACK/code/render_author.R" "$PACK"
