#!/usr/bin/env bash
set -euo pipefail
export PATH=/home/toolkit/local/bin:/usr/local/bin:/usr/bin:/bin:$PATH
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
WORK1="$ROOT/Cova-main/reviewer_work/reviewer_1a_state_of_art"
WORK2="$ROOT/Cova-main/reviewer_work/reviewer_2_l2_ablation"
WORK1B="$ROOT/Cova-main/reviewer_work/reviewer_1b_matched_overlap"
SOCK=/tmp/cova-tmux.sock
mkdir -p "$WORK1/logs" "$WORK2/logs"

if [ -s "$WORK1B/smoke/complete.json" ] && [ ! -s "$WORK1B/full/complete.json" ]; then
  bash "$WORK1B/launch_tmux.sh"
fi

launch_if_missing() {
  local session="$1"; shift
  if ! tmux -S "$SOCK" has-session -t "$session" 2>/dev/null; then
    tmux -S "$SOCK" new-session -d -s "$session" "$*"
  fi
}

# Reviewer 1 final evaluation is idempotent: an existing summary is retained.
if [ ! -s "$WORK1/results/evaluation_complete.json" ]; then
  launch_if_missing reviewer1a_final "bash '$WORK1/evaluate_pancreas.sh' >> '$WORK1/logs/resume.log' 2>&1"
fi

if [ -s "$WORK1/run_pbmc_benchmark.sh" ] && [ ! -s "$WORK1/pbmc/results/complete.json" ]; then
  launch_if_missing reviewer1_pbmc "bash '$WORK1/run_pbmc_benchmark.sh' >> '$WORK1/logs/pbmc_benchmark.log' 2>&1"
fi

if [ -s "$WORK1/results/evaluation_complete.json" ] && [ -s "$WORK1/analyze_celltypes.sh" ] && [ ! -s "$WORK1/celltype_analysis/complete.json" ]; then
  launch_if_missing reviewer1_celltypes "bash '$WORK1/analyze_celltypes.sh' >> '$WORK1/logs/celltype_analysis.log' 2>&1"
fi

if [ -s "$WORK2/results/evaluation_complete.json" ] && [ -s "$WORK2/analyze_l2_effects.sh" ] && [ ! -s "$WORK2/analysis/complete.json" ]; then
  launch_if_missing reviewer2_effects "bash '$WORK2/analyze_l2_effects.sh' >> '$WORK2/logs/effect_analysis.log' 2>&1"
fi

# Reviewer 2 embedding launcher is needed only if the embedding summary is
# missing. The metric evaluator is a separate idempotent stage and must also
# resume when embeddings already exist but the metric table is absent.
if [ -s "$WORK2/run_l2_ablation.sh" ] && [ ! -s "$WORK2/results/ablation_summary.csv" ]; then
  launch_if_missing reviewer2_l2 "mkdir -p '$WORK2/logs'; bash '$WORK2/run_l2_ablation.sh' >> '$WORK2/logs/resume.log' 2>&1"
fi

if [ -s "$WORK2/results/ablation_summary.csv" ] && [ -s "$WORK2/evaluate_l2_ablation.sh" ] && [ ! -s "$WORK2/results/evaluation_complete.json" ]; then
  launch_if_missing reviewer2_eval "mkdir -p '$WORK2/logs'; bash '$WORK2/evaluate_l2_ablation.sh' >> '$WORK2/logs/resume_eval.log' 2>&1"
fi

# Eleven-weight extension: retain completed embeddings and metric checkpoints.
SWEEP11="$ROOT/Cova-main/reviewer_work/reviewer_2_l2_sweep_11"
if [ -s "$SWEEP11/run_pipeline.sh" ] && ! { [ -s "$SWEEP11/results/pipeline_exit_code.txt" ] && [ "$(cat "$SWEEP11/results/pipeline_exit_code.txt")" = 0 ]; }; then
  if ! tmux has-session -t cova_11_weights 2>/dev/null; then
    tmux new-session -d -s cova_11_weights "bash '$SWEEP11/run_pipeline.sh'"
  fi
fi
