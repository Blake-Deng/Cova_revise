packages <- c('Seurat', 'SeuratObject', 'SeuratWrappers', 'Matrix', 'harmony',
              'batchelor', 'BiocParallel', 'irlba', 'FNN', 'matrixStats',
              'reticulate', 'jsonlite', 'digest', 'lisi', 'SeuratIntegrate',
              'Rfast', 'uwot', 'future')
missing <- packages[!vapply(packages, requireNamespace, logical(1), quietly=TRUE)]
for (p in setdiff(packages, missing)) cat(p, as.character(packageVersion(p)), '\n')
if (length(missing)) stop('Missing R packages: ', paste(missing, collapse=', '))
cat('All required R namespaces available.\n')
