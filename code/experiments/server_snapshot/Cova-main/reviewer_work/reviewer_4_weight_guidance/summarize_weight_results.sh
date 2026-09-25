#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics/Cova-main
OUT="$ROOT/reviewer_work/reviewer_4_weight_guidance/weight_guidance_audit.txt"
{
  echo "Cova weight-guidance audit"; date; echo
  echo '[Existing weight curve comparison]'
  cat "$ROOT/reproduction/comparison/cova_weight_curve_comparison.csv"
  echo; echo '[Original Cova weight settings]'
  rg -n 'weight=|this_weight=' "$ROOT/src/step03_pbmcsca_coval.R" "$ROOT/src/step05_hcl_liverAndBrain_coval.R" "$ROOT/src/step06_hcl_liverAndBrain_cova_add.R" "$ROOT/src/step08_ai_run.R" "$ROOT/src/step11_ai_hcl_query.R"
  echo; echo '[Suggested label-free rule]'
  echo 'Choose the smallest w at which batch mixing plateaus, while monitoring neighborhood stability and isolated-label metrics when labels are available.'
} > "$OUT"
echo "$OUT"
