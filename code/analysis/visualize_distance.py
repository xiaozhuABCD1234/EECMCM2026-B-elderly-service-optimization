"""
距离矩阵可视化 —— 小区间距离热力图 + 1000m 覆盖范围分析
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import pandas as pd
import numpy as np
from pathlib import Path


# ==================== 路径 ====================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUT_DIR = DATA_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ==================== 全局样式 ====================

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
    "lines.linewidth": 1.3,
})

CS = "#5B7FB4"
CM = "#CCB35F"
CD = "#D47171"
CK = "#3D3D3D"


def save(fig, name: str):
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


# ==================== 数据读取 ====================

def load_data():
    df = pd.read_csv(DATA_DIR / "distance_matrix.csv", index_col=0)
    df.columns = df.columns.str.strip()
    df.index = df.index.str.strip()
    return df


# ==================== 图1: 距离矩阵热力图 ====================

def plot_heatmap(df):
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    communities = df.index.tolist()
    data = df.values.astype(float)

    # 自定义颜色: 蓝(0) → 白(1000) → 红(1800)
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "dist", ["#5B7FB4", "#F0F0F0", "#D47171"]
    )

    im = ax.imshow(data, cmap=cmap, vmin=0, vmax=1800, aspect="auto")

    # 标注数值
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            if i == j:
                color = "#999999"
                text = "—"
            else:
                color = "white" if v < 500 or v > 1500 else "#333333"
                text = f"{int(v)}"
            ax.text(j, i, text, ha="center", va="center", fontsize=7.5, color=color)

    ax.set_xticks(range(len(communities)))
    ax.set_xticklabels(communities)
    ax.set_yticks(range(len(communities)))
    ax.set_yticklabels(communities)
    ax.set_xlabel("目标小区")
    ax.set_ylabel("起始小区")
    ax.set_title("各小区间距离矩阵热力图")

    # 1000m 分界线标注
    ax.axhline(y=9.5, color=CK, linewidth=0.8, alpha=0.3)
    ax.axvline(x=-0.5, color=CK, linewidth=0.8, alpha=0.3)

    cbar = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
    cbar.set_label("距离（米）")
    cbar.ax.axhline(y=1000 / 1800 * cbar.ax.get_ylim()[1], color=CK,
                     linewidth=1.2, linestyle="--", alpha=0.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#cccccc")
        spine.set_linewidth(0.4)

    ax.tick_params(bottom=True, left=True)
    fig.tight_layout(pad=0.6)
    save(fig, "distance_heatmap")


# ==================== 图2: 1000m 覆盖范围 ====================

def plot_coverage(df):
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    communities = df.index.tolist()
    data = df.values.astype(float)

    counts = []
    for i, c in enumerate(communities):
        # 统计该小区到其它小区 ≤1000m 的数量（不含自身）
        cnt = ((data[i, :] <= 1000) & (data[i, :] > 0)).sum()
        counts.append(cnt)

    sort_idx = np.argsort(counts)[::-1]
    sorted_comm = [communities[i] for i in sort_idx]
    sorted_cnt = [counts[i] for i in sort_idx]

    # 按覆盖数量着色
    colors = [CS if c >= 7 else CM if c >= 5 else CD for c in sorted_cnt]
    bars = ax.bar(range(len(sorted_cnt)), sorted_cnt, color=colors, width=0.55,
                  zorder=3, edgecolor="white", linewidth=0.3)

    for i, (c, v) in enumerate(zip(sorted_comm, sorted_cnt)):
        ax.text(i, v + 0.15, f"{v}", ha="center", va="bottom",
                fontsize=8.5, color="#444444", fontweight="bold")

    ax.set_xticks(range(len(sorted_comm)))
    ax.set_xticklabels(sorted_comm)
    ax.set_xlabel("小区")
    ax.set_ylabel("可覆盖小区数")
    ax.set_title("各小区 1000m 半径内可覆盖的其他小区数量")
    ax.set_ylim(0, max(counts) + 1.2)
    ax.set_yticks(range(0, max(counts) + 2))
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    # 图例说明颜色含义
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=CS, label="高覆盖（≥7）"),
        Patch(facecolor=CM, label="中覆盖（5~6）"),
        Patch(facecolor=CD, label="低覆盖（≤4）"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=7.5,
              handlelength=1.0, handleheight=0.6)

    fig.tight_layout(pad=0.6)
    save(fig, "coverage_range_1000m")


# ==================== Main ====================

def main():
    print("读取距离矩阵...")
    df = load_data()

    print("\n距离矩阵统计:")
    print(f"  小区数量: {df.shape[0]}")
    print(f"  距离范围: {df.values.min():.0f} ~ {df.values.max():.0f} 米")
    print(f"  平均距离: {df.values[df.values > 0].mean():.0f} 米")

    # 1000m 覆盖统计
    data = df.values.astype(float)
    coverage = {}
    for i, c in enumerate(df.index):
        cnt = ((data[i, :] <= 1000) & (data[i, :] > 0)).sum()
        coverage[c] = cnt
    print(f"\n  1000m 覆盖范围:")
    for c, cnt in sorted(coverage.items(), key=lambda x: -x[1]):
        print(f"    小区{c}: {cnt} 个")

    print("\n生成图表:")
    plot_heatmap(df)
    plot_coverage(df)

    print(f"\n完成！输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
