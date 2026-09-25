#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
OUT="$ROOT/Cova-main/reviewer_work/reviewer_1a_state_of_art"
PY=/home/toolkit/tools/saw-8.2.2/anaconda_3.10/bin/python
{
  date -Is
  echo "python=$PY"
  "$PY" - <<'PY'
import importlib.util, sys
print('python_version=', sys.version.replace('\n',' '))
for name in ('scanpy','scvi','scanorama','scib','anndata','torch'):
    spec=importlib.util.find_spec(name)
    print('%s=%s' % (name, bool(spec)))
    if spec: print('  origin=%s' % spec.origin)
try:
    import scvi
    print('scvi_version=', getattr(scvi, '__version__', 'unknown'))
except Exception as e:
    print('scvi_import_error=', repr(e))
PY
  echo
  echo '[existing PBMC object]'
  /home/toolkit/local/bin/Rscript -e 'x<-readRDS("Cova-main/reproduction/rds/step02_allmethod_obj.rds"); cat("cells=",ncol(x),"\n"); cat("batches=",length(unique(x$Method)),"\n"); cat("labels=",length(unique(x$CellType)),"\n"); cat("reductions=",paste(names(x@reductions),collapse=","),"\n")'
} > "$OUT/01_method_environment_check.txt" 2>&1
