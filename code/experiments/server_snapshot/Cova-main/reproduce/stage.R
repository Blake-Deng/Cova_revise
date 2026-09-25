args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 2L)
stage <- args[1]
root <- normalizePath(args[2])
work <- file.path(root, 'Cova-main/reproduction')
dir.create(work, recursive=TRUE, showWarnings=FALSE)
setwd(work)
for (d in c('rds', 'pdf', 'inputs', 'provenance')) dir.create(d, showWarnings=FALSE)
options(future.globals.maxSize=150e9, warn=1)
set.seed(123)
suppressPackageStartupMessages(library(Seurat))
atlas <- '/home/database/data/atlas/HCL_2020_analysis/step02_go_out'
official <- file.path(root, 'Cova-main')
source(file.path(official, 'cova.R'))
writeLines(capture.output(sessionInfo()), file.path('provenance', paste0(stage, '_session_start.txt')))

# Adapt parsed calls, keeping the supplied source files intact.
adapt <- function(x) {
  if (!is.call(x)) return(x)
  if (identical(x[[1]], as.name('setwd'))) return(quote(invisible(NULL)))
  if (identical(x[[1]], quote(reticulate::use_python))) {
    return(quote(reticulate::use_python(Sys.getenv('RETICULATE_PYTHON'), required=TRUE)))
  }
  if (identical(x[[1]], as.name('source')) && is.character(x[[2]]) && x[[2]] %in% c('cova.R','coval.R')) {
    x[[2]] <- file.path(official, 'cova.R')
  }
  if (identical(x[[1]], as.name('RunAzimuth'))) {
    x[[1]] <- as.name('run_azimuth_cached')
    x$reference <- '/home/toolkit/local_r453/lib64/R/library/pbmcref.SeuratData/azimuth'
  }
  if (identical(x[[1]], as.name('LoadData')) && identical(x[[2]], 'pbmcsca')) {
    return(quote({
      data('pbmcsca', package='pbmcsca.SeuratData')
      SeuratObject::UpdateSeuratObject(pbmcsca)
    }))
  }
  for (i in seq_along(x)[-1]) {
    if (identical(x[[i]], quote(expr=))) next
    x[[i]] <- adapt(x[[i]])
  }
  x
}
run_azimuth_cached <- function(...) {
  table <- normalizePath('inputs/homologs.rds', mustWork=TRUE)
  readRDS(table)
  fn <- get('RunAzimuth.Seurat', asNamespace('Azimuth'))
  replace_url <- function(x) {
    if (is.character(x) && length(x) == 1 && identical(x, 'https://seurat.nygenome.org/azimuth/references/homologs.rds')) return(table)
    if (is.call(x)) for (i in seq_along(x)) {
      if (identical(x[[i]], quote(expr=))) next
      x[[i]] <- replace_url(x[[i]])
    }
    x
  }
  body(fn) <- replace_url(body(fn))
  fn(...)
}
run_official <- function(filename) {
  code <- parse(file.path(official, 'src', filename))
  code <- as.expression(lapply(code, adapt))
  writeLines(vapply(code, function(x) paste(deparse(x), collapse='\n'), ''),
             file.path('provenance', paste0(stage, '_executed.R')))
  eval(code, envir=.GlobalEnv)
}

if (stage == 'step01') {
  run_official('step01_pbmcsca_prepare.R')
} else if (stage == 'step02') {
  run_official('step02_pbmcsca_otherTools.R')
} else if (stage == 'step03') {
  run_official('step03_pbmcsca_coval.R')
} else if (stage == 'step06') {
  run_official('step06_hcl_liverAndBrain_cova_add.R')
  stopifnot(all(is.finite(new_pca)), all(is.finite(new_umap)), nrow(new_pca) == ncol(new_scale.data))
  saveRDS(list(pca=new_pca, umap=new_umap, cells=colnames(new_scale.data)), 'rds/step06_query.rds')
} else if (stage == 'step07') {
  files <- sort(list.files(atlas, pattern='_seurat\\.rds$', full.names=TRUE))
  stopifnot(length(files) > 1)
  saveRDS(files, 'rds/step07_seurat_files.rds')
  manifest <- lapply(seq_along(files), function(i) {
    cat('PREPARE', i, '/', length(files), files[i], '\n')
    obj <- readRDS(files[i])
    input <- .seurat2input(obj)
    cells <- colnames(input$scale.data)
    stopifnot(length(cells) > 1, !anyDuplicated(cells), all(is.finite(input$loadings)))
    labels <- obj$clusters[match(cells, colnames(obj))]
    stopifnot(length(labels) == length(cells), !anyNA(labels))
    input_file <- file.path('inputs', paste0(basename(files[i]), '.input.rds'))
    label_file <- paste0(input_file, '.labels.rds')
    saveRDS(input, input_file)
    saveRDS(data.frame(cell=cells, cluster=as.character(labels)), label_file)
    data.frame(source=files[i], input=input_file, labels=label_file, cells=length(cells),
               genes=nrow(input$scale.data), pcs=ncol(input$loadings))
  })
  write.csv(do.call(rbind, manifest), 'rds/step07_manifest.csv', row.names=FALSE)
} else if (stage == 'step08') {
  manifest <- read.csv('rds/step07_manifest.csv')
  input_list <- lapply(manifest$input, readRDS)
  started <- proc.time()
  result <- .pca_fit(input_list, weight=.1, pc_num=150)
  stopifnot(nrow(result$pca) == sum(manifest$cells), all(is.finite(result$pca)))
  write.csv(as.data.frame(as.list(proc.time()-started)), 'rds/step08_elapsed.csv', row.names=FALSE)
  saveRDS(result, 'rds/step08_all.rds')
  saveRDS(result[c('target_op','rot')], 'rds/step08_all_fastload.rds')
  write.table(result$pca, 'rds/step08_all_pca.csv', sep=',', row.names=FALSE, col.names=FALSE, quote=FALSE)
} else if (stage == 'step10') {
  manifest <- read.csv('rds/step07_manifest.csv')
  labels <- lapply(manifest$labels, readRDS)
  clst <- unlist(lapply(labels, `[[`, 'cluster'), use.names=FALSE)
  result <- readRDS('rds/step08_all.rds')
  stopifnot(length(clst) == nrow(result$pca), identical(as.integer(manifest$cells), vapply(labels, nrow, 0L)))
  # rowsum avoids materializing a list of every cluster's full PC matrix.
  sums <- rowsum(result$pca, clst, reorder=TRUE)
  counts <- table(clst)[rownames(sums)]
  ref <- .l2_norm(sweep(sums, 1, as.numeric(counts), '/'))
  saveRDS(lapply(labels, `[[`, 'cluster'), 'rds/step10_clst_list.rds')
  saveRDS(ref, 'rds/step10_hcl_clst_pca_l2.rds')
} else if (stage == 'step11') {
  # The paper's contingency table was hard-coded; recompute it from this run.
  code <- parse(file.path(official, 'src/step11_ai_hcl_query.R'))
  code <- lapply(code, adapt)
  for (x in code) {
    if (is.call(x) && identical(x[[1]], as.name('fisher.test'))) next
    eval(x, envir=.GlobalEnv)
  }
  table <- matrix(c(sum(has_brain), sum(!has_brain),
                    sum(all_has_brain)-sum(has_brain), sum(!all_has_brain)-sum(!has_brain)), nrow=2)
  stopifnot(all(table >= 0))
  saveRDS(list(query_pca=this_pca, neighbors=this_nn, clusters=clstnum,
               contingency=table, fisher=fisher.test(table)), 'rds/step11_query_results.rds')
} else stop('Unknown stage: ', stage)
writeLines(capture.output(sessionInfo()), file.path('provenance', paste0(stage, '_session_end.txt')))
cat('COMPLETED', stage, format(Sys.time()), '\n')
