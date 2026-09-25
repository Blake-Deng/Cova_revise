#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly=TRUE)
PACK <- if (length(args) >= 1) args[[1]] else "Cova-main/reviewer_work/Cova_revision_review_pack_20260907"
OUT <- if (length(args) >= 2) args[[2]] else "Cova-main/reviewer_work/editable_figures_20260911/assets"
PACK <- normalizePath(PACK, mustWork=TRUE)
dir.create(OUT, recursive=TRUE, showWarnings=FALSE)

# Reuse only the author's plot and palette expressions, not the analysis steps.
source(file.path(PACK, "code", "author_templates.R"))
tables <- file.path(PACK, "01_method_comparison", "tables")
methods <- c("cova", "cca", "rpca", "harmony", "mnn", "scvi", "scanorama")
legends <- list()
assets <- list()

for (dataset in c("PBMC", "pancreas")) {
  metadata <- read.csv(file.path(tables, paste0(dataset, "_metadata.csv")),
                       stringsAsFactors=FALSE, check.names=FALSE)
  stopifnot(!anyDuplicated(metadata$cell), !anyNA(metadata$Method), !anyNA(metadata$CellType))
  categories <- list(batch=metadata$Method, celltype=metadata$CellType)
  palettes <- lapply(categories, function(x) {
    labels <- sort(unique(x))
    stopifnot(length(labels) <= length(base_palette))
    setNames(base_palette[seq_along(labels)], labels)
  })
  for (key in names(categories)) {
    palette <- palettes[[key]]
    legends[[length(legends)+1L]] <- data.frame(dataset=dataset, key=key,
      label=names(palette), color=unname(palette), stringsAsFactors=FALSE)
  }

  for (method in methods) {
    umap_file <- paste0("UMAP_", dataset, "_", method, ".csv")
    umap <- read.csv(file.path(tables, umap_file), stringsAsFactors=FALSE)
    stopifnot(identical(umap$cell, metadata$cell))
    xy <- as.matrix(umap[, c("UMAP1", "UMAP2")])
    stopifnot(all(is.finite(xy)))
    set.seed(123)
    draw_order <- sample(seq_len(nrow(xy)))
    xy <- xy[draw_order,,drop=FALSE]
    span <- max(diff(range(xy[,1])), diff(range(xy[,2]))) * 1.06
    center <- c(mean(range(xy[,1])), mean(range(xy[,2])))
    stopifnot(span > 0)

    for (key in names(categories)) {
      colors <- unname(palettes[[key]][categories[[key]][draw_order]])
      filename <- paste0(dataset, "_", method, "_", key, ".png")
      pdf_file <- tempfile(fileext=".pdf")
      pdf(pdf_file, width=4, height=4, bg="white", useDingbats=FALSE)
      par(mar=c(0,0,0,0), xaxs="i", yaxs="i", bg="white")
      call <- umap_template
      call[[2]] <- quote(xy)
      call$col <- quote(colors)
      call$main <- ""
      call$xlab <- ""
      call$ylab <- ""
      call$axes <- FALSE
      call$ann <- FALSE
      call$asp <- 1
      call$xlim <- center[[1]] + c(-0.5,0.5) * span
      call$ylim <- center[[2]] + c(-0.5,0.5) * span
      eval(call)
      dev.off()
      png_prefix <- file.path(OUT, sub("\\.png$", "", filename))
      status <- system2("pdftoppm", c("-singlefile", "-r", "200", "-png",
                       shQuote(pdf_file), shQuote(png_prefix)))
      stopifnot(status == 0, file.exists(file.path(OUT, filename)))
      unlink(pdf_file)
      assets[[length(assets)+1L]] <- data.frame(dataset=dataset, method=method,
        key=key, file=filename, cells=nrow(xy), coordinates=umap_file,
        draw_order_seed=123, pch=16, cex=0.5, pixels=800,
        stringsAsFactors=FALSE)
    }
  }
}

write.csv(do.call(rbind, legends), file.path(OUT, "UMAP_legends.csv"), row.names=FALSE)
write.csv(do.call(rbind, assets), file.path(OUT, "UMAP_assets.csv"), row.names=FALSE)
write.csv(source_map[["UMAP"]], file.path(OUT, "UMAP_author_source.csv"), row.names=FALSE)
message("Generated ", length(assets), " R UMAP point-cloud PNGs and editable legend data.")
