# Portable entry point: Rscript evaluate_original_metrics.R job.json output.json
# The job supplies embedding/metadata paths, label columns and optional subset.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==2)
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(jsonlite))
here <- dirname(normalizePath(sub('^--file=', '', grep('^--file=', commandArgs(), value=TRUE))))
source(file.path(here,'original_evaluateMethod.R'))
job <- fromJSON(args[1])
meta <- read.csv(job$metadata,row.names=1,check.names=FALSE,stringsAsFactors=FALSE)
meta <- meta[,c(job$batch_column,job$type_column),drop=FALSE]
colnames(meta) <- c('Method','CellType')
emb <- as.matrix(read.csv(job$embedding,row.names=1,check.names=FALSE))
stopifnot(!anyDuplicated(rownames(meta)),!anyDuplicated(rownames(emb)),
          setequal(rownames(meta),rownames(emb)),all(is.finite(emb)),!anyNA(meta),
          nrow(emb)==job$cells,ncol(emb)==job$dimensions)
emb <- emb[rownames(meta),,drop=FALSE]
# Seurat requires one-based dimension names; coordinate values are unchanged.
colnames(emb) <- paste0('DR_',seq_len(ncol(emb)))
if (identical(job$subset,'shared')) {
    coverage <- table(meta$CellType,meta$Method)
    shared <- rownames(coverage)[rowSums(coverage>0)==ncol(coverage)]
    keep <- meta$CellType %in% shared
    meta <- meta[keep,,drop=FALSE];emb <- emb[keep,,drop=FALSE]
    stopifnot(nrow(emb)>90,length(shared)>1)
}
counts <- Matrix::sparseMatrix(i=rep(1:2,nrow(meta)),j=rep(seq_len(nrow(meta)),each=2),x=1,
                              dims=c(2,nrow(meta)),dimnames=list(c('placeholder1','placeholder2'),rownames(meta)))
obj <- CreateSeuratObject(counts=counts,meta.data=meta)
x <- evaluateMethod(obj,emb)
result <- list(iLISI=unname(x$lisi_batch),cLISI=unname(x$lisi_celltype),
               ASW_batch=unname(x$asw_batch),ASW_celltype=unname(x$asw_celltype),
               cells=nrow(emb),dimensions=ncol(emb))
stopifnot(all(is.finite(unlist(result))))
write_json(result,args[2],pretty=TRUE,auto_unbox=TRUE,digits=16)
