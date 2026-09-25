
setwd('/home/zhangfeng/projects/coval')
reticulate::use_python("/home/toolkit/local_py311/bin/python3.11", required = TRUE)

library(Seurat)
library(SeuratData)
library(SeuratWrappers)
library(ggplot2)
library(patchwork)
options(future.globals.maxSize = 1e9)

obj=readRDS('rds/step01_obj.rds')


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


saveRDS(obj,file='rds/step02_allmethod_obj.rds')



