
setwd('/home/zhangfeng/projects/coval')
input_path='/home/database/data/atlas/HCL_2020_analysis/step02_go_out/'
rds_list <- list.files(path = input_path, pattern = "\\.input\\.rds$", full.names = TRUE)
input_list <- lapply(rds_list, function(x){return( readRDS(x) )})

source('cova.R')
reticulate::use_python("/home/toolkit/alt/bin/python3.11", required = TRUE)

weight=0.1
pc_num=150

result=.pca_fit(input_list, weight, pc_num)
saveRDS(result, file='rds/step08_all.rds')

pca=result$pca
write.table(pca, file='rds/step08_all_pca.csv',sep=',',row.names=FALSE, col.names=FALSE,quote=FALSE)



fast_result=list()
fast_result$target_op=result$target_op
fast_result$rot=result$rot
saveRDS(fast_result,file='rds/step08_all_fastload.rds')


