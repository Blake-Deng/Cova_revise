
setwd('/home/zhangfeng/projects/coval')
reticulate::use_python("/home/toolkit/local_py311/bin/python3.11", required = TRUE)

library(Seurat)
library(SeuratData)
library(SeuratWrappers)
library(ggplot2)
library(patchwork)
options(future.globals.maxSize = 3e10)

obj=readRDS('rds/step04_allmethod_obj.rds')


BATCH=obj$Method
UBATCH=unique(BATCH)
all_scale=GetAssayData(obj,layer='scale.data')

MAP=matrix(0,nrow=length(BATCH),ncol=2)
MAP[,1]=c(1:nrow(MAP))
i=1
j=1
for(this_batch in UBATCH){
    this_index=which(BATCH==this_batch)
    MAP[this_index,2]=j:(j+length(this_index)-1)
    j=j+length(this_index)
    i=i+1}


input_list=list()
i=1
for( this_batch in UBATCH){
    this_index=which(BATCH==this_batch)
    tmp_scale=as.matrix(all_scale[,this_index])
    tmp_scale=(tmp_scale-matrixStats::rowMeans2(tmp_scale))/matrixStats::rowSds(tmp_scale)
    tmp_obj <- CreateSeuratObject(counts = tmp_scale)
    tmp_obj <- SetAssayData(
        object = tmp_obj,
        layer = "scale.data",
        new.data = tmp_scale
        )
    tmp_obj <- RunPCA(tmp_obj, features = rownames(tmp_scale), npc = 30, verbose = F)
    this_loadings = tmp_obj@reductions$pca@feature.loadings
    input_list[[i]]=list()
    input_list[[i]]$scale.data=GetAssayData(tmp_obj,layer = "scale.data")[rownames(this_loadings),]
    input_list[[i]]$loadings = this_loadings
    print(i)
    i=i+1
    }

saveRDS(input_list,'rds/step05_coval_input_list.rds')
#input_list=readRDS('rds/step05_coval_input_list.rds')

source('coval.R')
result_list=list()
i=0
while(i<=10){
    result_list[[i+1]]=.pca_fit(input_list, weight=i*0.1, pc_num=30)
    i=i+1}

saveRDS(result_list, file='rds/step05_coval_result_list.rds')
saveRDS(MAP,file='rds/step05_coval_map.rds')



evaluateMethod <- function(this_seurat, this_dr){
    rownames(this_dr)=colnames(this_seurat)
    this_seurat[["dr"]] <- CreateDimReducObject(
        embeddings = this_dr,    # 你的UMAP矩阵
        key = "DR_",             # 固定不用改
        assay = DefaultAssay(this_seurat)
        )
    asw_celltype <- SeuratIntegrate::ScoreASW(
         object=this_seurat,          # Seurat 对象
         cell.var="CellType",# 细胞类型列名
         what="dr",
         dist.package="Rfast"
         )
    asw_batch <- SeuratIntegrate::ScoreASW(
         object=this_seurat,
         cell.var="Method",
         what="dr",
         dist.package="Rfast"
         )
    meta_data <- this_seurat@meta.data[, c("Method", "CellType")]
    res <- lisi::compute_lisi(  this_dr,  meta_data, c("Method", "CellType"))
    iLISI=mean(res$Method)
    cLISI=mean(res$CellType)
    result=list()
    result$asw_batch=asw_batch
    result$asw_celltype=asw_celltype
    result$lisi_batch=iLISI
    result$lisi_celltype=cLISI
    return(result)
    }

this_pca=result_list[[11]]$pca[MAP[,2], ]
evaluateMethod(obj, this_pca)

#####
#####
#####
#####
source('coval.R')
this_result=.pca_fit(input_list, weight=1, pc_num=30)
this_pca=this_result$pca[MAP[,2], ]
evaluateMethod(obj, this_pca)


evaluate_coval_list=lapply(result_list, function(x){
     this_pca=x$pca[MAP[,2], ]
     this_eval=evaluateMethod(obj, this_pca)
     return(this_eval)
     })


saveRDS(evaluate_coval_list,'rds/step05_evaluate_coval_list.rds')

dr_other_list=list()
dr_other_list$cca=Embeddings(obj,'integrated.cca')
dr_other_list$rpca=Embeddings(obj,'integrated.rpca')
dr_other_list$harmony=Embeddings(obj,'harmony')
dr_other_list$mnn=Embeddings(obj,'integrated.mnn')

evaluate_all_list=lapply(dr_other_list, function(x){
     this_eval=evaluateMethod(obj, x)
     return(this_eval)
     })

evaluate_all_list$coval=list()
evaluate_all_list$coval$asw_batch=unlist(lapply( evaluate_coval_list, function(x){return(x$asw_batch)} ))
evaluate_all_list$coval$asw_celltype=unlist(lapply( evaluate_coval_list, function(x){return(x$asw_celltype)} ))
evaluate_all_list$coval$lisi_batch=unlist(lapply( evaluate_coval_list, function(x){return(x$lisi_batch)} ))
evaluate_all_list$coval$lisi_celltype=unlist(lapply( evaluate_coval_list, function(x){return(x$lisi_celltype)} ))

saveRDS(evaluate_all_list,'rds/step05_evaluate_all_list.rds')

print(evaluate_all_list)


pdf('pdf/step05_compare.pdf',width=7,height=5)

plot( c(1:11), evaluate_all_list$coval$asw_batch, ylim=c(0.43,0.51) ,type='b',lwd=2,cex=2, pch=16,col='indianred3')
abline( h=evaluate_all_list$cca$asw_batch , lwd=1 )
abline( h=evaluate_all_list$rpca$asw_batch , lwd=1 )
abline( h=evaluate_all_list$harmony$asw_batch , lwd=1 )
abline( h=evaluate_all_list$mnn$asw_batch , lwd=1 )

plot( c(1:11), evaluate_all_list$coval$asw_celltype, ylim=c(0.42,0.51) ,type='b',lwd=2,cex=2, pch=16, col='indianred3')
abline( h=evaluate_all_list$cca$asw_celltype , lwd=1 )
abline( h=evaluate_all_list$rpca$asw_celltype , lwd=1 )
abline( h=evaluate_all_list$harmony$asw_celltype , lwd=1 )
abline( h=evaluate_all_list$mnn$asw_celltype , lwd=1 )

plot( c(1:11), evaluate_all_list$coval$lisi_batch, ylim=c(2.4,3.8) ,type='b',lwd=2,cex=2, pch=16, col='indianred3')
abline( h=evaluate_all_list$cca$lisi_batch , lwd=1 )
abline( h=evaluate_all_list$rpca$lisi_batch , lwd=1 )
abline( h=evaluate_all_list$harmony$lisi_batch , lwd=1 )
abline( h=evaluate_all_list$mnn$lisi_batch , lwd=1 )


plot( c(1:11), evaluate_all_list$coval$lisi_celltype, ylim=c(1,1.3) ,type='b',lwd=2,cex=2, pch=16, col='indianred3')
abline( h=evaluate_all_list$cca$lisi_celltype , lwd=1 )
abline( h=evaluate_all_list$rpca$lisi_celltype , lwd=1 )
abline( h=evaluate_all_list$harmony$lisi_celltype , lwd=1 )
abline( h=evaluate_all_list$mnn$lisi_celltype , lwd=1 )

dev.off()



tmp_obj=obj
this_pca=result_list[[3]]$pca[MAP[,2], ]
rownames(this_pca)=colnames(tmp_obj)
tmp_obj@reductions$pca <- CreateDimReducObject(
        embeddings = this_pca,        # 你的PCA
        key = "PC_",
        assay = DefaultAssay(tmp_obj)
        )
tmp_obj <- RunUMAP(
        tmp_obj,
        dims = 1:30,
        reduction = "pca",
        verbose = T
        )
this_umap=Embeddings( tmp_obj, 'umap')
saveRDS(this_umap, file='rds/step05_coval_w0.2_umap.rds')

BATCH=obj$Method
CELLTYPE=obj$CellType
BATCH_COL=base_palette[as.factor(BATCH)]
CELLTYPE_COL=base_palette[as.factor(CELLTYPE)]

pdf('pdf/step05_coval_w0.2_umap.pdf')
this_weight=0.2
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main=this_weight)
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main=this_weight)
dev.off()



tmp_obj=obj
this_pca=result_list[[2]]$pca[MAP[,2], ]
rownames(this_pca)=colnames(tmp_obj)
tmp_obj@reductions$pca <- CreateDimReducObject(
        embeddings = this_pca,        
        key = "PC_",
        assay = DefaultAssay(tmp_obj)
        )
tmp_obj <- RunUMAP(
        tmp_obj,
        dims = 1:30,
        reduction = "pca",
        verbose = T
        )
this_umap=Embeddings( tmp_obj, 'umap')
saveRDS(this_umap, file='rds/step05_coval_w0.1_umap.rds')

BATCH=obj$Method
CELLTYPE=obj$CellType
BATCH_COL=base_palette[as.factor(BATCH)]
CELLTYPE_COL=base_palette[as.factor(CELLTYPE)]

pdf('pdf/step05_coval_w0.1_umap.pdf')
this_weight=0.1
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main=this_weight)
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main=this_weight)
dev.off()




batch_colors <- data.frame(
  BATCH = levels(as.factor(BATCH)),
  COLOR = base_palette[1:length(levels(as.factor(BATCH)))]
)

celltype_colors <- data.frame(
  CELLTYPE = levels(as.factor(CELLTYPE)),
  COLOR = base_palette[1:length(levels(as.factor(CELLTYPE)))]
)


pdf('pdf/step05_coval_umap_legend.pdf')

x=rep(1,nrow( batch_colors ))
y=1:nrow(batch_colors)
plot( x,y, cex=2, pch=16, col=batch_colors[,2] , xlim=c(1,5),ylim=c(0,20))
text( x+1, y, labels=batch_colors[,1]  )

x=rep(1,nrow( celltype_colors ))
y=1:nrow(celltype_colors)
plot( x,y, cex=2, pch=16, col=celltype_colors[,2] , xlim=c(1,5),ylim=c(0,20))
text( x+1, y, labels=celltype_colors[,1]  )

dev.off()


#######################




source('coval.R')
umap_cca=Embeddings( obj, 'umap.cca')
umap_rpca=Embeddings( obj, 'umap.rpca')
umap_harmony=Embeddings( obj, 'umap.harmony')
umap_mnn=Embeddings( obj, 'umap.mnn')


pdf('pdf/step05_other_umap.pdf')

this_umap=umap_cca
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main='cca')
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main='cca')

this_umap=umap_rpca
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main='rpca')
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main='rpca')

this_umap=umap_harmony
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main='harmony')
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main='harmony')


this_umap=umap_mnn
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main='mnn')
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main='mnn')

dev.off()





input_path='/home/database/data/atlas/HCL_2020_analysis/step02_go_out/'
file_names=c(
    'human_adult_liver1_1_seurat.rds', #Liver1
    'human_adult_liver1_2_seurat.rds', #Liver2
    'human_adult_liver2_seurat.rds',   #Liver3
    'human_adult_liver4_1_seurat.rds', #Liver4
    'human_adult_liver4_2_seurat.rds', #Liver5
    'human_fetal_brain3_seurat.rds'    #Brain1
    )

file_list=as.list(paste0(input_path,file_names))
seurat_ori_list=lapply(file_list, function(x){return(readRDS(x))})
counts_list=lapply(seurat_ori_list, function(x){
    set.seed(123)
    this_counts=Seurat::GetAssayData(x,layer = "counts")
    this_index=sample(1:ncol(this_counts), 2000)
    return( this_counts[,this_index])
    })

coval_seurat_list=lapply( counts_list, .counts2seurat)
coval_input_list=lapply(coval_seurat_list, .seurat2input)
saveRDS(coval_input_list,file='rds/step05_special_coval_input_list.rds')

source('coval.R')
this_result=.pca_fit(coval_input_list, weight=0.1, pc_num=30)
this_pca=this_result$pca[MAP[,2], ]
evaluateMethod(obj, this_pca)


tmp_obj=obj
this_pca=this_pca
rownames(this_pca)=colnames(tmp_obj)
tmp_obj@reductions$pca <- CreateDimReducObject(
        embeddings = this_pca,
        key = "PC_",
        assay = DefaultAssay(tmp_obj)
        )
tmp_obj <- RunUMAP(
        tmp_obj,
        dims = 1:30,
        reduction = "pca",
        verbose = T
        )
this_umap=Embeddings( tmp_obj, 'umap')
saveRDS(this_umap, file='rds/step05_coval_w0.1_umap.rds')

BATCH=obj$Method
CELLTYPE=obj$CellType
BATCH_COL=base_palette[as.factor(BATCH)]
CELLTYPE_COL=base_palette[as.factor(CELLTYPE)]

pdf('pdf/step05_coval_sp_w0.1_umap.pdf')
this_weight=0.1
set.seed(123)
this_index=sample(1:nrow(this_umap),nrow(this_umap))
rand_umap=this_umap[this_index,]
plot(rand_umap, col=BATCH_COL[this_index]  ,cex=0.5,pch=16,main=this_weight)
plot(rand_umap, col=CELLTYPE_COL[this_index],cex=0.5,pch=16,main=this_weight)
dev.off()








