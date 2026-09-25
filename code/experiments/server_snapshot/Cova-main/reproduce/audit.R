root <- normalizePath(commandArgs(trailingOnly=TRUE)[1])
work <- file.path(root, 'Cova-main/reproduction')
stages <- c('step01','step02','step03','hcl_metrics','step06','step07','step08','step09','step10','query_data','step11')
status <- lapply(stages, function(s) {
  exit <- file.path(work, 'status', paste0(s, '.exit'))
  blocked <- file.path(work, 'status', paste0(s, '.blocked'))
  started <- file.path(work, 'status', paste0(s, '.started'))
  state <- if (file.exists(exit)) {if (readLines(exit)[1] == '0') 'completed' else 'failed'} else if (file.exists(blocked)) 'blocked' else if (file.exists(started)) 'running' else 'not_started'
  data.frame(stage=s, status=state, log=file.path('logs', paste0(s, '.log')))
})
write.csv(do.call(rbind, status), file.path(work, 'status_summary.csv'), row.names=FALSE)
files <- list.files(work, recursive=TRUE, full.names=TRUE)
files <- files[grepl('\\.(rds|csv|pdf|png)$', files)]
info <- file.info(files)
write.csv(data.frame(file=files, bytes=info$size, modified=info$mtime), file.path(work, 'output_inventory.csv'), row.names=FALSE)
src <- list.files(file.path(root, 'Cova-main/src'), full.names=TRUE)
write.csv(data.frame(file=src, md5=unname(tools::md5sum(src))), file.path(work, 'source_checksums.csv'), row.names=FALSE)
writeLines(c(
  '# Reproduction Audit',
  'Process completion is not a claim that the published numbers or plots have been reproduced exactly.',
  'See status_summary.csv, output_inventory.csv and provenance/ for stage status, artifacts and executed code.',
  'PBMC step01 uses the installed pbmcsca data and local Azimuth reference with R 4.5.3; downstream stages use R 4.2.0.',
  'HCL matched evaluation uses the existing 12000-cell comparator object. The earlier 60000-cell Cova outputs are excluded.',
  'HCL tissue labels are adult liver / fetal brain, not fine cell-type ground truth.',
  'Step06 maps a query into a fixed reference and recomputes UMAP on concatenated PCs; it does not refit the Cova model on the query.',
  'Atlas sample/cell counts must be compared with the manuscript using step07_manifest.csv.',
  'Step09 retains official UMAP parameters and unseeded parallel fitting; layout is stochastic.',
  'Step11 recomputes the Fisher table from current results instead of the hard-coded paper numbers.',
  'No LLM API client or RAG orchestration implementation is present in the uploaded official scripts. LLM/RAG reproduction remains incomplete.',
  'Manual figure/table comparison and numeric agreement review remain pending.'
), file.path(work, 'AUDIT.md'))
