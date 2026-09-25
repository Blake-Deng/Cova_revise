args <- commandArgs(trailingOnly=TRUE)
root <- normalizePath(args[1]); work <- file.path(root,'Cova-main/reviewer_work/reviewer_2_l2_ablation')
obj <- readRDS(file.path(root,'Cova-main/reproduction/rds/step02_allmethod_obj.rds'))
write.csv(data.frame(cell=colnames(obj),Method=as.character(obj$Method),CellType=as.character(obj$CellType)),file.path(work,'pbmc_metadata.csv'),row.names=FALSE)
