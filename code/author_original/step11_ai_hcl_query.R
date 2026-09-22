

setwd('/home/zhangfeng/projects/coval')

reticulate::use_python("/home/toolkit/local_py311/bin/python3.11", required = TRUE)

library(Seurat)
library(SeuratData)
library(SeuratWrappers)
library(ggplot2)
library(patchwork)
options(future.globals.maxSize = 10e10)
source('cova.R')


library(data.table)
library(Seurat)
dt <- fread("rds/GSE104323_10X_expression_data_V2.tab.gz", sep = "\t", data.table = F)
rownames(dt) <- dt[,1]
dt <- dt[,-1]

dt[1:5,1:5]


source('cova.R')
obj=.counts2seurat(dt, GN=3000, PCNUM=30)

brain=obj
saveRDS(brain, file='rds/step11_brain.rds')

this_seurat=brain
this_input=list()
this_input$scale.data=Seurat::GetAssayData(this_seurat,layer = "scale.data")
this_input$loadings=this_seurat@reductions$pca@feature.loadings
rownames(this_input$scale.data)=toupper( rownames(this_input$scale.data) )
rownames(this_input$loadings)=toupper(rownames(this_input$loadings))

result=readRDS('rds/step08_all_fastload.rds')
ref=readRDS('rds/step10_hcl_clst_pca_l2.rds')

this_pca=.pca_pred(this_input$scale.data, result, weight=0.1)
this_nn=FNN::get.knnx(ref,this_pca,k=1)
clstnum=sort(table(rownames(ref)[this_nn$nn.index[,1]]),decreasing = TRUE)
used_clst=clstnum[which(clstnum>200)]

all_clst=rownames(ref)
all_has_brain=grepl("fetal_brain", all_clst, ignore.case = TRUE)
length(which(all_has_brain))
#41
length(all_clst)
#1541

has_brain <- grepl("fetal_brain", names(used_clst), ignore.case = TRUE)

length(used_clst)
#25
length(which(has_brain))
#8


fisher.test(cbind(c(8,17),c(33,1483)))
#p-value = 9.6e-08


pdf('pdf/step11_barplot.pdf',width=20,height=10)
COL=rep('grey70',length(used_clst))
COL[which(has_brain)]='indianred3'
barplot(used_clst,col=COL)
dev.off()


write.table(file='rds/step11_ai_1541clst.txt', all_clst, sep='\t',row.names=FALSE,col.names=FALSE,quote=F)

write.table(file='rds/step11_ai_25clst.txt',paste0(names(used_clst),': ',used_clst,' cells; '),sep='\t',row.names=FALSE,col.names=FALSE,quote=F)







