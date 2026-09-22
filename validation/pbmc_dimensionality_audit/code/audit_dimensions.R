# Controlled audit: fixed fitted coordinates and labels; vary only evaluated dimensions.
# Run from the Feng_bioinformatics workspace root.
options(digits=17)
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(jsonlite))
root <- normalizePath('.')
work <- file.path(root, 'Cova-main/reviewer_work/pbmc_score_audit_20260922')
dir.create(file.path(work, 'results'), recursive=TRUE, showWarnings=FALSE)
dir.create(file.path(work, 'validation'), recursive=TRUE, showWarnings=FALSE)
repro <- file.path(root, 'Cova-main/reproduction')
revision <- file.path(root, 'Cova-main/reviewer_work/original_metrics_20260920')
input <- file.path(root, 'Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input')
author <- file.path(root, 'Cova-main/src/step03_pbmcsca_coval.R')
# Extract only the author's evaluator; do not execute the analysis script.
expressions <- parse(author)
fun <- Filter(function(e) is.call(e) && is.symbol(e[[1]]) && as.character(e[[1]]) %in% c('<-', '=') &&
              identical(e[[2]], as.name('evaluateMethod')), as.list(expressions))
stopifnot(length(fun)==1)
eval(fun[[1]])
writeLines(deparse(fun[[1]]), file.path(work, 'validation/author_evaluateMethod.R'))
obj <- readRDS(file.path(repro,'rds/step02_allmethod_obj.rds'))
saved <- readRDS(file.path(repro,'rds/step03_evaluate_all_list.rds'))
meta <- read.csv(file.path(input,'metadata.csv'),row.names=1,check.names=FALSE)
stopifnot(identical(rownames(meta),colnames(obj)),
          identical(as.character(meta$Method),as.character(obj$Method)),
          identical(as.character(meta$CellType),as.character(obj$CellType)))
reds <- c(cca='integrated.cca',rpca='integrated.rpca',harmony='harmony',mnn='integrated.mnn')
metric_map <- c(lisi_batch='iLISI',lisi_celltype='cLISI',asw_batch='ASW_batch',asw_celltype='ASW_celltype')
checks <- lapply(names(reds),function(m) {
 e <- Embeddings(obj,reds[[m]])
 csv <- as.matrix(read.csv(file.path(input,paste0(m,'_embedding.csv')),row.names=1,check.names=FALSE))
 stopifnot(ncol(e)==50,ncol(csv)==30,identical(rownames(e),rownames(csv)))
 list(method=m,reduction=unname(reds[[m]]),cells=nrow(e),stored_dimensions=ncol(e),
      current_dimensions=ncol(csv),same_cell_order=TRUE,same_batch_labels=TRUE,
      same_type_labels=TRUE,max_abs_csv_vs_rds_first30=max(abs(csv-e[,1:30])),
      rds_path=file.path(repro,'rds/step02_allmethod_obj.rds'),
      current_csv_path=file.path(input,paste0(m,'_embedding.csv')))
})
write_json(checks,file.path(work,'validation/input_identity.json'),pretty=TRUE,auto_unbox=TRUE,digits=17)
versions <- sapply(c('Seurat','SeuratObject','lisi','SeuratIntegrate','Rfast','RANN','cluster','Matrix'),
                   function(p) as.character(packageVersion(p)))
write_json(as.list(versions),file.path(work,'validation/package_versions.json'),pretty=TRUE,auto_unbox=TRUE)
writeLines(c(capture.output(formals(lisi::compute_lisi)),capture.output(lisi::compute_lisi),
             capture.output(SeuratIntegrate::ScoreASW)),file.path(work,'validation/evaluation_function_details.txt'))
res <- parallel::mclapply(names(reds),function(m) {
 e <- Embeddings(obj,reds[[m]])
 csv <- as.matrix(read.csv(file.path(input,paste0(m,'_embedding.csv')),row.names=1,check.names=FALSE))
 current <- fromJSON(file.path(revision,paste0('results/PBMC_',m,'.json')))
 out <- list()
 for (condition in c('stored_full50','stored_first30','exported_csv30')) {
   x <- switch(condition,stored_full50=e,stored_first30=e[,1:30],exported_csv30=csv)
   colnames(x) <- paste0('DR_',seq_len(ncol(x)))
   start <- proc.time()[['elapsed']]
   value <- evaluateMethod(obj,x)
   rows <- lapply(names(metric_map),function(k) data.frame(method=m,condition=condition,
     evaluated_dimensions=ncol(x),metric=k,value=unname(value[[k]]),
     saved_20260905_full50=unname(saved[[m]][[k]]),
     current_20260920_30=unname(current[[metric_map[[k]]]]),stringsAsFactors=FALSE))
   out[[condition]] <- do.call(rbind,rows)
   write_json(list(method=m,condition=condition,dimensions=ncol(x),metrics=value,
                   elapsed_seconds=proc.time()[['elapsed']]-start),
              file.path(work,paste0('results/',m,'_',condition,'.json')),
              pretty=TRUE,auto_unbox=TRUE,digits=17)
 }
 do.call(rbind,out)
},mc.cores=4,mc.preschedule=FALSE,mc.set.seed=FALSE)
stopifnot(!any(vapply(res,inherits,logical(1),'try-error')))
out <- do.call(rbind,res)
write.csv(out,file.path(work,'results/baseline_controlled_rescoring.csv'),row.names=FALSE)

capture.output(sessionInfo(),file=file.path(work,'validation/baseline_R_sessionInfo.txt'))
cat('COMPLETED: controlled baseline rescoring.\n')
