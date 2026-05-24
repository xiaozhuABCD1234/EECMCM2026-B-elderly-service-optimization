import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np

RESULTS_DIR = BASE_DIR / "data" / "results"
OUT_DIR = RESULTS_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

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
    "legend.handlelength": 1.0,
    "legend.handleheight": 0.6,
    "legend.labelspacing": 0.3,
    "grid.alpha": 0.12,
    "grid.linestyle": "-",
    "grid.linewidth": 0.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "xtick.major.width": 0.4,
    "ytick.major.width": 0.4,
    "xtick.color": "#888888",
    "ytick.color": "#888888",
})

CS = "#5B7FB4"
CM = "#CCB35F"
CD = "#D47171"
CG = "#7DB37D"
CK = "#3D3D3D"


def save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


def plot_scenario_comparison():
    csv_path = RESULTS_DIR / "4.2_sensitivity_comparison.csv"
    if not csv_path.exists():
        print(f"  文件不存在: {csv_path}")
        return
    df = pd.read_csv(csv_path)
    scenarios = df["场景"].values
    x = np.arange(len(scenarios))
    w = 0.50

    coverage = df["覆盖率"].values
    s_val = df["Q3加权满意度"].values
    s3_val = df["Q3平均S3"].values
    profit = df["Q3年利润_万元"].values
    subsidy = df["年补贴_万元"].values

    fig, axes = plt.subplots(2, 2, figsize=(6.5, 5.0))
    fig.subplots_adjust(hspace=0.32, wspace=0.35)
    fig.suptitle("灵敏度分析各场景对比", fontsize=10)

    ax = axes[0, 0]
    ax.bar(x, coverage, w, color=CS, zorder=3, edgecolor="white", linewidth=0.3)
    for i, v in enumerate(coverage):
        ax.text(i, v + 1.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=7, color=CS)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=7)
    ax.set_ylabel("覆盖率（%）")
    ax.set_title("人口覆盖率")
    ax.set_ylim(0, max(coverage) * 1.18)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    ax = axes[0, 1]
    w2 = 0.28
    ax.bar(x - w2 / 2, s_val, w2, color=CS, zorder=3, edgecolor="white", linewidth=0.3, label="综合满意度 S")
    ax.bar(x + w2 / 2, s3_val, w2, color=CG, zorder=3, edgecolor="white", linewidth=0.3, label="价格满意度 S₃")
    for i, v in enumerate(s_val):
        ax.text(i - w2 / 2, v + 0.006, f"{v:.4f}", ha="center", va="bottom", fontsize=6.5, color=CS)
    for i, v in enumerate(s3_val):
        ax.text(i + w2 / 2, v + 0.006, f"{v:.4f}", ha="center", va="bottom", fontsize=6.5, color=CG)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=7)
    ax.set_ylabel("满意度分值")
    ax.set_title("平均满意度")
    ax.set_ylim(0, 1.12)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    ax = axes[1, 0]
    ax.bar(x, profit, w, color=CD, zorder=3, edgecolor="white", linewidth=0.3)
    for i, v in enumerate(profit):
        ax.text(i, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=7, color=CD)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=7)
    ax.set_ylabel("金额（万元/年）")
    ax.set_title("年利润（Q3）")
    ax.set_ylim(0, max(profit) * 1.25)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    ax = axes[1, 1]
    ax.bar(x, subsidy, w, color=CM, zorder=3, edgecolor="white", linewidth=0.3)
    for i, v in enumerate(subsidy):
        ax.text(i, v + 2.0, f"{v:.1f}", ha="center", va="bottom", fontsize=7, color=CM)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=7)
    ax.set_ylabel("金额（万元/年）")
    ax.set_title("年补贴总额")
    ax.set_ylim(0, max(subsidy) * 1.18)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    save(fig, "q4_scenario_comparison")


def main():
    print("生成 Q4 灵敏度分析可视化...")
    plot_scenario_comparison()
    print(f"完成！输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
