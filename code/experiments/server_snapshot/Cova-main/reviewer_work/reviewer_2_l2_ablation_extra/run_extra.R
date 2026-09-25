args <- commandArgs(trailingOnly=TRUE)
root <- normalizePath(args[1])
target <- if (length(args) >= 2) args[2] else 'both'
work <- file.path(root, 'Cova-main/reviewer_work/reviewer_2_l2_ablation_extra')
.libPaths(c('/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2', '/home/toolkit/local/lib64/R/library', .libPaths()))
suppressPackageStartupMessages(library(Seurat))
source(file.path(root, 'Cova-main/cova.R'))
dir.create(file.path(work, 'results'), recursive=TRUE, showWarnings=FALSE)

run_one <- function(dataset, input_list, cells, n_batches) {
  modes <- expand.grid(preL2=c(TRUE,FALSE), postL2=c(TRUE,FALSE), w=c(.3,.7), KEEP.OUT.ATTRS=FALSE, stringsAsFactors=FALSE)
  for (j in seq_len(nrow(modes))) {
    pre <- modes$preL2[j]; post <- modes$postL2[j]; w <- modes$w[j]
    mode_name <- paste0(dataset, '_pre', as.integer(pre), '_post', as.integer(post), '_w', gsub('\\.', '', as.character(w)))
    out <- file.path(work, 'results', paste0(mode_name, '.rds'))
    if (file.exists(out)) next
    calls <- 0L
    l2fun <- function(mat) {
      calls <<- calls + 1L
      use <- if (calls <= n_batches) pre else post
      if (!use) return(mat)
      mat / sqrt(rowSums(mat^2) + epsilon)
    }
    assign('.l2_norm', l2fun, envir=.GlobalEnv)
    set.seed(123)
    fit <- .pca_fit(input_list, weight=w, pc_num=30)
    emb <- fit$pca
    if (!is.null(cells)) rownames(emb) <- cells
    saveRDS(emb, out)
    write.csv(data.frame(dataset=dataset, preL2=pre, postL2=post, weight=w, cells=nrow(emb), dimensions=ncol(emb)),
              file.path(work, 'results', paste0(mode_name, '.csv')), row.names=FALSE)
    cat('DONE', mode_name, '\n'); flush.console()
  }
}

pbmc_obj <- readRDS(file.path(root, 'Cova-main/reproduction/rds/step02_allmethod_obj.rds'))
pbmc_inputs <- readRDS(file.path(root, 'Cova-main/reproduction/rds/step03_coval_input_list.rds'))
pbmc_map <- readRDS(file.path(root, 'Cova-main/reproduction/rds/step03_coval_map.rds'))[,2]
if (target %in% c('PBMC','both')) run_one('PBMC', pbmc_inputs, colnames(pbmc_obj)[pbmc_map], length(pbmc_inputs))
pan_obj <- readRDS(file.path(root, 'Cova-main/reviewer_work/reviewer_1a_state_of_art/results/pancreas_prepared_seurat.rds'))
pan_inputs <- readRDS(file.path(root, 'Cova-main/reviewer_work/reviewer_1a_state_of_art/results/cova_input_list.rds'))
if (target %in% c('pancreas','both')) run_one('pancreas', pan_inputs, colnames(pan_obj), length(pan_inputs))
write.csv(data.frame(status='complete', time=as.character(Sys.time())), file.path(work, 'results', 'embedding_summary.csv'), row.names=FALSE)
