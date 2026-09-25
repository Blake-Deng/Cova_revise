args <- commandArgs(trailingOnly=TRUE)
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(jsonlite))
root <- normalizePath(file.path(dirname(sub('^--file=', '', grep('^--file=', commandArgs(), value=TRUE))), '../../../..'))
work <- file.path(root, 'Cova-main/reviewer_work/original_metrics_20260920')
source_file <- file.path(root, 'Cova-main/src/step03_pbmcsca_coval.R')
# Evaluate ONLY the original function definition, not the data-generation script.
exprs <- parse(source_file)
definition <- Filter(function(e) is.call(e) && is.symbol(e[[1]]) && as.character(e[[1]]) %in% c('<-', '=') && identical(e[[2]], as.name('evaluateMethod')), as.list(exprs))
stopifnot(length(definition)==1)
eval(definition[[1]])

placeholder <- function(meta) {
  counts <- Matrix::sparseMatrix(i=rep(1:2,nrow(meta)),j=rep(seq_len(nrow(meta)),each=2),x=1,
                               dims=c(2,nrow(meta)),dimnames=list(c('placeholder1','placeholder2'),rownames(meta)))
  CreateSeuratObject(counts=counts,meta.data=meta)
}
pack <- function(x) list(iLISI=unname(x$lisi_batch),cLISI=unname(x$lisi_celltype),
                        ASW_batch=unname(x$asw_batch),ASW_celltype=unname(x$asw_celltype))
if (args[1]=='smoke') {
  obj <- readRDS(file.path(root,'Cova-main/reproduction/rds/step02_allmethod_obj.rds'))
  results <- readRDS(file.path(root,'Cova-main/reproduction/rds/step03_coval_result_list.rds'))
  map <- readRDS(file.path(root,'Cova-main/reproduction/rds/step03_coval_map.rds'))
  old <- readRDS(file.path(root,'Cova-main/reproduction/rds/step03_evaluate_coval_list.rds'))[[6]]
  emb <- results[[6]]$pca[map[,2],,drop=FALSE]
  rownames(emb) <- colnames(obj)
  idx <- seq_len(450)
  a <- pack(evaluateMethod(subset(obj,cells=colnames(obj)[idx]),emb[idx,,drop=FALSE]))
  b <- pack(evaluateMethod(placeholder(obj@meta.data[idx,c('Method','CellType')]),emb[idx,,drop=FALSE]))
  stopifnot(max(abs(unlist(a)-unlist(b)))<1e-10)
  now <- pack(evaluateMethod(placeholder(obj@meta.data[,c('Method','CellType')]),emb))
  delta <- max(abs(unlist(now)-unlist(pack(old))))
  stopifnot(delta<1e-8)
  revision <- as.matrix(read.csv(file.path(root,'Cova-main/reviewer_work/reviewer_2_l2_ablation/results/PBMC_pre1_post1_w05.emb.csv'),row.names=1,check.names=FALSE))
  maxdiff <- max(abs(revision[rownames(emb),]-emb))
  versions <- sapply(c('Seurat','SeuratIntegrate','lisi','Rfast','cluster'),function(x) as.character(packageVersion(x)))
  write_json(list(status='passed',historical=pack(old),recomputed=now,max_score_difference=delta,
                  placeholder_difference=max(abs(unlist(a)-unlist(b))),
                  revision_embedding_max_abs_difference=maxdiff,packages=as.list(versions),R=R.version.string),
             file.path(work,'validation/smoke.json'),pretty=TRUE,auto_unbox=TRUE,digits=16)
  capture.output(SeuratIntegrate::ScoreASW,file=file.path(work,'validation/ScoreASW_function.txt'))
  capture.output(lisi::compute_lisi,file=file.path(work,'validation/compute_lisi_function.txt'))
  capture.output(sessionInfo(),file=file.path(work,'validation/R_sessionInfo.txt'))
  writeLines(deparse(definition[[1]]),file.path(work,'validation/original_evaluateMethod.R'))
  cat('SMOKE PASSED; historical score difference',delta,'; revision embedding difference',maxdiff,'\n')
} else {
  job <- fromJSON(args[1])
  meta <- read.csv(job$metadata,row.names=1,check.names=FALSE,stringsAsFactors=FALSE)
  meta <- meta[,c(job$batch_column,job$type_column),drop=FALSE]
  colnames(meta) <- c('Method','CellType')
  emb <- as.matrix(read.csv(job$embedding,row.names=1,check.names=FALSE))
  stopifnot(!anyDuplicated(rownames(meta)),!anyDuplicated(rownames(emb)),
            setequal(rownames(emb),rownames(meta)),ncol(emb)==job$dimensions,
            nrow(emb)==job$cells,all(is.finite(emb)),!anyNA(meta))
  emb <- emb[rownames(meta),,drop=FALSE]
  shared <- character()
  if (job$subset=='shared') {
    coverage <- table(meta$CellType,meta$Method)
    shared <- rownames(coverage)[rowSums(coverage>0)==ncol(coverage)]
    keep <- meta$CellType %in% shared
    meta <- meta[keep,,drop=FALSE]; emb <- emb[keep,,drop=FALSE]
    stopifnot(nrow(meta)>90,length(shared)>1)
  }
  t <- proc.time()[3]
  cat(format(Sys.time()),'START',job$id,nrow(emb),ncol(emb),'\n')
  scores <- pack(evaluateMethod(placeholder(meta),emb))
  stopifnot(all(is.finite(unlist(scores))),scores$iLISI>=1-1e-8,scores$cLISI>=1-1e-8,
            scores$ASW_batch>=0,scores$ASW_batch<=1,scores$ASW_celltype>=0,scores$ASW_celltype<=1)
  result <- c(list(id=job$id,provenance=job$provenance,cells=nrow(emb),dimensions=ncol(emb),
                   shared_celltypes=shared,seconds=unname(proc.time()[3]-t)),scores)
  tmp <- paste0(job$output,'.tmp');write_json(result,tmp,pretty=TRUE,auto_unbox=TRUE,digits=16)
  stopifnot(file.rename(tmp,job$output))
  cat(format(Sys.time()),'COMPLETE',job$id,'\n')
}
