args <- commandArgs(trailingOnly=TRUE)
work <- normalizePath(args[1])
files <- list.files(file.path(work, 'results'), pattern='^(PBMC|pancreas)_.*\\.rds$', full.names=TRUE)
repo <- normalizePath(file.path(work, '../..'))
input_files <- c(PBMC=file.path(repo, 'reproduction/rds/step03_coval_input_list.rds'),
                 pancreas=file.path(repo, 'reviewer_work/reviewer_1a_state_of_art/results/cova_input_list.rds'))
cell_ids <- lapply(input_files, function(f) {
  inputs <- readRDS(f)
  unlist(lapply(inputs, function(x) colnames(x$scale.data)), use.names=FALSE)
})
for (f in files) {
  emb <- readRDS(f)
  out <- sub('\\.rds$', '.emb.csv', f)
  dataset <- sub('_.*', '', basename(f))
  ids <- cell_ids[[dataset]]
  stopifnot(length(ids) == nrow(emb), !anyDuplicated(ids))
  # .pca_fit stacks batches in input_list order; RDS row names were not reliable.
  write.csv(data.frame(cell=ids, as.data.frame(emb)), paste0(out, '.tmp'), row.names=FALSE)
  stopifnot(file.rename(paste0(out, '.tmp'), out))
  cat('EXPORTED', basename(out), nrow(emb), ncol(emb), '\n')
}
