args <- commandArgs(trailingOnly=TRUE)
work <- normalizePath(args[1])
repo <- normalizePath(file.path(work, '../..'))
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(Matrix))
out <- file.path(work, 'pbmc', 'input')
dir.create(out, recursive=TRUE, showWarnings=FALSE)
if (file.exists(file.path(out, 'complete.txt'))) quit(status=0)
obj <- readRDS(file.path(repo, 'reproduction/rds/step02_allmethod_obj.rds'))
features <- VariableFeatures(obj[['RNA']])
stopifnot(length(features)>0)
obj[['RNA']] <- JoinLayers(obj[['RNA']])
counts <- GetAssayData(obj, assay='RNA', layer='counts')[features, colnames(obj)]
norm <- GetAssayData(obj, assay='RNA', layer='data')[features, colnames(obj)]
writeMM(counts, file.path(out, 'counts.mtx'))
writeMM(norm, file.path(out, 'normalized.mtx'))
write.csv(data.frame(gene=features), file.path(out, 'genes.csv'), row.names=FALSE)
write.csv(data.frame(cell=colnames(obj), Method=as.character(obj$Method),
                     CellType=as.character(obj$CellType)), file.path(out, 'metadata.csv'), row.names=FALSE)
reductions <- c(cca='integrated.cca', rpca='integrated.rpca', harmony='harmony', mnn='integrated.mnn')
for (method in names(reductions)) {
  emb <- Embeddings(obj, reductions[[method]])
  stopifnot(ncol(emb)>=30)
  write.csv(emb[,1:30], file.path(out, paste0(method, '_embedding.csv')))
}
writeLines(capture.output(sessionInfo()), file.path(out, 'R_session.txt'))
writeLines(sprintf('cells=%d HVGs=%d dimensions=30', ncol(obj), length(features)), file.path(out,'complete.txt'))
cat('PBMC_EXPORT_COMPLETE', ncol(obj), length(features), '\n')
