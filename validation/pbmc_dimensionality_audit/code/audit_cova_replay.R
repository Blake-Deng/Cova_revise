# Audit the exact comparator used by the packaged Cova replay.
# Cova CSVs are stored in batch order; compare cell IDs before reordering.
options(digits=17)
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(jsonlite))
root <- normalizePath('.')
work <- file.path(root,'Cova-main/reviewer_work/pbmc_score_audit_20260922')
repro <- file.path(root,'Cova-main/reproduction')
revision <- file.path(root,'Cova-main/reviewer_work/original_metrics_20260920')
source(file.path(work,'validation/author_evaluateMethod.R'))
obj <- readRDS(file.path(repro,'rds/step02_allmethod_obj.rds'))
metric_map <- c(lisi_batch='iLISI',lisi_celltype='cLISI',asw_batch='ASW_batch',asw_celltype='ASW_celltype')
# Cova replay provenance: separately compare the revision checkpoint to the September 5 reproduction.
job <- fromJSON(file.path(revision,'jobs/PBMC_pre1_post1_w05.json'))
csv <- as.matrix(read.csv(job$embedding,row.names=1,check.names=FALSE))
cmeta <- read.csv(job$metadata,row.names=1,check.names=FALSE)
original_cell_order_equal <- identical(rownames(csv),colnames(obj))
stopifnot(setequal(rownames(csv),colnames(obj)),setequal(rownames(cmeta),colnames(obj)),
          !anyDuplicated(rownames(csv)),!anyDuplicated(rownames(cmeta)))
csv <- csv[colnames(obj),,drop=FALSE]
cmeta <- cmeta[colnames(obj),,drop=FALSE]
stopifnot(
          identical(as.character(cmeta$Method),as.character(obj$Method)),
          identical(as.character(cmeta$CellType),as.character(obj$CellType)))
clist <- readRDS(file.path(repro,'rds/step03_coval_result_list.rds'))
cmap <- readRDS(file.path(repro,'rds/step03_coval_map.rds'))
old <- clist[[6]]$pca[cmap[,2],]
current <- fromJSON(file.path(revision,'results/PBMC_pre1_post1_w05.json'))
replay <- fromJSON(file.path(root,'draft/response_letter_20260920_original_metrics/validation/packaged_replay_PBMC_cova.json'))
csaved <- readRDS(file.path(repro,'rds/step03_evaluate_coval_list.rds'))[[6]]
crows <- lapply(names(metric_map),function(k) data.frame(metric=k,
 saved_20260905=unname(csaved[[k]]),current_20260920=unname(current[[metric_map[[k]]]]),
 packaged_replay=unname(replay[[metric_map[[k]]]]),
 revision_minus_saved=unname(current[[metric_map[[k]]]])-unname(csaved[[k]])))
write.csv(do.call(rbind,crows),file.path(work,'results/cova_replay_scope.csv'),row.names=FALSE)
write_json(list(weight=0.5,dimensions=ncol(csv),cells=nrow(csv),
               same_cell_set=TRUE,original_cell_order_equal=original_cell_order_equal,
               labels_equal_after_cell_id_alignment=TRUE,
               max_abs_revision_embedding_vs_20260905=max(abs(csv-old)),
               root_mean_square_coordinate_difference=sqrt(mean((csv-old)^2)),
               exact_revision_metric_replay=all(sapply(metric_map,function(k) identical(replay[[k]],current[[k]]))),
               current_job=job),file.path(work,'validation/cova_replay_scope.json'),
           pretty=TRUE,auto_unbox=TRUE,digits=17)
# Evaluate the historical Cova coordinates, and the revision coordinates aligned to the same cell order.
for (condition in c('saved_cova_w05','revision_cova_w05_aligned')) {
 x <- if (condition=='saved_cova_w05') old else csv
 colnames(x) <- paste0('DR_',seq_len(ncol(x)))
 value <- evaluateMethod(obj,x)
 write_json(value,file.path(work,paste0('results/',condition,'.json')),pretty=TRUE,auto_unbox=TRUE,digits=17)
}
capture.output(sessionInfo(),file=file.path(work,'validation/R_sessionInfo.txt'))
cat('COMPLETED: Cova replay provenance.\n')
