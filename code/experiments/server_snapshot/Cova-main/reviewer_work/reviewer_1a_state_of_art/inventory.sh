#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
OUT="$ROOT/Cova-main/reviewer_work/reviewer_1a_state_of_art"
{
  date -Is
  printf '\n[workspace]\n'
  printf 'root=%s\n' "$ROOT"
  printf '\n[existing verified PBMC outputs]\n'
  find "$ROOT/Cova-main/reproduction/rds" -maxdepth 2 -type f \( -iname '*pbmc*' -o -iname '*step02*' -o -iname '*step03*' \) -printf '%p\t%s bytes\n' | sort
  printf '\n[local pancreas candidates]\n'
  find /home/database/data/atlas "$ROOT/Cova-main/reproduction/inputs" -type f \( -iname '*pancreas*' -o -iname '*GSE81076*' -o -iname '*GSE85241*' -o -iname '*GSE86469*' -o -iname '*GSE84133*' -o -iname '*GSE81608*' -o -iname '*5061*' \) -printf '%p\t%s bytes\n' 2>/dev/null | sort
  printf '\n[python packages]\n'
  command -v python3 || true
  python3 - <<'PY'
import importlib.util
for name in ('scanpy','scvi','scib','scanorama','anndata','torch'):
    print('%s=%s' % (name, bool(importlib.util.find_spec(name))))
PY
  printf '\n[R packages]\n'
  /home/toolkit/local/bin/Rscript -e 'for (p in c("Seurat","SeuratWrappers","lisi","scMerge","reticulate")) cat(p,"=",requireNamespace(p,quietly=TRUE),"\n")' || true
  printf '\n[official source checksums]\n'
  sha256sum "$ROOT/Cova-main/cova.R" "$ROOT/Cova-main/src/step01_pbmcsca_prepare.R" "$ROOT/Cova-main/src/step02_pbmcsca_otherTools.R" "$ROOT/Cova-main/src/step03_pbmcsca_coval.R"
} > "$OUT/00_environment_and_data_inventory.txt" 2>&1
