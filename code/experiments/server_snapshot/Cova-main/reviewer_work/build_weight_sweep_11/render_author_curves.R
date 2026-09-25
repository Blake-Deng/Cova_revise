#!/usr/bin/env Rscript
# Reuse the original author's base-R plot(), abline(), indianred3 and pch=16.
args <- commandArgs(trailingOnly=TRUE)
ROOT <- normalizePath(if (length(args)) args[[1]] else '.', mustWork=TRUE)
WORK <- file.path(ROOT, 'Cova-main/reviewer_work')
PACK <- file.path(WORK, 'Cova_revision_review_pack_20260907')
OUT <- file.path(WORK, 'editable_figures_20260912_11_weights/author_R_figures')
dir.create(OUT, recursive=TRUE, showWarnings=FALSE)
source(file.path(PACK, 'code/author_templates.R'))
data <- read.csv(file.path(WORK, 'reviewer_2_l2_sweep_11/results/ablation_metrics_11_weights.csv'), stringsAsFactors=FALSE)
baselines <- read.csv(file.path(PACK, '01_method_comparison/tables/combined_metrics.csv'), stringsAsFactors=FALSE)
stopifnot(nrow(data) == 88L)
weights <- seq(0, 1, .1)
metrics <- c(iLISI='Graph iLISI', cLISI='Graph cLISI', ASW_batch='Batch ASW',
             ASW_celltype='Cell-type ASW', isolated_F1='Isolated-label F1', isolated_ASW='Isolated-label ASW')
style <- data.frame(pre=c(1, 0, 1, 0), post=c(1, 1, 0, 0),
                    color=c('indianred3', 'grey53', 'grey13', 'grey33'),
                    lty=c(1, 2, 3, 4), pch=c(16, 15, 15, 4),
                    label=c('Both L2', 'Post-L2 only', 'Pre-L2 only', 'Neither'))
curve_template$xaxt <- 'n'
curve_template$xlim <- c(-.05, 1.05)
catalog <- list()
for (family in c('PBMC_comparison', 'PBMC_L2', 'pancreas_L2', 'PBMC_weight', 'pancreas_weight')) {
  dataset <- if (startsWith(family, 'PBMC')) 'PBMC' else 'pancreas'
  use <- if (dataset == 'PBMC') names(metrics)[1:4] else names(metrics)
  is_l2 <- endsWith(family, '_L2')
  s <- if (is_l2) style else style[1, ]
  file <- file.path(OUT, paste0(family, '_11_weights.pdf'))
  pdf(file, width=12, height=if (length(use) == 4) 10 else 13, useDingbats=FALSE)
  par(mfrow=c(length(use)/2, 2), mar=c(4.8, 5.6, 3.2, 1.1), oma=c(4.5, 0, 2.0, 0),
      family='Helvetica', las=1, cex=.85, mgp=c(2.6, .8, 0))
  for (metric in use) {
    groups <- lapply(seq_len(nrow(s)), function(j) {
      d <- data[data$dataset == dataset & data$preL2 == s$pre[j] & data$postL2 == s$post[j], ]
      d <- d[order(d$weight), ]
      stopifnot(nrow(d) == 11L, all(abs(d$weight-weights) < 1e-8), all(is.finite(d[[metric]])))
      d
    })
    allvalues <- unlist(lapply(groups, function(d) d[[metric]]))
    baseline <- if (family == 'PBMC_comparison') baselines[baselines$dataset == 'PBMC' & baselines$method != 'cova', ] else NULL
    if (!is.null(baseline)) baseline <- baseline[match(c('cca', 'rpca', 'harmony', 'mnn', 'scvi', 'scanorama'), baseline$method), ]
    if (!is.null(baseline)) allvalues <- c(allvalues, baseline[[metric]])
    low <- min(allvalues); high <- max(allvalues); span <- max(high-low, .00025)
    ylim <- c(low-.12*span, high+(if (is_l2) .56 else .23)*span)
    author_curve(groups[[1]]$weight, groups[[1]][[metric]], ylim, metrics[[metric]],
                 xlab='Weight (w; 0.0 to 1.0 in steps of 0.1)')
    axis(1, at=c(.1, .3, .5, .7, .9), labels=c('0.1', '0.3', '0.5', '0.7', '0.9'))
    if (!is.null(baseline)) for (j in seq_len(nrow(baseline))) author_baseline(baseline[[metric]][j], lty=j)
    if (length(groups) > 1) for (j in 2:length(groups))
      lines(groups[[j]]$weight, groups[[j]][[metric]], type='b', lwd=2, cex=1.1,
            pch=s$pch[j], col=s$color[j], lty=s$lty[j])
    for (i in seq_along(weights)) {
      values <- vapply(groups, function(d) d[[metric]][i], numeric(1))
      prior <- -Inf
      for (j in order(values)) {
        label_y <- max(values[j]+.045*span, prior+.09*span)
        prior <- label_y
        if (label_y > values[j]+.07*span)
          segments(weights[i], values[j]+.015*span, weights[i], label_y-.02*span, col=s$color[j], lwd=.5)
        text(weights[i], label_y, sprintf('%.3f', values[j]), col=s$color[j], cex=.66)
      }
    }
  }
  mtext(paste0(gsub('_', ' | ', family), ': 11 measured weights'), side=3, outer=TRUE, cex=1.2, font=2)
  if (is_l2 || family == 'PBMC_comparison') {
    par(fig=c(0, 1, 0, .055), new=TRUE, mar=c(0, 0, 0, 0), oma=c(0, 0, 0, 0))
    plot.new()
    if (is_l2) {
    legend('center', legend=s$label, col=s$color, lty=s$lty, pch=s$pch,
             horiz=TRUE, bty='n', cex=.9)
    } else {
      legend('bottom', inset=.005, legend=c('Cova', 'CCA', 'RPCA', 'Harmony', 'fastMNN', 'scVI', 'Scanorama'),
             col=c('indianred3', rep('black', 6)), lty=c(1, 1:6), pch=c(16, rep(NA, 6)),
             horiz=TRUE, bty='n', cex=.9)
    }
  } else {
    mtext('Original 30-dimensional protocol; all labels are measured scores. No interpolation.',
          side=1, outer=TRUE, line=1, cex=.9)
  }
  dev.off()
  status <- system2('pdftoppm', c('-singlefile', '-r', '120', '-png', shQuote(file), shQuote(sub('\\.pdf$', '', file))))
  stopifnot(status == 0)
  catalog[[length(catalog)+1]] <- data.frame(file=basename(file), dataset=dataset,
    curves=if (is_l2) 4 else 1, metrics=length(use), weights=11,
    labels=length(use)*11*(if (is_l2) 4 else 1))
}
write.csv(do.call(rbind, source_map), file.path(OUT, 'author_plot_source_map.csv'), row.names=FALSE)
write.csv(do.call(rbind, catalog), file.path(OUT, 'figure_catalog.csv'), row.names=FALSE)
writeLines(capture.output(sessionInfo()), file.path(OUT, 'R_sessionInfo.txt'))
message('Five author-style figures complete; 594 measured score labels.')
