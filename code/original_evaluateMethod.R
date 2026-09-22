evaluateMethod <- function(this_seurat, this_dr) {
    rownames(this_dr) = colnames(this_seurat)
    this_seurat[["dr"]] <- CreateDimReducObject(embeddings = this_dr, 
        key = "DR_", assay = DefaultAssay(this_seurat))
    asw_celltype <- SeuratIntegrate::ScoreASW(object = this_seurat, 
        cell.var = "CellType", what = "dr", dist.package = "Rfast")
    asw_batch <- SeuratIntegrate::ScoreASW(object = this_seurat, 
        cell.var = "Method", what = "dr", dist.package = "Rfast")
    meta_data <- this_seurat@meta.data[, c("Method", "CellType")]
    res <- lisi::compute_lisi(this_dr, meta_data, c("Method", 
        "CellType"))
    iLISI = mean(res$Method)
    cLISI = mean(res$CellType)
    result = list()
    result$asw_batch = asw_batch
    result$asw_celltype = asw_celltype
    result$lisi_batch = iLISI
    result$lisi_celltype = cLISI
    return(result)
}
