"""
距离矩阵拓扑地图 —— MDS 重建 2D 坐标，纯拓扑展示
数据来源: data/processed/distance_matrix.csv
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path


# ==================== 路径 ====================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUT_DIR = DATA_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ==================== 样式 ====================

plt.rcParams.update({
    "font.sans-serif": ["Maple Mono NF CN", "Heiti TC", "STHeiti"],
    "axes.unicode_minus": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.05,
    "axes.labelsize": 9,
    "axes.titlesize": 10,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 7.5,
    "legend.frameon": False,
    "grid.alpha": 0.12,
    "grid.linestyle": "-",
    "grid.linewidth": 0.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "xtick.color": "#888888",
    "ytick.color": "#888888",
})

CS = "#5B7FB4"
CM = "#CCB35F"
CD = "#D47171"
CK = "#3D3D3D"


def save(fig, name: str):
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


# ==================== 经典 MDS ====================

def classical_mds(D):
    n = D.shape[0]
    scale = D.max() if D.max() > 0 else 1.0
    Ds = D / scale
    D2 = Ds ** 2
    H = np.eye(n) - np.ones((n, n)) / n
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        B = -0.5 * H @ D2 @ H
    eigvals, eigvecs = np.linalg.eigh(B)
    idx = np.argsort(eigvals)[::-1][:2]
    vals = eigvals[idx]
    vecs = eigvecs[:, idx]
    coords = vecs @ np.diag(np.sqrt(np.maximum(vals, 0))) * scale
    return coords


# ==================== 数据读取 ====================

def load_data():
    df = pd.read_csv(DATA_DIR / "distance_matrix.csv", index_col=0)
    df.columns = df.columns.str.strip()
    df.index = df.index.str.strip()
    return df


def load_solution():
    """读取选址方案（仅用于验证，不在图中显示）"""
    sol = pd.read_csv(BASE_DIR / "data" / "results" / "2.1_optimal_solution.csv")
    return sol


# ==================== 拓扑地图（纯拓扑） ====================

def plot_topology_map(df):
    communities = df.index.tolist()
    D = df.values.astype(float)
    coords = classical_mds(D)

    fig, ax = plt.subplots(figsize=(5.5, 4.5))

    # 画 ≤1000m 的连线（半透明，表示可达关系）
    for i in range(len(communities)):
        for j in range(i + 1, len(communities)):
            if D[i, j] <= 1000:
                ax.plot([coords[i, 0], coords[j, 0]],
                        [coords[i, 1], coords[j, 1]],
                        color=CS, linewidth=0.4, alpha=0.25, zorder=1)

    # 画小区节点
    for i, c in enumerate(communities):
        x, y = coords[i]
        ax.scatter(x, y, s=280, c=CS, zorder=5, edgecolors="white",
                   linewidths=1.2)
        ax.text(x, y, c, ha="center", va="center", fontsize=10,
                color="white", fontweight="bold", zorder=6)

    ax.set_aspect("equal", adjustable="datalim")
    ax.set_title("各小区拓扑位置图（MDS 重建）")

    ax.grid(True, alpha=0.08)
    ax.tick_params(bottom=True, left=True)
    fig.tight_layout(pad=0.6)
    save(fig, "topology_map")


# ==================== Main ====================

def main():
    print("读取数据...")
    df = load_data()
    sol = load_solution()
    communities = df.index.tolist()
    D = df.values.astype(float)
    coords = classical_mds(D)

    # 验证数据一致性
    stations = sol[sol["分配站点"] != "无"]["分配站点"].unique()
    print(f"  数据文件中的站点: {sorted(stations.tolist())}")

    print("\nMDS 重建坐标:")
    for c, (x, y) in zip(communities, coords):
        print(f"  {c}: ({x:7.1f}, {y:7.1f})")

    # 重构误差
    recon = np.zeros_like(D)
    for i in range(len(communities)):
        for j in range(len(communities)):
            recon[i, j] = np.sqrt((coords[i, 0] - coords[j, 0])**2 +
                                    (coords[i, 1] - coords[j, 1])**2)
    err = np.zeros_like(D)
    mask = D > 0
    err[mask] = np.abs(D[mask] - recon[mask]) / D[mask]
    print(f"\n  平均重构误差: {err.mean()*100:.1f}%")
    print(f"  最大重构误差: {err.max()*100:.1f}%")

    print("\n生成拓扑地图...")
    plot_topology_map(df)
    print(f"\n完成！输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
