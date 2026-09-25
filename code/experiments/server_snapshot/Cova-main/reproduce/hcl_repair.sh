#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
OUT="$ROOT/Cova-main/reproduction/hcl_50pc_rerun"
mkdir -p "$OUT"/{code,rds,pdf,metrics,logs,status}
exec 9>"$OUT/run.lock"
flock -n 9 || exit 1
export LC_ALL=C
export RETICULATE_PYTHON=/home/toolkit/alt/bin/python3.11
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Snapshot scripts before execution so edits cannot corrupt an R process's input stream.
cp "$ROOT/Cova-main/reproduce/hcl_repair.R" "$OUT/code/hcl_repair.R"
cp "$ROOT/Cova-main/cova.R" "$OUT/code/cova.R"
sha256sum "$OUT/code/"*.R > "$OUT/code/SHA256SUMS"
run_stage() {
  local stage="$1"
  date -Is > "$OUT/status/$stage.started"
  /home/toolkit/local/bin/Rscript "$OUT/code/hcl_repair.R" "$stage" "$ROOT" "$OUT" > "$OUT/logs/$stage.log" 2>&1
  local result=$?
  printf '%s\n' "$result" > "$OUT/status/$stage.exit"
  date -Is > "$OUT/status/$stage.finished"
  return "$result"
}
date -Is > "$OUT/status/run.started"
if ! run_stage prepare; then printf '1\n' > "$OUT/status/run.exit"; exit 1; fi
run_stage baselines &
baseline_pid=$!
run_stage special &
special_pid=$!
wait "$baseline_pid"; baseline_exit=$?
wait "$special_pid"; special_exit=$?
run_stage compare; compare_exit=$?
result=0
if ((baseline_exit != 0 || special_exit != 0 || compare_exit != 0)); then result=1; fi
printf '%s\n' "$result" > "$OUT/status/run.exit"
date -Is > "$OUT/status/run.finished"
exit "$result"
