#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
SRC="$ROOT/Cova-main/cova.R"
OUT="$ROOT/Cova-main/reviewer_work/reviewer_3_method_clarity/method_flow_audit.txt"
{
  echo "Cova method-flow audit"
  date
  echo
  echo "[L2 normalization and covariance target]"
  sed -n '160,190p' "$SRC"
  echo
  echo "[weighted whitening/recoloring operator]"
  sed -n '108,145p' "$SRC"
  echo
  echo "[reference projection]"
  sed -n '198,216p' "$SRC"
} > "$OUT"
echo "$OUT"
