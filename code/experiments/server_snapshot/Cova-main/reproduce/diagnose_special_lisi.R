args <- commandArgs(trailingOnly=TRUE)
root <- normalizePath(args[1])
base <- file.path(root, 'Cova-main/reproduction/hcl_50pc_rerun')
out <- file.path(base, 'diagnostic')
dir.create(out, recursive=TRUE, showWarnings=FALSE)
.libPaths(c('/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2', .libPaths()))
suppressPackageStartupMessages(library(Seurat))
source(file.path(base, 'code/cova.R'))
inputs <- readRDS(file.path(base, 'rds/special_inputs.rds'))
fit <- readRDS(file.path(base, 'rds/special_cova_fit.rds'))
obj <- readRDS(file.path(base, 'rds/prepared_50pc.rds'))
meta <- obj@meta.data[,c('Method','CellType')]
cells <- unlist(lapply(seq_along(inputs), function(i)
  paste0('batch_', i, '_', colnames(inputs[[i]]$scale.data))), use.names=FALSE)
stopifnot(identical(cells, colnames(obj)), identical(cells, rownames(fit$pca)),
          identical(as.character(fit$batch), as.character(meta$Method)),
          identical(as.character(meta$CellType), ifelse(meta$Method=='batch_6',
            'Fetal_Brain_Cells', 'Adult_Liver_Cells')))
write.csv(data.frame(batch=seq_along(inputs),
  genes=vapply(inputs, function(x)nrow(x$scale.data), 0L),
  loading_genes=vapply(inputs, function(x)nrow(x$loadings), 0L),
  pcs=vapply(inputs, function(x)ncol(x$loadings), 0L),
  cells=vapply(inputs, function(x)ncol(x$scale.data), 0L)),
  file.path(out,'input_dimensions.csv'), row.names=FALSE)
rows <- list()
evaluate <- function(emb, label, full=FALSE) {
  stopifnot(nrow(emb)==nrow(meta), all(is.finite(emb)))
  li <- lisi::compute_lisi(emb, meta, c('Method','CellType'))
  r <- data.frame(case=label, dimensions=ncol(emb), iLISI=mean(li$Method),
    cLISI=mean(li$CellType), asw_batch=NA_real_, asw_celltype=NA_real_)
  if(full) {
    rownames(emb) <- rownames(meta)
    obj[['dr']] <- CreateDimReducObject(emb, key='DR_', assay='RNA')
    r$asw_batch <- as.numeric(SeuratIntegrate::ScoreASW(obj,
      cell.var='Method', what='dr', dist.package='Rfast'))
    r$asw_celltype <- as.numeric(SeuratIntegrate::ScoreASW(obj,
      cell.var='CellType', what='dr', dist.package='Rfast'))
  }
  rows[[length(rows)+1L]] <<- r
  write.csv(do.call(rbind,rows), file.path(out,'metric_checks.csv'), row.names=FALSE)
  print(r)
  li
}
li <- evaluate(fit$pca, 'saved_official_30pc', TRUE)
write.csv(cbind(cell=rownames(meta),meta,li), file.path(out,'per_cell_lisi.csv'), row.names=FALSE)
write.csv(aggregate(li, list(batch=meta$Method), mean), file.path(out,'lisi_by_batch.csv'), row.names=FALSE)
bytype <- aggregate(li, list(celltype=meta$CellType), mean)
write.csv(bytype, file.path(out,'lisi_by_celltype.csv'), row.names=FALSE)
single <- lisi::compute_lisi(fit$pca, meta, 'CellType')$CellType
reverse <- lisi::compute_lisi(fit$pca, meta, c('CellType','Method'))$CellType
write.csv(data.frame(check=c('separate_label_max_difference','reversed_labels_max_difference',
  'celltype_balanced_mean','median'), value=c(max(abs(single-li$CellType)),
  max(abs(reverse-li$CellType)),mean(bytype$CellType),median(li$CellType))),
  file.path(out,'aggregation_checks.csv'),row.names=FALSE)
for(seed in c(1L,123L,2026L)) {
  set.seed(seed)
  repeat_fit <- .pca_fit(inputs, weight=.1, pc_num=30)
  evaluate(repeat_fit$pca, paste0('official_fit_seed_',seed))
}
# The uploaded older algorithm omits both L2 normalization steps.
legacy <- new.env(parent=.GlobalEnv)
sys.source(file.path(root,'draft/ref/coval.R'), envir=legacy)
set.seed(123)
old_fit <- legacy$.pca_fit(inputs, weight=.1, pc_num=30)
evaluate(old_fit$pca, 'uploaded_legacy_without_l2', TRUE)
evaluate(readRDS(file.path(base,'rds/special_cova_w0.1_umap.rds')),
         'umap_2d_instead_of_pcs')
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
cat('DIAGNOSTIC COMPLETE',format(Sys.time()),'\n')
