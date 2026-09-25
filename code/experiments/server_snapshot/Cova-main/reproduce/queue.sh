#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK="$ROOT/Cova-main/reproduction"
export LC_ALL=C
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export NUMBA_NUM_THREADS=16
mkdir -p "$WORK/logs" "$WORK/status" "$WORK/rds" "$WORK/pdf"
cd "$ROOT" || exit 1
run_stage() {
  local name="$1"
  shift
  if [[ -f "$WORK/status/$name.exit" ]] && [[ "$(<"$WORK/status/$name.exit")" == 0 ]]; then return 0; fi
  if [[ -f "$WORK/status/$name.exit" ]]; then mv "$WORK/status/$name.exit" "$WORK/status/$name.previous_exit"; fi
  if [[ -f "$WORK/status/$name.blocked" ]]; then mv "$WORK/status/$name.blocked" "$WORK/status/$name.previous_blocked"; fi
  date -Is > "$WORK/status/$name.started"
  "$@" > "$WORK/logs/$name.log" 2>&1
  local result=$?
  printf '%s\n' "$result" > "$WORK/status/$name.exit"
  date -Is > "$WORK/status/$name.finished"
  return "$result"
}
blocked() { printf '%s\n' "$2" > "$WORK/status/$1.blocked"; }
r_stage() { run_stage "$1" /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/stage.R" "$1" "$ROOT"; }
pbmc_branch() {
  run_stage homologs bash "$ROOT/Cova-main/reproduce/homologs.sh" || { blocked step01 'homolog table unavailable'; return 1; }
  run_stage step01 env LD_LIBRARY_PATH=/home/toolkit/local_r453/lib:${LD_LIBRARY_PATH:-} /home/toolkit/local_r453/bin/Rscript "$ROOT/Cova-main/reproduce/stage.R" step01 "$ROOT" || { blocked step02 'step01 failed'; blocked step03 'step01 failed'; return 1; }
  r_stage step02 || { blocked step03 'step02 failed'; return 1; }
  r_stage step03
}
query_data() {
  local file="$WORK/rds/GSE104323_10X_expression_data_V2.tab.gz"
  if [[ ! -s "$file" ]]; then
    curl --fail --location --continue-at - --retry 2 --connect-timeout 30 --max-time 14400 \
      'https://ftp.ncbi.nlm.nih.gov/geo/series/GSE104nnn/GSE104323/suppl/GSE104323_10X_expression_data_V2.tab.gz' \
      --output "$file.part" || return $?
    gzip -t "$file.part" || return $?
    mv "$file.part" "$file"
  fi
  gzip -t "$file"
}
atlas_branch() {
  r_stage step07 || { blocked step08 'step07 failed'; return 1; }
  r_stage step08 || { blocked step09 'step08 failed'; blocked step10 'step08 failed'; blocked step11 'step08 failed'; return 1; }
  run_stage step09 bash "$ROOT/Cova-main/reproduce/umap.sh" &
  local umap_pid=$!
  if r_stage step10; then
    if run_stage query_data query_data; then r_stage step11; else blocked step11 'query data unavailable; see query_data.log'; fi
  else blocked step11 'step10 failed'; fi
  wait "$umap_pid"
}
if [[ "${1:-all}" == pbmc ]]; then
  pbmc_branch
  branch_result=$?
  /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/audit.R" "$ROOT"
  exit "$branch_result"
fi
if [[ "${1:-all}" == atlas ]]; then
  atlas_branch
  branch_result=$?
  /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/audit.R" "$ROOT"
  exit "$branch_result"
fi
if [[ "${1:-all}" == mapping ]]; then
  r_stage step06
  branch_result=$?
  /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/audit.R" "$ROOT"
  exit "$branch_result"
fi
if [[ "${1:-all}" == query ]]; then
  if run_stage query_data query_data; then r_stage step11; else blocked step11 'query data unavailable'; fi
  /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/audit.R" "$ROOT"
  exit $?
fi
if [[ "${1:-all}" == hcl-retry ]]; then
  while [[ ! -f "$WORK/status/hcl_metrics.exit" ]]; do sleep 10; done
  run_stage hcl_metrics bash "$ROOT/Cova-main/run_hcl_background.sh"
  exit $?
fi
pbmc_branch &
pbmc_pid=$!
r_stage step06 &
mapping_pid=$!
atlas_branch &
atlas_pid=$!
# Restart the failed HCL evaluation with the cell-name restoration fix.
run_stage hcl_metrics bash "$ROOT/Cova-main/run_hcl_background.sh" &
hcl_pid=$!
wait "$pbmc_pid"; wait "$mapping_pid"; wait "$atlas_pid"; wait "$hcl_pid"
run_stage audit /home/toolkit/local/bin/Rscript "$ROOT/Cova-main/reproduce/audit.R" "$ROOT"
date -Is > "$WORK/status/queue.finished"
