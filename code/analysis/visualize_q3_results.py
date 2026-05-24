import matplotlib
matplotlib.use("Agg")

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np

from code.common import W1, W2, W3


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
CK = "#3D3D3D"
CG = "#7DB37D"

SERVICES = ["助餐", "日间照料", "上门护理", "康复理疗", "助浴"]


def save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


def load_data():
    pricing = pd.read_csv(RESULTS_DIR / "3.2_station_pricing.csv")
    pricing.columns = pricing.columns.str.strip()
    for c in pricing.columns:
        if pricing[c].dtype == object:
            pricing[c] = pricing[c].str.strip()

    profit = pd.read_csv(RESULTS_DIR / "3.2_profit_analysis.csv")
    profit.columns = profit.columns.str.strip()
    for c in profit.columns:
        if profit[c].dtype == object:
            profit[c] = profit[c].str.strip()

    optimal = pd.read_csv(RESULTS_DIR / "3.2_optimal_pricing.csv")
    optimal.columns = optimal.columns.str.strip()
    for c in optimal.columns:
        if optimal[c].dtype == object:
            optimal[c] = optimal[c].str.strip()

    solution = pd.read_csv(RESULTS_DIR / "2.1_optimal_solution.csv")
    solution.columns = solution.columns.str.strip()
    for c in solution.columns:
        if solution[c].dtype == object:
            solution[c] = solution[c].str.strip()

    return pricing, profit, optimal, solution


def plot_price_comparison(pricing):
    stations = sorted(pricing["站点"].unique())
    fig, axes = plt.subplots(1, 3, figsize=(8.5, 3.2))
    fig.subplots_adjust(wspace=0.35, left=0.06, right=0.98, top=0.88)
    fig.suptitle("各站点服务定价对比", fontsize=10)

    for ax, st in zip(axes, stations):
        data = pricing[pricing["站点"] == st]
        svc = data["服务项目"].values
        base = data["基准价_元"].values
        opt = data["定价_元"].values
        mults = data["价格倍数"].values

        x = np.arange(len(svc))
        w = 0.30
        ax.bar(x - w / 2, base, w, color="#BBBBBB", zorder=3,
               edgecolor="white", linewidth=0.3, label="基准价")
        ax.bar(x + w / 2, opt, w, color=CS, zorder=3,
               edgecolor="white", linewidth=0.3, label="最优定价")

        for i in range(len(svc)):
            ax.text(i + w / 2, opt[i] + 0.8, f"{opt[i]:.1f}",
                    ha="center", va="bottom", fontsize=6.5, color=CS)

        ax.set_xticks(x)
        ax.set_xticklabels(svc, fontsize=6.5, rotation=25, ha="right")
        if len(set(np.round(mults, 6))) == 1:
            ax.set_title(f"站点 {st}（统一乘数 = {mults[0]:.4f}）", fontsize=9)
        else:
            ax.set_title(f"站点 {st}（各服务独立定价）", fontsize=9)
        ax.set_ylim(0, base.max() * 1.28)
        ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1),
                  borderaxespad=0, fontsize=6.5)
        ax.grid(True, axis="y")
        ax.tick_params(bottom=True, left=True)

    save(fig, "q3_p1_price_comparison")


def plot_revenue_breakdown(profit):
    stations = profit["站点"].values
    x = np.arange(len(stations))
    w = 0.50

    rev = profit["年营收_元"].values / 10000
    cost = profit["年直接支出_元"].values / 10000
    subsidy = profit["年补贴_元"].values / 10000
    prof = profit["年利润_元"].values / 10000

    fig, ax = plt.subplots(figsize=(5.5, 3.2))

    ax.bar(x - w / 2, rev, w, color=CS, zorder=3,
           edgecolor="white", linewidth=0.3, label="年营收")
    ax.bar(x + w / 2, cost, w, color=CM, zorder=3,
           edgecolor="white", linewidth=0.3, label="年直接支出")

    for i in range(len(stations)):
        ax.text(x[i] - w / 2, rev[i] + rev.max() * 0.035, f"{rev[i]:.0f}",
                ha="center", va="bottom", fontsize=6, color=CS)
        ax.text(x[i] + w / 2, cost[i] + rev.max() * 0.035, f"{cost[i]:.0f}",
                ha="center", va="bottom", fontsize=6, color=CM)

        ann = (f"利润 {prof[i]:.1f}万\n"
               f"补贴 +{subsidy[i]:.0f}万\n"
               f"{profit['利润率'].iloc[i]}")
        ax.text(x[i], -rev.max() * 0.08, ann, ha="center", va="top",
                fontsize=6, color=CK)

    ax.set_xticks(x)
    ax.set_xticklabels([f"站点{s}" for s in stations])
    ax.set_ylabel("金额（万元/年）")
    ax.set_title("各站点营收与支出（含利润与补贴明细）")
    ax.set_ylim(-rev.max() * 0.25, rev.max() * 1.18)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    fig.tight_layout(pad=0.6)
    save(fig, "q3_p2_revenue_breakdown")


def plot_satisfaction_composition(optimal):
    covered = optimal[optimal["分配站点"] != "无"].sort_values("小区")
    communities = covered["小区"].values
    n = len(communities)

    s1 = covered["距离满意度S1"].values
    s2 = covered["响应满意度S2"].values
    s3 = covered["S3满意度"].values
    s_total = covered["总体满意度"].values

    w_s1 = W1 * s1
    w_s2 = W2 * s2
    w_s3 = W3 * s3

    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    x = np.arange(n)
    w = 0.55

    ax.bar(x, w_s1, w, color=CS, zorder=3,
           edgecolor="white", linewidth=0.3, label=f"{W1} × S₁（距离）")
    ax.bar(x, w_s2, w, bottom=w_s1, color=CM, zorder=3,
           edgecolor="white", linewidth=0.3, label=f"{W2} × S₂（响应）")
    ax.bar(x, w_s3, w, bottom=w_s1 + w_s2, color=CD, zorder=3,
           edgecolor="white", linewidth=0.3, label=f"{W3} × S₃（价格）")

    for i in range(n):
        ax.text(i, w_s1[i] + w_s2[i] + w_s3[i] + 0.02, f"{s_total[i]:.3f}",
                ha="center", va="bottom", fontsize=6.5, color=CK)

    ax.set_xticks(x)
    ax.set_xticklabels([f"小区{c}" for c in communities])
    ax.set_ylabel(f"S = {W1}·S₁ + {W2}·S₂ + {W3}·S₃")
    ax.set_title("各社区满意度权重分解")
    ax.set_ylim(0, 1.18)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    fig.tight_layout(pad=0.6)
    save(fig, "q3_p3_satisfaction_composition")


def plot_accessibility(optimal, solution):
    merged = optimal.merge(
        solution[["小区", "自理老人数", "半失能老人数", "失能老人数"]],
        on="小区", how="left",
    )
    types = ["自理", "半失能", "失能"]
    col_map = {"自理": "自理老人数", "半失能": "半失能老人数", "失能": "失能老人数"}
    colors_list = [CS, CM, CD]

    coverage_rates = []
    avg_s = []
    avg_s3 = []

    for t in types:
        col = col_map[t]
        total = merged[col].sum()
        covered = merged.loc[merged["分配站点"] != "无", col].sum()
        cov_rate = covered / total * 100 if total > 0 else 0

        covered_mask = merged["分配站点"] != "无"
        w_s = np.average(
            merged.loc[covered_mask, "总体满意度"],
            weights=merged.loc[covered_mask, col],
        ) if covered > 0 else 0

        w_s3 = np.average(
            merged.loc[covered_mask, "S3满意度"],
            weights=merged.loc[covered_mask, col],
        ) if covered > 0 else 0

        coverage_rates.append(cov_rate)
        avg_s.append(w_s)
        avg_s3.append(w_s3)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.0, 3.2))
    fig.subplots_adjust(wspace=0.35, left=0.10, right=0.98, top=0.88)
    fig.suptitle("不同老人类型的服务覆盖率（选址决定）与满意度（定价决定）", fontsize=10)

    x = np.arange(len(types))
    w = 0.40

    ax1.bar(x, coverage_rates, w, color=colors_list, zorder=3,
            edgecolor="white", linewidth=0.3)
    for i, v in enumerate(coverage_rates):
        ax1.text(i, v + 1.0, f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=8, color=CK)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{t}老人" for t in types])
    ax1.set_ylabel("覆盖率（%）")
    ax1.set_title("人口覆盖率")
    ax1.set_ylim(0, max(coverage_rates) * 1.22)
    ax1.grid(True, axis="y")
    ax1.tick_params(bottom=True, left=True)

    w2 = 0.30
    x2 = np.arange(len(types))
    ax2.bar(x2 - w2 / 2, avg_s, w2, color=CS, zorder=3,
            edgecolor="white", linewidth=0.3, label="综合满意度 S")
    ax2.bar(x2 + w2 / 2, avg_s3, w2, color=CG, zorder=3,
            edgecolor="white", linewidth=0.3, label="价格满意度 S₃")

    for i, v in enumerate(avg_s):
        ax2.text(i - w2 / 2, v + 0.008, f"{v:.4f}", ha="center", va="bottom",
                 fontsize=6.5, color=CS)
    for i, v in enumerate(avg_s3):
        ax2.text(i + w2 / 2, v + 0.008, f"{v:.4f}", ha="center", va="bottom",
                 fontsize=6.5, color=CG)

    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"{t}老人" for t in types])
    ax2.set_ylabel("满意度分值")
    ax2.set_title("平均满意度")
    ax2.set_ylim(0, 1.15)
    ax2.legend(loc="upper left", bbox_to_anchor=(1.12, 1), borderaxespad=0)
    ax2.grid(True, axis="y")
    ax2.tick_params(bottom=True, left=True)

    save(fig, "q3_p4_accessibility")


def main():
    print("读取数据...")
    pricing, profit, optimal, solution = load_data()

    print("生成图表:")
    print("  图1: 服务定价对比")
    plot_price_comparison(pricing)
    print("  图2: 营收构成")
    plot_revenue_breakdown(profit)
    print("  图3: 满意度权重分解")
    plot_satisfaction_composition(optimal)
    print("  图4: 可及性分析")
    plot_accessibility(optimal, solution)

    print(f"\n完成！输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
