setwd('/home/zhangfeng/projects/coval')
input_path='/home/database/data/atlas/HCL_2020_analysis/step02_go_out/'
seurat_files <- list.files(path = input_path, pattern = "_seurat\\.rds$", full.names = TRUE)

saveRDS(seurat_files,'rds/step07_seurat_files.rds')

library(Seurat)
for(seurat_file in seurat_files){
     print(seurat_file)
     this_seurat=readRDS(seurat_file)
     this_input=list()
     this_input$scale.data=Seurat::GetAssayData(this_seurat,layer = "scale.data")
     this_input$loadings=this_seurat@reductions$pca@feature.loadings
     saveRDS(this_input, paste0(seurat_file,'.input.rds' ))
     }



