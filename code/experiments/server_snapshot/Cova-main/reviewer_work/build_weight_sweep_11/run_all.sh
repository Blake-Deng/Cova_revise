#!/usr/bin/env bash
set -euo pipefail
BUILD11_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BUILD11_WORK=$(dirname "$BUILD11_DIR")
BUILD11_ROOT=$(dirname "$(dirname "$BUILD11_WORK")")
source "$BUILD11_WORK/evaluation_env.sh"
/home/toolkit/alt/bin/python3.11 "$BUILD11_DIR/build_presentation.py"
/home/toolkit/local/bin/Rscript "$BUILD11_DIR/render_author_curves.R" "$BUILD11_ROOT"
mkdir -p "$BUILD11_WORK/editable_figures_20260912_11_weights/preview"
libreoffice -env:UserInstallation=file:///tmp/cova_ppt11_preview_20260912 \
  --headless --convert-to pdf \
  --outdir "$BUILD11_WORK/editable_figures_20260912_11_weights/preview" \
  "$BUILD11_WORK/editable_figures_20260912_11_weights/20260912_Cova_Figures_11_weights_editable.pptx"
for BUILD11_SLIDE in 3 6 19 20 21 22 23; do
  pdftoppm -f "$BUILD11_SLIDE" -l "$BUILD11_SLIDE" -singlefile -r 120 -png \
    "$BUILD11_WORK/editable_figures_20260912_11_weights/preview/20260912_Cova_Figures_11_weights_editable.pdf" \
    "$BUILD11_WORK/editable_figures_20260912_11_weights/preview/slide-$BUILD11_SLIDE"
done
/home/toolkit/alt/bin/python3.11 "$BUILD11_DIR/finalize.py"
