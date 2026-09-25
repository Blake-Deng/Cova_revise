library(irlba)
library(Matrix)
library(FNN)
library(matrixStats)
library(reticulate)
epsilon = 1e-10 


base_palette <- c(
  "#4C78B8", "#E15759", "#72B27F", "#F59A63", "#8A72AC",
  "#EDC948", "#5DA9CA", "#FF9DA9", "#6AC1B8", "#D67192",
  "#93C2DB", "#A16F69", "#82A04D", "#EAB57E", "#B478D1",
  "#529E73", "#D97E5F", "#6F86B8", "#E2A2E3", "#86C5A8",
  "#B26060", "#A8A833", "#749474", "#E088A8", "#638CB8",
  "#CAA272", "#64B492", "#B582B0", "#88A666", "#D19069",
  "#7399B8", "#E4788E", "#99C282", "#C282D9", "#69A8A8"
)


.agg_mat_fast <- function(data, cluster) {
    library(Matrix)
    if (!inherits(data, "dgCMatrix")) data <- as(data, "dgCMatrix")
    cluster <- factor(cluster)
    cells <- seq_len(ncol(data))
    cls_idx <- as.integer(cluster)
    weights <- sparseMatrix(
        i = cells,
        j = cls_idx,
        x = 1,
        dims = c(ncol(data), nlevels(cluster))
        )
    res <- data %*% weights
    colnames(res) <- levels(cluster)
    rownames(res) <- rownames(data)
    return(as.matrix(res))
    }

.avg_mat_fast <- function(data, cluster) {
    library(Matrix)
    if (!inherits(data, "dgCMatrix")) data <- as(data, "dgCMatrix")
    cluster <- factor(cluster)
    cells <- seq_len(ncol(data))
    cls_idx <- as.integer(cluster)
    weights <- sparseMatrix(
        i = cells,
        j = cls_idx,
        x = 1,
        dims = c(ncol(data), nlevels(cluster))
        )
    col_sums <- colSums(weights)
    weights <- t(t(weights) / col_sums)
    res <- data %*% weights
    colnames(res) <- levels(cluster)
    rownames(res) <- rownames(data)
    return(as.matrix(res)) 
    }

.l2_norm <- function(mat) {
    row_norms <- sqrt(rowSums(mat^2) + epsilon)
    return(mat / row_norms)
    }

.counts2seurat <-function(counts, GN=3000, PCNUM=30 ){
    print('counts2seurat...')
    print(Sys.time())
    library(Seurat)
    library(dplyr)
    this_seurat=CreateSeuratObject(counts = counts, min.cells = 0, min.features = 0)
    this_seurat[["percent.mt"]] <- PercentageFeatureSet(this_seurat,pattern = "(?i)^mt-")
    ######################
    this_seurat <- NormalizeData(object = this_seurat, normalization.method = "LogNormalize", scale.factor = 10000)
    this_seurat=FindVariableFeatures(object = this_seurat, selection.method = "vst", nfeatures = GN)
    this_seurat <- ScaleData(object = this_seurat, features = VariableFeatures(object = this_seurat))
    this_seurat <- RunPCA(object = this_seurat, npcs=PCNUM, ndims.print=1,nfeatures.print=1)
    ######################
    print(Sys.time())
    print('Finished')
    return(this_seurat)
    }

.seurat2input = function(this_seurat){
    this_input=list()
    this_input$scale.data=Seurat::GetAssayData(this_seurat,layer = "scale.data")
    this_input$loadings=this_seurat@reductions$pca@feature.loadings
    return(this_input)
    }


.calUMAP<-function(this_pca){
    this_umap=uwot::umap( X  = this_pca,n_neighbors = 30, n_components = 2,
        metric = "cosine",n_epochs = 500,min_dist = 0.1,learning_rate = 1.0,
        spread = 1,init = "spectral",verbose = TRUE,fast_sgd = FALSE, ret_nn = FALSE )
    return(this_umap)
    }


.fix_pcl = function(this_pcl, all_vg) {
    fix_pcl = matrix(0, nrow = length(all_vg), ncol = ncol(this_pcl))
    rownames(fix_pcl) = all_vg
    colnames(fix_pcl) = colnames(this_pcl)
    ridx = match(rownames(this_pcl), all_vg)
    fix_pcl[ridx, ] = this_pcl
    return(fix_pcl)
    }

.fix_pc = function(scale.data, used_rot){
    np <- reticulate::import("numpy")
    rn_scale = rownames(scale.data)
    rn_rot   = rownames(used_rot)
    common_genes = intersect(rn_scale, rn_rot)
    fix_pc =  np$matmul( t(scale.data[common_genes, , drop = FALSE]) ,  used_rot[common_genes, , drop = FALSE] ) 
    rownames(fix_pc)=colnames(scale.data)
    colnames(fix_pc)=colnames(used_rot)
    return(fix_pc)
    }


.fit_op = function(fix_pc, weight,  weighted_target_op){
    np <- reticulate::import("numpy")
    this_cov = cov(fix_pc)
    this_eig <- eigen(this_cov)
    whitening_op_p1 <- np$matmul( this_eig$vectors , diag(1/sqrt(pmax(this_eig$values, epsilon))) )
    whitening_op <- np$matmul( whitening_op_p1, t(this_eig$vectors) )
    this_op_p1 <- np$matmul( this_eig$vectors , diag(sqrt(pmax(this_eig$values, 0))) )
    this_op <- np$matmul(  this_op_p1, t(this_eig$vectors) )
    fit_op_p1 <-  whitening_op
    fit_op_p2 <- (1-weight)*this_op + weighted_target_op
    fit_op <- np$matmul( fit_op_p1 , fit_op_p2 )
    return(fit_op)    
    }



.input2fixpc<-function( input_list, pc_num=30){
    np <- reticulate::import("numpy")
    pcl_list=lapply(input_list, function(x){return(x$loadings)})
    vg_list=lapply(pcl_list, function(x){return( rownames(x) )})
    all_vg=unique( Reduce(c, vg_list) )
    ####################
    print('fix missing genes and combine pca loadings ...')
    fix_pcl_list=lapply(pcl_list, .fix_pcl, all_vg)
    pcl=do.call(cbind, fix_pcl_list)
    pcl_irlba=irlba::irlba(pcl, nv=pc_num)
    used_rot = sweep( pcl_irlba$u, 2, pcl_irlba$d, "*"  )
    #####################
    rownames( used_rot ) =all_vg
    colnames( used_rot ) =paste0('PC',1:ncol(used_rot))
    #####################
    print('fix missing genes in scale.data and get pcs ...')
    sdata_list = lapply( input_list, function(x){return(x$scale.data)})
    fixpc_list = lapply( sdata_list, .fix_pc, used_rot )
    ################
    result=list()
    result$fixpc_list=fixpc_list
    result$rot=used_rot
    return(result) 
    } 


.pca_fit<-function(input_list, weight=0.5, pc_num=50 ){
    #################################
    if(length(weight)<length(input_list)){ weight=rep(weight[1],length(input_list))}
    ##################################
    print(Sys.time())
    #reticulate::use_python("/home/toolkit/alt/bin/python3.11", required = TRUE)
    np <- reticulate::import("numpy")
    result=.input2fixpc( input_list, pc_num )
    fixpc_list = result$fixpc_list
    fixpc_list = lapply(fixpc_list,function(x){return(.l2_norm(x))})
    #####################
    print('calculate target operator...')
    fixpc_cov_list = lapply( fixpc_list, cov )
    sum_cov=Reduce( "+", fixpc_cov_list )
    sum_n=length(fixpc_cov_list)
    target_cov = sum_cov / sum_n
    ########################
    target_eig <- eigen(target_cov)
    target_op_p1 <- np$matmul( target_eig$vectors, diag(sqrt(pmax(target_eig$values, 0))) )
    target_op <- np$matmul(target_op_p1, t(target_eig$vectors))
    weighted_target_op_list <- lapply(1:length(input_list), function(i){return( weight[i] * target_op )} )
    #####################
    print('calculate fit operator...')
    fixop_list=lapply(1:length(input_list),function(i){.fit_op(fixpc_list[[i]],weight[i],weighted_target_op_list[[i]])})
    #####################
    print('combine pcs ...')
    compc_list = lapply(1:length(fixop_list), function(i){return(np$matmul(fixpc_list[[i]], fixop_list[[i]]))})
    compc_list= lapply(compc_list,function(x){return(.l2_norm(x))})
    compc=do.call(rbind, compc_list)
    batch_list=lapply(1:length(fixop_list), function(i){return( rep(paste0('batch_',i), nrow(fixpc_list[[i]])))})
    batch=do.call(c, batch_list)
    ######################
    finalpc=compc
    ######################
    print(Sys.time())
    result$pca=finalpc
    result$batch=batch
    result$target_op=target_op
    result$weight=weight
    return(result)
    }


.pca_pred<-function( scale.data, result, weight=0.5){
    np <- reticulate::import("numpy")
    print(Sys.time())
    fixpc= .fix_pc( scale.data, result$rot )
    fixpc= .l2_norm(fixpc)
    weighted_target_op <- weight * result$target_op
    fitop = .fit_op(fixpc, weight, weighted_target_op)
    predpc= np$matmul(fixpc, fitop)
    predpc= .l2_norm( predpc )
    ########
    finalpc=predpc
    print(Sys.time())
    return(finalpc)
    }


