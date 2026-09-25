#!/home/toolkit/local_py311/bin/python3

import numpy as np
import pandas as pd
import umap
import matplotlib.pyplot as plt
from datashader import Canvas, transfer_functions as tf

# ======================
# 1. 读取 R 导出的 PCA
# ======================
pca_path = "rds/step08_all_pca.csv"
X = np.loadtxt(pca_path, delimiter=",")  # 超快、超稳、适合大矩阵
print("PCA矩阵形状:", X.shape)  # 输出 (1300000, 50) 之类


# ======================
# 2. 运行 UMAP
# ======================
print("正在计算UMAP...")
reducer = umap.UMAP(
    n_neighbors=15,
    metric="cosine",
    min_dist=0.01,
    n_jobs=30,  # 多核加速
    verbose=True
)
umap_coords = reducer.fit_transform(X)

# 保存 UMAP 结果（方便以后直接画图）
np.savetxt("rds/step09_all_umap.csv", umap_coords, delimiter=",", fmt="%.6f")


# ======================
# 3. 极速绘图（130万细胞专用）
# ======================
print("正在绘制UMAP...")
df = pd.DataFrame({
    "UMAP1": umap_coords[:, 0],
    "UMAP2": umap_coords[:, 1]
})
# datashader 秒画百万点（不卡、不爆内存）
canvas = Canvas(plot_width=1000, plot_height=800)
agg = canvas.points(df, "UMAP1", "UMAP2")
img = tf.shade(agg, cmap=["lightblue", "darkblue"])
# 保存高清图片
img.to_pil().save("pdf/step09_all_umap.png")

