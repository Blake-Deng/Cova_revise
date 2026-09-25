args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) >= 4)
root <- normalizePath(args[1])
dataset <- args[2]
pre <- as.logical(as.integer(args[3]))
post <- as.logical(as.integer(args[4]))
smoke <- length(args) >= 5 && args[5] == 'smoke'
stopifnot(dataset %in% c('PBMC', 'pancreas'), !is.na(pre), !is.na(post))
work <- file.path(root, 'Cova-main/reviewer_work/reviewer_2_l2_sweep_11')
outdir <- file.path(work, if (smoke) 'smoke' else 'results')
dir.create(outdir, recursive=TRUE, showWarnings=FALSE)
.libPaths(c('/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2', '/home/toolkit/local/lib64/R/library', .libPaths()))
source(file.path(root, 'Cova-main/cova.R'))
input_file <- if (dataset == 'PBMC') {
  file.path(root, 'Cova-main/reproduction/rds/step03_coval_input_list.rds')
} else {
  file.path(root, 'Cova-main/reviewer_work/reviewer_1a_state_of_art/results/cova_input_list.rds')
}
cat(format(Sys.time()), 'READ_INPUT', dataset, '\n'); flush.console()
input_list <- readRDS(input_file)
cells <- unlist(lapply(input_list, function(x) colnames(x$scale.data)), use.names=FALSE)
stopifnot(!anyDuplicated(cells), length(cells) == if (dataset == 'PBMC') 10434 else 16382)
n_batches <- length(input_list)
weights <- if (smoke) .5 else c(0, .2, .4, .6, .8, .9)
for (w in weights) {
  tag <- sprintf('%s_pre%d_post%d_w%02d', dataset, pre, post, round(10*w))
  csv <- file.path(outdir, paste0(tag, '.emb.csv'))
  done <- file.path(outdir, paste0(tag, '.done.csv'))
  if (!smoke && file.exists(csv) && file.exists(done)) {
    cat('SKIP_COMPLETE', tag, '\n'); next
  }
  calls <- 0L
  l2fun <- function(mat) {
    calls <<- calls + 1L
    use <- if (calls <= n_batches) pre else post
    if (!use) return(mat)
    mat / sqrt(rowSums(mat^2) + epsilon)
  }
  assign('.l2_norm', l2fun, envir=.GlobalEnv)
  cat(format(Sys.time()), 'START', tag, '\n'); flush.console()
  set.seed(123)
  emb <- .pca_fit(input_list, weight=w, pc_num=30)$pca
  stopifnot(calls == 2*n_batches, nrow(emb) == length(cells), ncol(emb) == 30, all(is.finite(emb)))
  rownames(emb) <- cells
  if (smoke) {
    old <- file.path(root, 'Cova-main/reviewer_work/reviewer_2_l2_ablation/results', paste0(tag, '.emb.csv'))
    ref <- read.csv(old, row.names='cell', check.names=FALSE)
    stopifnot(identical(cells, rownames(ref)))
    max_abs_error <- max(abs(emb-as.matrix(ref)))
    relative_error <- sqrt(sum((emb-as.matrix(ref))^2) / sum(as.matrix(ref)^2))
    cat('SMOKE_COMPARISON', dataset, 'max_abs_error', max_abs_error, 'relative_error', relative_error, '\n')
    stopifnot(max_abs_error < 1e-7, relative_error < 1e-7)
    write.csv(data.frame(dataset=dataset, cells=nrow(emb), dimensions=ncol(emb), max_abs_error=max_abs_error,
                        relative_error=relative_error, status='PASS', reference=old),
              file.path(outdir, paste0(dataset, '_comparison.csv')), row.names=FALSE)
  }
  saveRDS(emb, file.path(outdir, paste0(tag, '.rds')))
  write.csv(data.frame(cell=cells, as.data.frame(emb)), paste0(csv, '.tmp'), row.names=FALSE)
  stopifnot(file.rename(paste0(csv, '.tmp'), csv))
  write.csv(data.frame(dataset=dataset, preL2=as.integer(pre), postL2=as.integer(post), weight=w,
                      cells=nrow(emb), dimensions=ncol(emb), seed=123, l2_calls=calls,
                      input_file=input_file, status='complete', completed=as.character(Sys.time())),
            done, row.names=FALSE)
  cat(format(Sys.time()), 'DONE', tag, '\n'); flush.console()
}
