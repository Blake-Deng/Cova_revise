
setwd('/home/zhangfeng/projects/coval')
reticulate::use_python("/home/toolkit/local_py311/bin/python3.11", required = TRUE)

library(Seurat)
library(SeuratData)
library(SeuratWrappers)
library(ggplot2)
library(patchwork)
options(future.globals.maxSize = 3e10)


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
batch_list=lapply(1:length(counts_list), function(i){return( rep(paste0('batch_',i), ncol(counts_list[[i]])))})
batch=do.call(c, batch_list)
common_genes <- Reduce(intersect, lapply(counts_list, rownames))
aligned_list <- lapply(counts_list, function(x) {
    return(x[common_genes, ])
    })
counts=do.call(cbind, aligned_list)
colnames(counts)=paste0(batch,'_',colnames(counts))
obj=CreateSeuratObject(counts = counts, min.cells = 0, min.features = 0)
obj$Method=batch
obj[["RNA"]] <- split(obj[["RNA"]], f = obj$Method)
obj <- NormalizeData(obj)
obj <- FindVariableFeatures(obj)
obj <- ScaleData(obj)
obj <- RunPCA(obj)

obj$CellType=obj$Method
obj$CellType[which(batch=='batch_1')]='Adult_Liver_Cells'
obj$CellType[which(batch=='batch_2')]='Adult_Liver_Cells'
obj$CellType[which(batch=='batch_3')]='Adult_Liver_Cells'
obj$CellType[which(batch=='batch_4')]='Adult_Liver_Cells'
obj$CellType[which(batch=='batch_5')]='Adult_Liver_Cells'
obj$CellType[which(batch=='batch_6')]='Fetal_Brain_Cells'


saveRDS(obj,file='rds/step04_obj.rds')


#######################

print('seurat.cca')
Sys.time()
obj <- IntegrateLayers(
  object = obj, method = CCAIntegration,
  orig.reduction = "pca", new.reduction = "integrated.cca",
  verbose = TRUE
)
Sys.time()


print('seurat.rpca')
Sys.time()
obj <- IntegrateLayers(
  object = obj, method = RPCAIntegration,
  orig.reduction = "pca", new.reduction = "integrated.rpca",
  verbose = TRUE
)
Sys.time()


print('harmony')
Sys.time()
obj <- IntegrateLayers(
  object = obj, method = HarmonyIntegration,
  orig.reduction = "pca", new.reduction = "harmony",
  verbose = TRUE
)
Sys.time()

print('fastMNN')
Sys.time()
obj <- IntegrateLayers(
  object = obj, method = FastMNNIntegration,
  new.reduction = "integrated.mnn",
  verbose = TRUE
)
Sys.time()



obj <- RunUMAP(obj, reduction = "integrated.cca", dims = 1:30, reduction.name = "umap.cca")
obj <- RunUMAP(obj, reduction = "integrated.rpca", dims = 1:30, reduction.name = "umap.rpca")
obj <- RunUMAP(obj, reduction = "harmony", dims = 1:30, reduction.name = "umap.harmony")
obj <- RunUMAP(obj, reduction = "integrated.mnn", dims = 1:30, reduction.name = "umap.mnn")
obj <- RunUMAP(obj, reduction = 'pca',dims = 1:30, reduction.name = "umap.ori")

saveRDS(obj,file='rds/step04_allmethod_obj.rds')





