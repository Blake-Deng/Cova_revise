#!/usr/bin/env bash
set -euo pipefail
example_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
example_output=${1:-"$example_dir/example_output"}
mkdir -p "$example_output"
export RETICULATE_USE_UV=0
"${COVA_RSCRIPT:-Rscript}" "$example_dir/minimal_workflow.R" "$example_dir" "$example_output" 2>&1 | tee "$example_output/run.log"
