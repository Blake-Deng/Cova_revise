args <- commandArgs(trailingOnly=TRUE)
root <- normalizePath(args[1])
work <- file.path(root, 'Cova-main/reviewer_work/reviewer_1a_state_of_art')
.libPaths(c('/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2','/home/toolkit/local/lib64/R/library',.libPaths()))
suppressPackageStartupMessages(library(Seurat))
options(future.globals.maxSize=150e9)
source(file.path(root,'Cova-main/cova.R'))
obj <- readRDS(file.path(work,'results','pancreas_prepared_seurat.rds'))
obj <- JoinLayers(obj)
batch <- as.character(obj$Method)
ubatch <- unique(batch)
all_scale <- GetAssayData(obj, layer='scale.data')
input_list <- vector('list', length(ubatch))
map <- integer(length(batch))
offset <- 0L
for (i in seq_along(ubatch)) {
  idx <- which(batch == ubatch[i])
  map[idx] <- offset + seq_along(idx)
  offset <- offset + length(idx)
  x <- as.matrix(all_scale[,idx,drop=FALSE])
  x <- (x - matrixStats::rowMeans2(x)) / matrixStats::rowSds(x)
  x[!is.finite(x)] <- 0
  tmp <- CreateSeuratObject(counts=x, min.cells=0, min.features=0)
  tmp <- SetAssayData(tmp, layer='scale.data', new.data=x)
  tmp <- RunPCA(tmp, features=rownames(x), npcs=30, verbose=FALSE)
  input_list[[i]] <- list(scale.data=GetAssayData(tmp,layer='scale.data'),
    loadings=tmp@reductions$pca@feature.loadings)
}
saveRDS(input_list,file.path(work,'results','cova_input_list.rds'))
set.seed(123)
started <- proc.time()
fit <- .pca_fit(input_list, weight=.1, pc_num=30)
elapsed <- proc.time()-started
emb <- fit$pca[map,,drop=FALSE]
rownames(emb) <- colnames(obj)
saveRDS(emb,file.path(work,'results','cova_embedding.rds'))
saveRDS(fit,file.path(work,'results','cova_fit.rds'))
write.csv(data.frame(method='Cova',cells=nrow(emb),dimensions=ncol(emb),
  elapsed_seconds=unname(elapsed[['elapsed']])),file.path(work,'results','cova_dimensions.csv'),row.names=FALSE)
writeLines(capture.output(sessionInfo()),file.path(work,'results','cova_sessionInfo.txt'))
cat('COVA_COMPLETE',nrow(emb),ncol(emb),unname(elapsed[['elapsed']]),format(Sys.time()),'\n')
