args <- commandArgs(trailingOnly=TRUE)
jobs <- read.csv(args[1], stringsAsFactors=FALSE)
if (length(args)>1) jobs <- tail(jobs, as.integer(args[2]))
suppressPackageStartupMessages(library(uwot))
for (i in seq_len(nrow(jobs))) {
  job <- jobs[i,]
  if (file.exists(job$output)) next
  cat('START_UMAP', job$dataset, job$method, format(Sys.time()), '\n')
  x <- read.csv(job$input, row.names=1, check.names=FALSE)
  set.seed(42)
  # Match the author's Seurat defaults: 30 neighbors, cosine, min_dist=0.3.
  embedding <- uwot::umap(as.matrix(x), n_neighbors=30, n_components=2,
       metric='cosine', min_dist=0.3, spread=1, n_threads=4,
       n_sgd_threads=1, verbose=FALSE, fast_sgd=FALSE)
  write.csv(data.frame(cell=rownames(x), UMAP1=embedding[,1], UMAP2=embedding[,2]),
            paste0(job$output,'.tmp'), row.names=FALSE)
  stopifnot(file.rename(paste0(job$output,'.tmp'),job$output))
  cat('DONE_UMAP',job$dataset,job$method,format(Sys.time()),'\n')
}
writeLines(capture.output(sessionInfo()), file.path(dirname(args[1]),'umap_R_session.txt'))
