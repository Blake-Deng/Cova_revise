

setwd('/home/zhangfeng/projects/coval')


seurat_files <- readRDS('rds/step07_seurat_files.rds')

clst_list=lapply(1:length(seurat_files),function(i){
    if(i %% 10==1){print(paste0(i,' / ',length(seurat_files)))}
    i_file=seurat_files[i]
    i_seurat=readRDS(i_file)
    i_tissue = sub(".*/step02_go_out/*(.*?)_seurat\\.rds", "\\1", i_file)
    i_clst=i_seurat$clusters
    return(i_clst) 
    })

saveRDS(clst_list,file='rds/step10_clst_list.rds')
clst=do.call(c,clst_list)

result=readRDS('rds/step08_all.rds')
pca_clst_list <- split.data.frame(result$pca, clst)
pca_clst_mean_list = lapply(pca_clst_list, colMeans )


ref_clst = names(pca_clst_list)
ref_pca = do.call(rbind,pca_clst_mean_list)

source('cova.R')
ref_pca = .l2_norm(ref_pca)
rownames(ref_pca)=ref_clst

saveRDS(ref_pca,'rds/step10_hcl_clst_pca_l2.rds')


