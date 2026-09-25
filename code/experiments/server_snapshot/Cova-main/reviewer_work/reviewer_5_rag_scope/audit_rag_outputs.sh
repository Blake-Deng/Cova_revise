#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics/Cova-main
OUT="$ROOT/reviewer_work/reviewer_5_rag_scope/rag_reproduction_audit.txt"
{
  echo 'Cova reference-mapping/RAG reproduction audit'; date; echo
  echo '[status markers]'
  for f in "$ROOT"/reproduction/status/step0{6,7,8,9}.finished "$ROOT"/reproduction/status/step10.finished "$ROOT"/reproduction/status/step11.finished; do
    test -s "$f" && echo "OK $f" || echo "MISSING $f"
  done
  echo; echo '[key outputs]'
  find "$ROOT/reproduction/rds" "$ROOT/reproduction/pdf" -maxdepth 1 -type f \( -name 'step06*' -o -name 'step09*' -o -name 'step10*' -o -name 'step11*' \) -printf '%f %s bytes\n' | sort
  echo; echo '[scope statement]'
  echo 'Mapping is evaluated as projection stability/workflow reproducibility; it is not claimed as unique to Cova or as biological discovery.'
} > "$OUT"
echo "$OUT"
