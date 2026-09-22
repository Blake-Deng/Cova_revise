#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly=TRUE)
REPO <- normalizePath(if (length(args)) args[[1]] else '.', mustWork=TRUE)
OUT <- file.path(REPO, 'outputs', 'population_R_plots')
dir.create(OUT, recursive=TRUE, showWarnings=FALSE)
source(file.path(REPO, 'code', 'plotting', 'author_templates.R'))
metrics <- rbind(read.csv(file.path(REPO, 'tables/numeric/pancreas_full_8_methods.csv')),
                 read.csv(file.path(REPO, 'tables/numeric/pancreas_controlled_8_methods.csv')))
pertype <- read.csv(file.path(REPO, 'tables/numeric/pancreas_per_celltype_all_224.csv'), stringsAsFactors=FALSE)
methods <- c("cova", "cca", "rpca", "harmony", "mnn", "scvi", "scanorama", "pca")
method_names <- c("Cova", "CCA", "RPCA", "Harmony", "fastMNN", "scVI", "Scanorama", "PCA")
colors <- c("indianred3", rep("grey70", 6), "white")
metric_names <- c(iLISI="LISI (batch)", cLISI="LISI (cell type)", ASW_batch="ASW (batch)",
  ASW_celltype="ASW (cell type)", isolated_F1="Isolated-label F1", isolated_ASW="Isolated-label ASW",
  F1="F1", ASW_scaled="Cell-type ASW", cross_type_neighbor_fraction="Cross-type neighbors")
catalog <- list()
begin <- function(name, width, height) {
  target <<- file.path(OUT, name)
  pdf(paste0(target, ".pdf"), width=width, height=height, useDingbats=FALSE)
  par(family="Helvetica", las=1, cex=0.85, mgp=c(2.5, 0.8, 0))
}
finish <- function(description) {
  dev.off()
  status <- system2("pdftoppm", c("-singlefile", "-r", "150", "-png",
    shQuote(paste0(target, ".pdf")), shQuote(target)))
  stopifnot(status == 0)
  catalog[[length(catalog) + 1L]] <<- data.frame(file=paste0(basename(target), ".pdf"),
    description=description, stringsAsFactors=FALSE)
}
metric_bars <- function(values, main, label="Score (higher is better)", labels=TRUE) {
  stopifnot(length(values) == length(methods), all(is.finite(values)))
  bp <- author_barplot(values, colors, border="black", names.arg=method_names,
    ylim=c(0, max(1, max(values))*1.14), las=2, cex.names=0.8, main=main, ylab=label)
  abline(h=0, col="black")
  if (labels) text(bp, values + 0.035, sprintf("%.3f", values), cex=0.70,
    col=c("indianred3", rep("black", 7)))
  invisible(bp)
}
for (scenario in c("full", "controlled")) {
  d <- metrics[metrics$scenario == scenario, ]
  d <- d[match(methods, d$method), ]
  stopifnot(!anyNA(d$method))
  begin(paste0("matched_", scenario, "_aggregate"), 14, 10)
  par(mfrow=c(2, 3), mar=c(6, 4.5, 2.8, 0.5), oma=c(1.4, 0, 2, 0))
  for (m in names(metric_names)[1:6]) metric_bars(d[[m]], metric_names[[m]],
    if (m %in% c("cLISI", "ASW_batch")) "Score (lower is better)" else "Score (higher is better)")
  mtext(paste0(if (scenario == "full") "Full pancreas" else "Controlled incomplete overlap",
    ": matched 2,000 genes and 50 dimensions"), side=3, outer=TRUE, font=2, cex=1.2)
  mtext(paste0("Cova: w = 0.1; PCA: unintegrated control. Isolated subset: ",
    if (scenario == "full") "T cells (n = 7)." else "acinar (n = 228) and delta (n = 203)."),
    side=1, outer=TRUE, cex=0.9)
  finish(paste0("Six aggregate scores for ", scenario,
    "; LISI (cell type) and ASW (batch) lower-is-better; other scores higher-is-better. Isolated subsets differ."))

  p <- pertype[pertype$scenario == scenario, ]
  profile <- p[p$method == "cova", ]
  profile <- profile[order(profile$cells), ]
  rare <- profile[profile$rare_below_1pct %in% c(TRUE, "True"), ]
  stopifnot(nrow(rare) == 5L)
  begin(paste0("matched_", scenario, "_rare"), 11, 15)
  par(mfrow=c(5, 2), mar=c(5, 4.2, 2.4, 0.5), oma=c(1.2, 0, 2, 0))
  for (ct in rare$celltype) for (m in c("F1", "ASW_scaled")) {
    r <- p[p$celltype == ct, ]
    r <- r[match(methods, r$method), ]
    metric_bars(r[[m]], paste0(ct, " (n = ", r$cells[[1]], "): ", metric_names[[m]]))
  }
  mtext(paste0("Rare pancreas populations | ", scenario), side=3, outer=TRUE, font=2, cex=1.2)
  mtext("Rare: fewer than 1% of scenario cells. PCA is an unintegrated control.",
    side=1, outer=TRUE, cex=0.9)
  finish(paste0("Per-type F1 and scaled ASW for all five rare populations, ", scenario, "."))

  for (m in c("F1", "ASW_scaled")) {
    mat <- t(vapply(profile$celltype, function(ct) {
      r <- p[p$celltype == ct, ]
      r[[m]][match(methods, r$method)]
    }, numeric(length(methods))))
    nr <- nrow(mat); nc <- ncol(mat)
    begin(paste0("matched_", scenario, "_pertype_", m), 11, 9)
    par(mar=c(6, 10, 4, 1))
    plot.new()
    plot.window(c(0.5, nc + 0.5), c(0.5, nr + 0.5), xaxs="i", yaxs="i")
    for (i in seq_len(nr)) for (j in seq_len(nc)) {
      y <- nr + 1 - i
      v <- mat[i, j]
      rect(j-0.5, y-0.5, j+0.5, y+0.5, col=gray(1-0.78*v), border="white")
      text(j, y, sprintf("%.3f", v), cex=0.95, col=if (v > 0.64) "white" else "black")
    }
    axis(1, at=seq_len(nc), labels=method_names, las=2, tick=FALSE)
    axis(2, at=nr:1, labels=paste0(profile$celltype, " (n=", profile$cells, ")"),
      las=1, tick=FALSE)
    rect(0.5, 0.5, 1.5, nr+0.5, border="indianred3", lwd=2)
    title(main=paste0("Pancreas ", scenario, ": per-cell-type ", metric_names[[m]]))
    box()
    finish(paste0("All 14 cell types and 8 methods/control, ", scenario, ", ", m, "."))
  }
}

p <- pertype[pertype$scenario == "controlled", ]
begin("matched_controlled_exclusive", 14, 10)
par(mfrow=c(3, 3), mar=c(5, 4.1, 2.4, 0.5), oma=c(2.1, 0, 2, 0))
for (ct in c("acinar", "delta", "gamma")) for (m in c("F1", "ASW_scaled", "cross_type_neighbor_fraction")) {
  r <- p[p$celltype == ct, ]; r <- r[match(methods, r$method), ]
  metric_bars(r[[m]], paste0(ct, " (n = ", r$cells[[1]], "): ", metric_names[[m]]),
    if (m == "cross_type_neighbor_fraction") "Fraction (lower is better)" else "Score (higher is better)")
}
mtext("Controlled incomplete overlap: retained exclusive and partial populations", side=3,
  outer=TRUE, font=2, cex=1.2)
mtext("Acinar: celseq only; delta: celseq2 only; gamma: celseq2 and inDrop1-4.",
  side=1, outer=TRUE, cex=0.9, line=0.6)
mtext("Neighbor contamination uses 30 Euclidean nearest neighbors with self excluded.",
  side=1, outer=TRUE, cex=0.9, line=-0.6)
finish("Controlled acinar and delta exclusivity, partial gamma retention; F1, ASW and neighbor contamination.")
write.csv(do.call(rbind, catalog), file.path(OUT, "figure_catalog.csv"), row.names=FALSE)
write.csv(do.call(rbind, source_map), file.path(OUT, "author_plot_source_map.csv"), row.names=FALSE)
writeLines(capture.output(sessionInfo()), file.path(OUT, "R_sessionInfo.txt"))
message("Rendered ", length(catalog), " matched-comparison R figures.")
