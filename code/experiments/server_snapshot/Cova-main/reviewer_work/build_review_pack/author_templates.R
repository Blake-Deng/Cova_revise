# Extract only plotting expressions; never execute the author's analysis scripts.
original_dir <- file.path(PACK, "code", "author_original")
source_map <- list()
extract_call <- function(filename, predicate, key) {
  expressions <- parse(file.path(original_dir, filename), keep.source=TRUE)
  hits <- which(vapply(expressions, predicate, logical(1)))
  stopifnot(length(hits) > 0)
  i <- hits[1]
  ref <- attr(expressions, "srcref")[[i]]
  source_map[[key]] <<- data.frame(template=key, source=paste0("code/author_original/", filename),
                                  first_line=ref[1], last_line=ref[3],
                                  expression=paste(deparse(expressions[[i]]), collapse=" "))
  expressions[[i]]
}
is_call <- function(x, name) is.call(x) && identical(x[[1]], as.name(name))
curve_template <- extract_call("step03_pbmcsca_coval.R", function(x)
  is_call(x, "plot") && grepl("evaluate_all_list", paste(deparse(x), collapse="")), "PBMC_weight_curve")
hcl_template <- extract_call("step05_hcl_liverAndBrain_coval.R", function(x)
  is_call(x, "plot") && grepl("evaluate_all_list", paste(deparse(x), collapse="")), "HCL_weight_curve")
baseline_template <- extract_call("step03_pbmcsca_coval.R", function(x) is_call(x, "abline"), "baseline")
umap_template <- extract_call("step03_pbmcsca_coval.R", function(x)
  is_call(x, "plot") && grepl("rand_umap", paste(deparse(x), collapse="")), "UMAP")
bar_template <- extract_call("step11_ai_hcl_query.R", function(x) is_call(x, "barplot"), "query_barplot")
palette_expression <- extract_call("cova.R", function(x)
  is_call(x, "<-") && identical(x[[2]], as.name("base_palette")), "categorical_palette")
eval(palette_expression)

# Data/axis substitutions preserve the original plotting primitives and styling.
author_curve <- function(x, y, ylim, main, xlab="Weight (w)", ylab="", hcl=FALSE) {
  call <- if (hcl) hcl_template else curve_template
  call[[2]] <- quote(x); call[[3]] <- quote(y); call$ylim <- quote(ylim)
  call$main <- quote(main); call$xlab <- quote(xlab); call$ylab <- ""
  eval(call)
  mtext(ylab, side=2, line=4, las=0)
}
author_baseline <- function(value, lty=1) {
  call <- baseline_template; call$h <- quote(value); call$lty <- quote(lty)
  eval(call)
}
author_umap <- function(xy, colors, main) {
  call <- umap_template
  call[[2]] <- quote(xy); call$col <- quote(colors); call$main <- quote(main)
  # Suppress axes for the compact assembled layout, as in paper Figure 2.
  call$xlab <- ""; call$ylab <- ""; call$axes <- FALSE
  eval(call)
  box(col="grey75")
}
author_barplot <- function(values, colors, ...) {
  call <- bar_template; call[[2]] <- quote(values); call$col <- quote(colors)
  extras <- list(...)
  for (key in names(extras)) call[[key]] <- extras[[key]]
  eval(call)
}
