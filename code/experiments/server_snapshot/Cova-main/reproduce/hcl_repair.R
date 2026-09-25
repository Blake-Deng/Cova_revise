args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==3L)
stage <- args[1]
root <- normalizePath(args[2])
out <- normalizePath(args[3])
setwd(root)
.libPaths(c('/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2',
            '/home/toolkit/local/lib64/R/library', .libPaths()))
suppressPackageStartupMessages({library(Seurat); library(SeuratWrappers)})
source(file.path(out,'code/cova.R'))
options(future.globals.maxSize=150e9, warn=1)
writeLines(capture.output(sessionInfo()),file.path(out,paste0(stage,'_session_start.txt')))
save <- function(x,name) saveRDS(x,file.path(out,'rds',paste0(name,'.rds')))
load <- function(name) readRDS(file.path(out,'rds',paste0(name,'.rds')))
score <- function(obj,emb,name) {
  stopifnot(identical(rownames(emb),colnames(obj)),all(is.finite(emb)))
  obj[['dr']] <- CreateDimReducObject(embeddings=emb,key='DR_',assay='RNA')
  b <- SeuratIntegrate::ScoreASW(obj,cell.var='Method',what='dr',dist.package='Rfast')
  t <- SeuratIntegrate::ScoreASW(obj,cell.var='CellType',what='dr',dist.package='Rfast')
  li <- lisi::compute_lisi(emb,obj@meta.data[,c('Method','CellType')],c('Method','CellType'))
  result <- data.frame(method=name,cells=nrow(emb),dimensions=ncol(emb),
    iLISI=mean(li$Method),cLISI=mean(li$CellType),asw_batch=as.numeric(b),asw_celltype=as.numeric(t))
  write.csv(result,file.path(out,'metrics',paste0(name,'.csv')),row.names=FALSE)
  print(result)
  result
}
draw <- function(obj,reduction,name) {
  # Match the official Seurat UMAP call; scoring above uses all embedding dimensions.
  obj <- RunUMAP(obj,reduction=reduction,dims=1:30,reduction.name='audit.umap')
  u <- Embeddings(obj,'audit.umap')
  save(u,paste0(name,'_umap'))
  pdf(file.path(out,'pdf',paste0(name,'_umap.pdf')),width=10,height=5)
  par(mfrow=c(1,2))
  set.seed(123)
  index <- sample(seq_len(nrow(u)))
  for (field in c('Method','CellType')) {
    f <- factor(obj@meta.data[[field]])
    plot(u[index,],col=base_palette[as.integer(f[index])],pch=16,cex=.4,
         main=paste(name,field),xlab='UMAP1',ylab='UMAP2')
    legend('topright',legend=levels(f),col=base_palette[seq_len(nlevels(f))],pch=16,cex=.6)
  }
  dev.off()
}

if(stage=='prepare') {
  atlas <- '/home/database/data/atlas/HCL_2020_analysis/step02_go_out'
  files <- c('human_adult_liver1_1_seurat.rds','human_adult_liver1_2_seurat.rds',
    'human_adult_liver2_seurat.rds','human_adult_liver4_1_seurat.rds',
    'human_adult_liver4_2_seurat.rds','human_fetal_brain3_seurat.rds')
  counts <- lapply(file.path(atlas,files),function(f) {
    cat('READ',f,'\n')
    obj <- readRDS(f)
    set.seed(123)
    m <- GetAssayData(obj,layer='counts')
    stopifnot(ncol(m)>=2000)
    m[,sample(seq_len(ncol(m)),2000),drop=FALSE]
  })
  save(counts,'sampled_counts')
  batch <- rep(paste0('batch_',1:6),each=2000)
  genes <- Reduce(intersect,lapply(counts,rownames))
  mat <- do.call(cbind,lapply(counts,function(x)x[genes,,drop=FALSE]))
  colnames(mat) <- paste0(batch,'_',colnames(mat))
  obj <- CreateSeuratObject(mat,min.cells=0,min.features=0)
  obj$Method <- batch
  obj$CellType <- ifelse(batch=='batch_6','Fetal_Brain_Cells','Adult_Liver_Cells')
  previous <- readRDS(file.path(root,'Cova-main/rds/hcl_allmethod_obj.rds'))
  stopifnot(identical(colnames(obj),colnames(previous)),ncol(obj)==12000L)
  rm(previous)
  obj[['RNA']] <- split(obj[['RNA']],f=obj$Method)
  obj <- NormalizeData(obj)
  obj <- FindVariableFeatures(obj)
  obj <- ScaleData(obj)
  obj <- RunPCA(obj)
  stopifnot(ncol(Embeddings(obj,'pca'))==50L)
  save(obj,'prepared_50pc')
  save(.Random.seed,'rng_after_preparation')
  write.csv(data.frame(cell=colnames(obj),batch=obj$Method,label=obj$CellType),
            file.path(out,'cells.csv'),row.names=FALSE)
} else if(stage=='baselines') {
  obj <- load('prepared_50pc')
  assign('.Random.seed',load('rng_after_preparation'),envir=.GlobalEnv)
  methods <- list(cca=CCAIntegration,rpca=RPCAIntegration,harmony=HarmonyIntegration)
  for(name in names(methods)) {
    cat('INTEGRATION START',name,format(Sys.time()),'\n')
    reduction <- paste0('integrated.',name)
    elapsed <- system.time(obj <- IntegrateLayers(object=obj,method=methods[[name]],
      orig.reduction='pca',new.reduction=reduction,verbose=TRUE))
    emb <- Embeddings(obj,reduction)
    stopifnot(ncol(emb)==50L,identical(rownames(emb),colnames(obj)))
    save(emb,paste0(name,'_pcs50'))
    write.csv(as.data.frame(as.list(elapsed)),file.path(out,'metrics',paste0(name,'_timing.csv')),row.names=FALSE)
    cat('INTEGRATION DONE',name,format(Sys.time()),'\n')
  }
  save(obj,'baselines_50pc')
  for(name in names(methods)) {
    reduction <- paste0('integrated.',name)
    score(obj,Embeddings(obj,reduction),name)
    draw(obj,reduction,name)
  }
} else if(stage=='special') {
  counts <- load('sampled_counts')
  # Keep each sample's own genes for the official #Cova independent-HVG branch.
  seurat_list <- lapply(counts,.counts2seurat)
  inputs <- lapply(seurat_list,.seurat2input)
  save(inputs,'special_inputs')
  cells <- unlist(lapply(seq_along(inputs),function(i) {
    stopifnot(identical(colnames(inputs[[i]]$scale.data),colnames(counts[[i]])))
    paste0('batch_',i,'_',colnames(inputs[[i]]$scale.data))
  }),use.names=FALSE)
  elapsed <- system.time(result <- .pca_fit(inputs,weight=.1,pc_num=30))
  stopifnot(nrow(result$pca)==length(cells),ncol(result$pca)==30L)
  rownames(result$pca) <- cells
  save(result,'special_cova_fit')
  write.csv(as.data.frame(as.list(elapsed)),file.path(out,'metrics','special_timing.csv'),row.names=FALSE)
  obj <- load('prepared_50pc')
  stopifnot(identical(cells,colnames(obj)))
  score(obj,result$pca,'special_cova_w0.1')
  obj[['special']] <- CreateDimReducObject(embeddings=result$pca,key='SP_',assay='RNA')
  draw(obj,'special','special_cova_w0.1')
} else if(stage=='compare') {
  published <- data.frame(method=c('cca','rpca','harmony','special_cova_w0.1'),
    iLISI=c(2.507,2.948,2.694,2.675),cLISI=c(1.216,1.198,1.073,1.106),
    asw_batch=c(.443,.466,.491,.495),asw_celltype=c(.440,.467,.508,.507))
  rows <- lapply(published$method,function(m) {
    path <- file.path(out,'metrics',paste0(m,'.csv'))
    if(!file.exists(path)) return(data.frame(method=m,metric=NA,original=NA,reproduced=NA,difference=NA,within_display_unit=FALSE,status='missing'))
    new <- read.csv(path)
    old <- published[published$method==m,]
    fields <- c('iLISI','cLISI','asw_batch','asw_celltype')
    delta <- as.numeric(new[1,fields])-as.numeric(old[1,fields])
    data.frame(method=m,metric=fields,original=as.numeric(old[1,fields]),reproduced=as.numeric(new[1,fields]),
      difference=delta,within_display_unit=abs(delta)<.001,status='computed')
  })
  table <- do.call(rbind,rows)
  write.csv(table,file.path(out,'comparison_to_figure3.csv'),row.names=FALSE)
  print(table)
  missing <- any(table$status=='missing')
  writeLines(c('HCL rerun: full 50-PC baseline metrics, first 30 PCs for Seurat UMAP.',
    '#Cova: independent 3000 HVGs and 30 PCs per sample, weight=0.1.',
    'Data: same 12000 cells as the earlier run, checked by cell identifiers.',
    'Timing is recorded per integration call but concurrent execution is not a formal speed benchmark.',
    if(missing)'Some results are missing; inspect stage logs.' else if(all(table$within_display_unit))
      'All 16 metric values agree within the original display unit (0.001).' else
      'Some metric values differ beyond the original display unit; see comparison_to_figure3.csv.'),
    file.path(out,'RESULT.txt'))
  if(missing) stop('Incomplete rerun results')
} else stop('Unknown stage: ',stage)
writeLines(capture.output(sessionInfo()),file.path(out,paste0(stage,'_session_end.txt')))
cat('COMPLETED',stage,format(Sys.time()),'\n')
