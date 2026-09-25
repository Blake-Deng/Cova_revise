#!/usr/bin/env Rscript
# R-only rendering of frozen results using the author's source expressions.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 1)
PACK <- normalizePath(args[1])
script <- sub("^--file=", "", commandArgs()[grepl("^--file=", commandArgs())][1])
source(file.path(dirname(script), "author_templates.R"))
stopifnot(requireNamespace("jsonlite", quietly=TRUE))
red <- "indianred3"
methods <- c("cova", "cca", "rpca", "harmony", "mnn", "scvi", "scanorama")
method_names <- c("Cova", "CCA", "RPCA", "Harmony", "fastMNN", "scVI", "Scanorama")
metrics <- c("iLISI", "cLISI", "ASW_batch", "ASW_celltype", "isolated_F1", "isolated_ASW")
labels <- c("Graph iLISI", "Graph cLISI", "Batch ASW", "Cell-type ASW", "Isolated-label F1", "Isolated-label ASW")
names(labels) <- metrics
read_table <- function(folder, name) read.csv(file.path(PACK, folder, "tables", name), check.names=FALSE)
catalog <- jsonlite::fromJSON(file.path(PACK, "figure_catalog.json"), simplifyVector=FALSE)
pdfs <- character()
begin <- function(folder, name, width=11, height=9) {
  target <<- file.path(PACK, folder, "figures", name)
  pdf(paste0(target, ".pdf"), width=width, height=height, useDingbats=FALSE)
  par(family="Helvetica", las=1, cex=.85, mar=c(4,5.5,3,1), mgp=c(2.5,.8,0))
}
finish <- function(caption=NULL, sources=NULL) {
  dev.off()
  status <- system2("pdftoppm", c("-singlefile", "-r", "200", "-png", shQuote(paste0(target,".pdf")), shQuote(target)))
  stopifnot(status==0)
  pdfs <<- c(pdfs, paste0(target, ".pdf"))
  i <- which(vapply(catalog, function(x) x$name==basename(target), logical(1)))
  stopifnot(length(i)==1)
  if (!is.null(caption)) catalog[[i]]$caption <<- caption
  if (!is.null(sources)) catalog[[i]]$sources <<- as.list(sources)
  cat("RENDERED", basename(target), "\n")
}
limits <- function(y) {
  r <- range(y, finite=TRUE); p <- max(diff(r)*.20, .0005)
  c(r[1]-p, r[2]+p)
}
numeric_table <- function(values, rows, columns, heading="", highlight=1) {
  par(mar=c(1,1,2,1)); plot.new()
  nr <- nrow(values); nc <- ncol(values)
  width <- 2.4+nc*1.5
  plot.window(c(0,width), c(0,nr+2))
  text(.1,nr+1.6,heading,adj=0,font=2,cex=.9)
  xs <- 2.4+(seq_len(nc)-.5)*1.5
  text(xs,nr+.6,columns,cex=.83)
  for(y in seq(.1,nr+1.1,by=1)) segments(0,y,width,y,col="grey60",lwd=.6)
  for(x in c(0,2.4+seq(0,nc)*1.5)) segments(x,.1,x,nr+1.1,col="grey60",lwd=.6)
  for (i in seq_len(nr)) {
    color <- if(i %in% highlight) red else "black"
    text(.1,nr-i+.6,rows[i],adj=0,col=color,cex=.85)
    text(xs,nr-i+.6,formatC(values[i,],digits=4,format="f"),col=color,cex=.85)
  }
}
f1 <- "01_method_comparison"; f2 <- "02_L2_ablation"; f4 <- "04_weight_guidance"
combined <- read_table(f1,"combined_metrics.csv")
abl <- read_table(f2,"ablation_metrics.csv")
for (dataset in c("PBMC","pancreas")) {
  d <- combined[combined$dataset==dataset,]; d <- d[match(methods,d$method),]
  w <- abl[abl$dataset==dataset & abl$preL2==1 & abl$postL2==1,]; w <- w[order(w$weight),]
  ms <- if(dataset=="PBMC") metrics[1:4] else metrics
  n <- length(ms); nc <- n/2
  begin(f1,paste0("C1_",dataset,"_metrics"),if(n==4) 11 else 14,10)
  layout(rbind(matrix(seq_len(n),2,nc,byrow=TRUE),rep(n+1,nc)),heights=c(1,1,.85))
  plot_ms <- if(n==4) ms[c(1,3,2,4)] else ms[c(1,3,5,2,4,6)]
  for(m in plot_ms) {
    par(mar=c(4,5.5,3,1))
    author_curve(w$weight,w[[m]],limits(c(w[[m]],d[[m]])),labels[m],ylab="Score (higher is better)")
    for(j in 2:7) author_baseline(d[[m]][j],lty=j-1)
    text(w$weight,w[[m]],sprintf("%.4f",w[[m]]),pos=3,col=red,cex=.72)
  }
  chosen <- if(dataset=="PBMC") .5 else .1
  stopifnot(isTRUE(all.equal(as.numeric(d[d$method=="cova",ms]),
                            as.numeric(w[w$weight==chosen,ms]),tolerance=1e-6)))
  numeric_table(as.matrix(d[,ms]),c(paste0("Cova (w=",chosen,")"),method_names[-1]),labels[ms],
                paste0(dataset,": evaluated method scores"))
  finish(paste0("Author step03 plot/abline expressions: red Cova curves at the three measured weights and six baseline horizontal lines. ",
    "Black line types 1-6 follow CCA, RPCA, Harmony, fastMNN, scVI, Scanorama. The numeric table reports the selected Cova weight (",chosen,") and all baseline scores. New scIB scores are higher-is-better; axes differ by panel. ",
    if(dataset=="pancreas") "Pancreas is an as-run comparison: gene sets differ; Cova/scVI use 30 dimensions and others 50. Isolated scores cover seven T cells." else "PBMC uses 30 evaluated dimensions for all methods."),
    c("combined_metrics.csv","../02_L2_ablation/tables/ablation_metrics.csv","protocol_by_method.csv"))
}

# New reviewer-specific panels have no equivalent in the original source.
# Use base R layouts, numeric annotations and the same Cova highlight.
per <- read_table(f1,"per_celltype_metrics.csv"); per$method <- tolower(per$method)
profile <- read_table(f1,"celltype_profile.csv"); profile <- profile[order(profile$cells),]
matrix_panel <- function(mat, rows, columns, title, count=FALSE, highlight=FALSE) {
  nr <- nrow(mat); nc <- ncol(mat)
  par(mar=c(8,12,4,2)); plot.new(); plot.window(c(.5,nc+.5),c(.5,nr+.5),xaxs="i",yaxs="i")
  shades <- if(count) log1p(mat)/max(log1p(mat)) else mat
  for(i in seq_len(nr)) for(j in seq_len(nc)) {
    y <- nr+1-i; v <- shades[i,j]
    rect(j-.5,y-.5,j+.5,y+.5,col=gray(1-.78*v),border="white")
    text(j,y,if(count) as.character(mat[i,j]) else sprintf("%.3f",mat[i,j]),cex=.83,col=if(v>.64) "white" else "black")
  }
  axis(1,at=seq_len(nc),labels=columns,las=2,tick=FALSE,cex.axis=.85)
  axis(2,at=nr:1,labels=rows,las=1,tick=FALSE,cex.axis=.85)
  if(highlight) rect(.5,.5,1.5,nr+.5,border=red,lwd=2)
  box(); title(main=title)
}
for(m in c("F1","ASW_scaled")) {
  mat <- t(vapply(profile$celltype,function(ct) {
    d <- per[per$celltype==ct,]; d[[m]][match(methods,d$method)]
  },numeric(7)))
  begin(f1,paste0("C1_celltypes_",m),11,9)
  matrix_panel(mat,paste0(profile$celltype," (n=",profile$cells,")"),method_names,paste("Pancreas: per-cell-type",m),highlight=TRUE)
  finish()
}
rare <- profile[as.logical(profile$rare_below_1pct),]
begin(f1,"C1_rare_populations",11,13)
par(mfrow=c(nrow(rare),2),mar=c(5,4,2,1))
for(ct in rare$celltype) for(m in c("F1","ASW_scaled")) {
  d <- per[per$celltype==ct,]; values <- d[[m]][match(methods,d$method)]
  plot(1:7,values,pch=16,col=c(red,rep("black",6)),ylim=c(0,1.05),xaxt="n",xlab="",ylab=m,
       main=paste0(ct," (n=",rare$cells[match(ct,rare$celltype)],")"))
  axis(1,at=1:7,labels=method_names,las=2,cex.axis=.75)
}
finish()
counts <- read_table(f1,"celltype_batch_counts.csv")
begin(f1,"C1_population_coverage",12,10)
matrix_panel(as.matrix(counts[,-1]),counts[[1]],names(counts)[-1],"Pancreas: cells per batch (shade: log[1 + count])",count=TRUE)
finish()

for(dataset in c("PBMC","pancreas")) {
  meta <- read_table(f1,paste0(dataset,"_metadata.csv"))
  begin(f1,paste0("C1_",dataset,"_UMAP"),16,16)
  par(mfrow=c(4,4),mar=c(1,1,2,1),cex=.75)
  set.seed(123); index <- sample(seq_len(nrow(meta)),nrow(meta))
  keys <- c("Method","CellType")
  palettes <- lapply(keys,function(k) setNames(base_palette[seq_along(sort(unique(meta[[k]])))],sort(unique(meta[[k]]))))
  for(j in seq_along(methods)) {
    xy <- read_table(f1,paste0("UMAP_",dataset,"_",methods[j],".csv"))
    stopifnot(identical(xy$cell,meta$cell))
    for(k in seq_along(keys)) {
      author_umap(as.matrix(xy[index,c("UMAP1","UMAP2")]),unname(palettes[[k]][meta[[keys[k]]][index]]),
                  paste(method_names[j],if(k==1) "| Batches" else "| Cell types"))
      if(j==1) box(col=red,lwd=2)
    }
  }
  for(k in seq_along(keys)) {
    plot.new(); legend("center",legend=names(palettes[[k]]),col=palettes[[k]],pch=16,bty="n",cex=.95,
                       title=if(k==1) "Batches" else "Cell types")
  }
  finish(paste0("Author step03 UMAP plot expression (pch=16, cex=0.5), cova.R categorical palette and seed-123 draw order. ",
    "Coordinates are the previously computed shared-setting UMAPs, not the original paper coordinates: first 30 dimensions, uwot cosine, 30 neighbors, min_dist=0.3, spread=1, seed=42. ",
    "The new paired-panel layout retains all seven methods; quantitative metrics are not computed on UMAP."))
}
plot_ablation <- function(dataset, full_only=FALSE) {
  ms <- if(dataset=="PBMC") metrics[1:4] else metrics
  g <- abl[abl$dataset==dataset,]
  folder <- if(full_only) f4 else f2
  name <- if(full_only) paste0("C4_",dataset,"_tested_weights") else paste0("C2_",dataset,"_L2")
  begin(folder,name,if(length(ms)==4) 11 else 14,8)
  par(mfrow=c(2,length(ms)/2),oma=c(3,0,2,0),mar=c(4,5.5,3,1))
  for(m in ms) {
    d <- g[g$preL2==1 & g$postL2==1,]; d <- d[order(d$weight),]
    author_curve(d$weight,d[[m]],limits(if(full_only) d[[m]] else g[[m]]),labels[m],ylab="Score (higher is better)")
    if(full_only) text(d$weight,d[[m]],sprintf("%.4f",d[[m]]),pos=3,col=red,cex=.75)
    if(!full_only) {
      states <- rbind(c(0,1),c(1,0),c(0,0))
      for(k in 1:3) {
        s <- g[g$preL2==states[k,1] & g$postL2==states[k,2],]; s <- s[order(s$weight),]
        lines(s$weight,s[[m]],type="b",pch=c(15,17,4)[k],col=c("grey50","black","grey30")[k],lty=k+1)
      }
    }
  }
  mtext(paste0(dataset,if(full_only) ": observed weight sensitivity" else ": L2 normalization ablation"),outer=TRUE,side=3,font=2)
  if(!full_only) mtext("Red circles: both L2  |  Gray squares: post-L2 only  |  Black triangles: pre-L2 only  |  Crosses: neither",outer=TRUE,side=1,cex=.85)
  finish()
}
for(dataset in c("PBMC","pancreas")) plot_ablation(dataset)
effects <- read_table(f2,"l2_effect_summary.csv")
begin(f2,"C2_L2_effect_sizes",13,6)
par(mfrow=c(1,2),mar=c(7,5,3,1))
for(dataset in c("PBMC","pancreas")) {
  d <- effects[effects$dataset==dataset,]
  author_barplot(rbind(d$pre_effect_mean_absolute,d$post_effect_mean_absolute),c(red,"grey70"),
                 beside=TRUE,names.arg=unname(labels[d$metric]),las=2,ylab="Mean absolute effect",main=dataset,cex.names=.8)
  legend(if(dataset=="PBMC") "topleft" else "topright",c("pre-L2","post-L2"),fill=c(red,"grey70"),bty="n")
}
finish()
begin("03_method_clarity","C3_method_flow",10,10)
par(mar=c(1,1,1,1)); plot.new(); plot.window(c(0,1),c(0,1))
heads <- c("Sample-specific loadings","Shared coordinate system","Projection and pre-L2","Covariance target", "Weighted whitening / recoloring","Corrected low-dimensional output")
formulas <- expression("Align gene rows; concatenate loading matrices",L==U*D*V^T ~ ";" ~ R==U[d]*D[d],
                       Z[i]==L2(X[i]^T*R),C[i]==cov(Z[i]) ~ ";" ~ C['*']==frac(1,B)*sum(C[i]),
                       A[i]==C[i]^(-1/2)*group("[",(1-w[i])*C[i]^(1/2)+w[i]*C['*']^(1/2),"]"),
                       Y[i]==L2(Z[i]*A[i]))
for(i in 1:6) {
  y <- .95-(i-1)*.16
  text(.5,y,heads[i],col=if(i %in% c(3,5,6)) red else "black",font=2,cex=1.2)
  text(.5,y-.05,formulas[i],cex=1.1)
  if(i<6) arrows(.5,y-.082,.5,y-.12,length=.07)
}
finish()
for(dataset in c("PBMC","pancreas")) plot_ablation(dataset,TRUE)
old <- read_table(f4,"cova_weight_curve_comparison.csv")
for(dataset in c("PBMC","HCL")) {
  begin(f4,paste0("C4_",dataset,"_original_protocol"),11,8)
  par(mfrow=c(2,2),oma=c(2,0,2,0))
  for(m in c("lisi_batch","asw_batch","lisi_celltype","asw_celltype")) {
    d <- old[old$figure==if(dataset=="PBMC") 2 else 3,]; d <- d[d$metric==m,]; d <- d[order(d$weight),]
    author_curve(d$weight,d$reproduced,limits(c(d$reproduced,d$original)),m,hcl=dataset=="HCL")
    points(d$weight,d$original,pch=4,col="grey40")
  }
  mtext(paste0(dataset,": original-protocol metrics"),side=3,outer=TRUE,font=2)
  mtext("Red circles: reproduced values  |  Gray crosses: original figure values",side=1,outer=TRUE)
  finish()
}
counts <- read_table("05_reference_RAG","figure5_cluster_count_comparison.csv")
counts <- counts[order(counts$reproduced,decreasing=TRUE),]
COL <- rep("grey70",nrow(counts)); COL[grepl("fetal_brain",counts$cluster)] <- red
begin("05_reference_RAG","C5_query_cluster_counts",20,10)
par(mar=c(17,5,4,2))
author_barplot(setNames(counts$reproduced,counts$cluster),COL,las=2,cex.names=.8,
               ylab="Query cells assigned to reference cluster",main="Reference-query positive control: clusters with >200 assigned cells")
legend("topright",c("Fetal brain","Other reference clusters"),fill=c(red,"grey70"),bty="n")
finish()
stopifnot(length(pdfs)==17)
status <- system2("pdfunite", c(shQuote(pdfs), shQuote(file.path(PACK,"ALL_REDRAWN_FIGURES.pdf"))))
stopifnot(status==0)
jsonlite::write_json(catalog,file.path(PACK,"figure_catalog.json"),pretty=TRUE,auto_unbox=TRUE)
write.csv(do.call(rbind,lapply(catalog,function(x) data.frame(folder=x$folder,name=x$name,title=x$title,caption=x$caption))),
          file.path(PACK,"figure_catalog.csv"),row.names=FALSE)
write.csv(do.call(rbind,source_map),file.path(PACK,"provenance/author_plot_source_map.csv"),row.names=FALSE)
capture.output(sessionInfo(),file=file.path(PACK,"provenance/plot_R_session.txt"))
cat("COMPLETE: 17 figures rendered with R and author source templates\n")
