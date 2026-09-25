#!/usr/bin/env bash
set -eu
cd /home/dt2024/dt2024020307/Feng_bioinformatics/Cova-main/reproduction
export LC_ALL=C
if Rscript -e 'readRDS("inputs/homologs.rds")' >/dev/null 2>&1; then exit 0; fi
if [[ -e inputs/homologs.rds ]]; then mv inputs/homologs.rds inputs/homologs.incomplete.rds; fi
# Public non-authenticated file; the upstream endpoint's certificate is untrusted.
curl --insecure --fail --location --retry 2 --connect-timeout 30 --max-time 900 \
  https://seurat.nygenome.org/azimuth/references/homologs.rds --output inputs/homologs.rds.part
Rscript -e 'invisible(readRDS("inputs/homologs.rds.part"))'
mv inputs/homologs.rds.part inputs/homologs.rds
sha256sum inputs/homologs.rds > inputs/homologs.sha256
