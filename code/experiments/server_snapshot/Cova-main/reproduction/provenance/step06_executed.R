invisible(NULL)
reticulate::use_python(Sys.getenv("RETICULATE_PYTHON"), required = TRUE)
library(Seurat)
library(SeuratData)
library(SeuratWrappers)
library(ggplot2)
library(patchwork)
options(future.globals.maxSize = 3e+10)
source("/home/dt2024/dt2024020307/Feng_bioinformatics/Cova-main/cova.R")
input_path = "/home/database/data/atlas/HCL_2020_analysis/step02_go_out/"
file_names = c("human_adult_liver1_1_seurat.rds", "human_adult_liver1_2_seurat.rds", 
    "human_adult_liver2_seurat.rds", "human_adult_liver4_1_seurat.rds", 
    "human_adult_liver4_2_seurat.rds", "human_fetal_brain3_seurat.rds")
file_list = as.list(paste0(input_path, file_names))
seurat_list = lapply(file_list, function(x) {
    return(readRDS(x))
})
input_list = lapply(seurat_list, function(x) {
    return(.seurat2input(x))
})
this_result = .pca_fit(input_list, weight = c(0.5, 0.5, 0.5, 
    0.5, 0.5, 0.1), pc_num = 100)
this_pca = this_result$pca
this_umap_fit = uwot::umap(this_pca, metric = "cosine", verbose = TRUE, 
    ret_model = TRUE)
this_umap = uwot::umap_transform(this_pca, this_umap_fit, verbose = TRUE)
saveRDS(this_result, file = "rds/step06_cova_result.rds")
saveRDS(this_umap_fit, file = "rds/step06_cova_umap_fit.rds")
saveRDS(this_umap, file = "rds/step06_cova_umap.rds")
batch = this_result$batch
BATCH = batch
CELLTYPE = BATCH
CELLTYPE[which(batch == "batch_1")] = "Adult_Liver_Cells"
CELLTYPE[which(batch == "batch_2")] = "Adult_Liver_Cells"
CELLTYPE[which(batch == "batch_3")] = "Adult_Liver_Cells"
CELLTYPE[which(batch == "batch_4")] = "Adult_Liver_Cells"
CELLTYPE[which(batch == "batch_5")] = "Adult_Liver_Cells"
CELLTYPE[which(batch == "batch_6")] = "Fetal_Brain_Cells"
BATCH_COL = base_palette[as.factor(BATCH)]
CELLTYPE_COL = base_palette[as.factor(CELLTYPE)]
pdf("pdf/step06_cova_users_umap.pdf")
this_weight = "users"
set.seed(123)
this_index = sample(1:nrow(this_umap), nrow(this_umap))
rand_umap = this_umap[this_index, ]
plot(rand_umap, col = BATCH_COL[this_index], cex = 0.2, pch = 16, 
    main = this_weight)
plot(rand_umap, col = CELLTYPE_COL[this_index], cex = 0.2, pch = 16, 
    main = this_weight)
dev.off()
new_seurat = readRDS(paste0(input_path, "human_fetal_brain4_seurat.rds"))
new_scale.data = Seurat::GetAssayData(new_seurat, layer = "scale.data")
new_pca = .pca_pred(new_scale.data, this_result, 0.1)
new_umap = uwot::umap_transform(new_pca, this_umap_fit, verbose = TRUE)
pdf("pdf/step06_cova_add_umap.pdf")
this_weight = "add"
plot(this_umap, col = "grey70", cex = 0.2, pch = 16, main = this_weight)
points(new_umap, col = "indianred3", cex = 0.2, pch = 16)
dev.off()
all_pca = rbind(this_pca, new_pca)
all_batch = c(batch, rep("batch_7", nrow(new_pca)))
all_umap = uwot::umap(all_pca, metric = "cosine", verbose = TRUE)
pdf("pdf/step06_cova_all_umap.pdf")
this_weight = "all"
set.seed(123)
plot(all_umap, col = "grey70", cex = 0.2, pch = 16, main = this_weight)
points(all_umap[which(all_batch == "batch_6"), ], col = "skyblue3", 
    cex = 0.2, pch = 16)
points(all_umap[which(all_batch == "batch_7"), ], col = "indianred3", 
    cex = 0.2, pch = 16)
dev.off()
saveRDS(all_umap, file = "rds/step06_cova_all_umap.rds")
