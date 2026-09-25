#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly=TRUE)
ROOT <- normalizePath(if (length(args)) args[[1]] else ".", mustWork=TRUE)
PACK <- file.path(ROOT, "Cova-main/reviewer_work/Cova_revision_review_pack_20260907")
INPUT <- file.path(ROOT, "Cova-main/reviewer_work/reviewer_1b_matched_overlap/full")
OUT <- file.path(ROOT, "Cova-main/reviewer_work/editable_figures_20260911_v2/assets")
dir.create(OUT, recursive=TRUE, showWarnings=FALSE)
source(file.path(PACK, "code/author_templates.R"))
stopifnot(requireNamespace("uwot", quietly=TRUE))

methods <- c("cova", "cca", "rpca", "harmony", "mnn", "scvi", "scanorama", "pca")
scenarios <- c("full", "controlled")
metadata <- setNames(lapply(scenarios, function(scenario) {
  x <- read.csv(file.path(INPUT, scenario, "input/metadata.csv"),
                stringsAsFactors=FALSE, check.names=FALSE)
  stopifnot(!anyDuplicated(x$cell), !anyNA(x$tech), !anyNA(x$celltype))
  x
}), scenarios)

# Use the author's categorical palette consistently in both input scenarios.
palettes <- list()
for (key in c("batch", "celltype")) {
  column <- if (key == "batch") "tech" else "celltype"
  labels <- sort(unique(unlist(lapply(metadata, `[[`, column))))
  stopifnot(length(labels) <= length(base_palette))
  palettes[[key]] <- setNames(base_palette[seq_along(labels)], labels)
}
legends <- do.call(rbind, lapply(scenarios, function(scenario) do.call(rbind,
  lapply(names(palettes), function(key) data.frame(dataset=scenario, key=key,
    label=names(palettes[[key]]), color=unname(palettes[[key]]),
    stringsAsFactors=FALSE)))))
write.csv(legends, file.path(OUT, "UMAP_legends.csv"), row.names=FALSE)

jobs <- expand.grid(method=methods, scenario=scenarios, stringsAsFactors=FALSE)
run_job <- function(i) {
  scenario <- jobs$scenario[[i]]
  method <- jobs$method[[i]]
  start <- Sys.time()
  meta <- metadata[[scenario]]
  embedding_path <- file.path(INPUT, scenario, "methods", method, "embedding.csv")
  embedding <- read.csv(embedding_path, stringsAsFactors=FALSE, check.names=FALSE)
  stopifnot(identical(embedding$cell, meta$cell), ncol(embedding) == 51L)
  mat <- as.matrix(embedding[, -1, drop=FALSE])
  stopifnot(is.numeric(mat), all(is.finite(mat)))
  coordinate_file <- paste0("UMAP_", scenario, "_", method, ".csv")
  coordinate_path <- file.path(OUT, coordinate_file)
  if (file.exists(coordinate_path)) {
    saved <- read.csv(coordinate_path, stringsAsFactors=FALSE)
    stopifnot(identical(saved$cell, meta$cell))
    xy <- as.matrix(saved[, c("UMAP1", "UMAP2")])
  } else {
    set.seed(42)
    xy <- uwot::umap(mat, n_neighbors=30, n_components=2, metric="cosine",
      min_dist=0.3, spread=1, n_threads=2, n_sgd_threads=1,
      verbose=FALSE, ret_model=FALSE)
    stopifnot(nrow(xy) == nrow(meta), ncol(xy) == 2L, all(is.finite(xy)))
    write.csv(data.frame(cell=meta$cell, UMAP1=xy[, 1], UMAP2=xy[, 2]),
      coordinate_path, row.names=FALSE)
  }
  stopifnot(all(is.finite(xy)))
  set.seed(123)
  draw_order <- sample(seq_len(nrow(xy)))
  xy <- xy[draw_order, , drop=FALSE]
  span <- max(diff(range(xy[, 1])), diff(range(xy[, 2]))) * 1.06
  center <- c(mean(range(xy[, 1])), mean(range(xy[, 2])))
  stopifnot(span > 0)
  manifest <- list()
  for (key in names(palettes)) {
    column <- if (key == "batch") "tech" else "celltype"
    colors <- unname(palettes[[key]][meta[[column]][draw_order]])
    stopifnot(!anyNA(colors))
    filename <- paste0(scenario, "_", method, "_", key, ".png")
    pdf_file <- tempfile(fileext=".pdf")
    pdf(pdf_file, width=4, height=4, bg="white", useDingbats=FALSE)
    par(mar=c(0, 0, 0, 0), xaxs="i", yaxs="i", bg="white")
    call <- umap_template
    call[[2]] <- quote(xy)
    call$col <- quote(colors)
    call$main <- ""
    call$xlab <- ""
    call$ylab <- ""
    call$axes <- FALSE
    call$ann <- FALSE
    call$asp <- 1
    call$xlim <- center[[1]] + c(-0.5, 0.5) * span
    call$ylim <- center[[2]] + c(-0.5, 0.5) * span
    eval(call)
    dev.off()
    status <- system2("pdftoppm", c("-singlefile", "-r", "200", "-png",
      shQuote(pdf_file), shQuote(file.path(OUT, sub("\\.png$", "", filename)))))
    stopifnot(status == 0, file.exists(file.path(OUT, filename)))
    unlink(pdf_file)
    manifest[[key]] <- data.frame(dataset=scenario, method=method, key=key,
      file=filename, cells=nrow(meta), dimensions=ncol(mat), coordinates=coordinate_file,
      umap_seed=42, metric="cosine", n_neighbors=30, min_dist=0.3, spread=1,
      n_threads=2, n_sgd_threads=1, draw_order_seed=123, pch=16, cex=0.5,
      pixels=800, elapsed_seconds=as.numeric(difftime(Sys.time(), start, units="secs")),
      embedding_md5=unname(tools::md5sum(embedding_path)),
      uwot_version=as.character(packageVersion("uwot")), stringsAsFactors=FALSE)
  }
  message("Completed ", scenario, "/", method, " in ",
    round(as.numeric(difftime(Sys.time(), start, units="secs")), 1), " s")
  do.call(rbind, manifest)
}

results <- parallel::mclapply(seq_len(nrow(jobs)), run_job, mc.cores=4,
  mc.preschedule=FALSE, mc.set.seed=FALSE)
stopifnot(!any(vapply(results, inherits, logical(1), "try-error")))
manifest <- do.call(rbind, results)
stopifnot(nrow(manifest) == 32L)
write.csv(manifest, file.path(OUT, "UMAP_assets.csv"), row.names=FALSE)
write.csv(do.call(rbind, source_map[c("UMAP", "categorical_palette")]),
  file.path(OUT, "UMAP_author_source.csv"), row.names=FALSE)
writeLines(capture.output(sessionInfo()), file.path(OUT, "R_sessionInfo.txt"))
message("All 16 UMAP coordinate files and 32 point layers complete.")
