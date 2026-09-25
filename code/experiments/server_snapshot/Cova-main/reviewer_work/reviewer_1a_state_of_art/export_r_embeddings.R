args <- commandArgs(trailingOnly=TRUE)
work <- normalizePath(args[1])
files <- c('cca','rpca','harmony','mnn','cova')
for (name in files) {
  p <- file.path(work,'results',paste0(name,'_embedding.rds'))
  if (!file.exists(p)) stop('missing ',p)
  x <- readRDS(p)
  write.csv(x, file.path(work,'results',paste0(name,'_embedding.csv')), quote=FALSE)
}
cat('EXPORTED_R_EMBEDDINGS',format(Sys.time()),'\n')
