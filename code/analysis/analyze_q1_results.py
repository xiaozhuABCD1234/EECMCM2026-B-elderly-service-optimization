"""
Q1 结果数据分析与可视化
数据源: data/results/1.1_*, 1.2_*, 1.3_*
输出:   data/results/figures/
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
from pathlib import Path
from itertools import product


# ==================== 路径 ====================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "results"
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
    "lines.linewidth": 1.3,
    "lines.markersize": 3.5,
})

# 配色（与 plot_q1.py 一致）
CS = "#5B7FB4"
CM = "#CCB35F"
CD = "#D47171"
CK = "#3D3D3D"
C10 = ["#5B7FB4", "#D47171", "#CCB35F", "#7DB37D", "#B078B0",
       "#E8915E", "#5FB5B3", "#C77FA3", "#8C8C8C", "#C9A558"]

SVC_COLORS = [C10[i] for i in [0, 1, 2, 3, 4, 5]]
SVC_LABELS = ["助餐", "日间照料", "上门护理", "康复理疗", "助浴", "紧急救助"]


def save(fig, name: str):
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


# ==================== 数据读取 ====================

def load_data():
    pop = pd.read_csv(DATA_DIR / "1.1_population_prediction.csv")
    pop.columns = pop.columns.str.strip()
    for c in pop.columns:
        if pop[c].dtype == object:
            pop[c] = pop[c].str.strip()

    theo = pd.read_csv(DATA_DIR / "1.2_theoretical_demand.csv")
    theo.columns = theo.columns.str.strip()
    for c in theo.columns:
        if theo[c].dtype == object:
            theo[c] = theo[c].str.strip()

    cons = pd.read_csv(DATA_DIR / "1.3_constrained_demand.csv")
    cons.columns = cons.columns.str.strip()
    for c in cons.columns:
        if cons[c].dtype == object:
            cons[c] = cons[c].str.strip()

    return pop, theo, cons


# ==================== 数据分析摘要 ====================

def print_analysis(pop, theo, cons):
    sep = "=" * 56
    print(f"\n{sep}")
    print("  Q1 结果数据分析摘要")
    print(sep)

    # 1. 人口
    print("\n[1] 人口预测")
    yr1 = pop[pop["年份"] == 1]
    yr5 = pop[pop["年份"] == 5]
    print(f"  第1年总人口: {yr1['老人总数'].sum():.0f}")
    print(f"  第5年总人口: {yr5['老人总数'].sum():.0f}")
    print(f"  增长率:      {(yr5['老人总数'].sum() / yr1['老人总数'].sum() - 1) * 100:.1f}%")

    for t, c in [("自理", "自理老人"), ("半失能", "半失能老人"), ("失能", "失能老人")]:
        v1 = yr1[c].sum()
        v5 = yr5[c].sum()
        print(f"  {t}: {v1:.0f} → {v5:.0f} ({v5 - v1:+.0f})")

    # 2. 理论需求
    print(f"\n[2] 理论月需求总量")
    theo_total = theo["理论月需求次数"].sum()
    print(f"  全区合计: {theo_total:,.0f} 次")
    by_type = theo.groupby("老人类型")["理论月需求次数"].sum()
    for t in ["自理", "半失能", "失能"]:
        print(f"  {t}: {by_type[t]:,.0f} 次 ({by_type[t] / theo_total * 100:.1f}%)")
    by_svc = theo.groupby("服务项目")["理论月需求次数"].sum().sort_values(ascending=False)
    print("  按服务:")
    for s, v in by_svc.items():
        print(f"    {s}: {v:,.0f}")
    print(f"  最大: {by_svc.index[0]} ({by_svc.iloc[0]:,.0f})")
    print(f"  最小: {by_svc.index[-1]} ({by_svc.iloc[-1]:,.0f})")

    # 3. 约束影响
    print(f"\n[3] 约束影响分析")
    cons_total = cons["月均需求次数_总计"].sum()
    print(f"  约束后总量: {cons_total:,.0f}")
    print(f"  削减总量:   {theo_total - cons_total:,.0f} ({(theo_total - cons_total) / theo_total * 100:.1f}%)")
    merged = theo.merge(
        cons, on=["小区", "老人类型", "服务项目"],
        suffixes=("_theo", "_cons")
    )
    merged["削减比例"] = (merged["理论月需求次数"] - merged["月均需求次数_总计"]) / merged["理论月需求次数"] * 100
    impact = merged.groupby("老人类型")["削减比例"].mean()
    for t in ["自理", "半失能", "失能"]:
        print(f"  {t} 平均削减: {impact[t]:.1f}%")
    impact_svc = merged.groupby("服务项目")["削减比例"].mean()
    print("  按服务:")
    for s, v in impact_svc.sort_values(ascending=False).items():
        print(f"    {s}: {v:.1f}%")
    print("  受约束最严重的服务 → 削减最多的小区:")
    worst = merged.loc[merged["削减比例"].idxmax()]
    print(f"    {worst['小区']} / {worst['老人类型']} / {worst['服务项目']}: {worst['削减比例']:.1f}%")
    print()


# ==================== R1: 全区人口预测趋势 ====================

def plot_r1(pop):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    agg = pop.groupby("年份")[["自理老人", "半失能老人", "失能老人", "老人总数"]].sum()
    years = agg.index
    ax.plot(years, agg["老人总数"], color=CK, linewidth=1.6, marker=".", ms=4.5, label="总人口")
    ax.plot(years, agg["自理老人"], color=CS, linewidth=1.2, marker=".", ms=3.5, label="自理")
    ax.plot(years, agg["半失能老人"], color=CM, linewidth=1.2, marker=".", ms=3.5, label="半失能")
    ax.plot(years, agg["失能老人"], color=CD, linewidth=1.2, marker=".", ms=3.5, label="失能")

    ax.set_xlabel("年份")
    ax.set_ylabel("老年人口（人）")
    ax.set_title("全区人口预测变化趋势")
    ax.set_xticks(years)
    ax.set_xlim(years.min() - 0.3, years.max() + 0.3)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)
    fig.tight_layout(pad=0.6)
    save(fig, "q1_r1_pop_trend_by_type")


# ==================== R2: 第5年末各小区人口结构 ====================

def plot_r2(pop):
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    yr5 = pop[pop["年份"] == 5].sort_values("小区")
    communities = yr5["小区"].tolist()
    x = np.arange(len(communities))
    w = 0.52
    ax.bar(x, yr5["自理老人"].values, w, color=CS, label="自理")
    ax.bar(x, yr5["半失能老人"].values, w, bottom=yr5["自理老人"].values, color=CM, label="半失能")
    ax.bar(x, yr5["失能老人"].values, w, bottom=yr5["自理老人"].values + yr5["半失能老人"].values,
           color=CD, label="失能")

    totals = yr5["老人总数"].values
    for i, t in enumerate(totals):
        ax.text(i, t + 10, f"{t:.0f}", ha="center", va="bottom",
                fontsize=6.5, color="#666666")

    ax.set_xlabel("小区")
    ax.set_ylabel("老年人口（人）")
    ax.set_title("第5年末各小区老年人口结构（预测）")
    ax.set_xticks(x)
    ax.set_xticklabels(communities)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax.set_ylim(0, totals.max() * 1.14)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)
    fig.tight_layout(pad=0.6)
    save(fig, "q1_r2_yr5_community_structure")


# ==================== R3: 各小区理论需求热力图 ====================

def plot_r3(theo):
    fig, ax = plt.subplots(figsize=(5.8, 4.0))
    pivot = theo.groupby(["小区", "服务项目"])["理论月需求次数"].sum().unstack()
    communities = pivot.index.tolist()
    services = pivot.columns.tolist()
    data = pivot.values

    cmap = plt.cm.Blues
    im = ax.imshow(data, cmap=cmap, aspect="auto")

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            color = "white" if v > data.max() * 0.5 else "#333333"
            ax.text(j, i, f"{int(v):,}", ha="center", va="center",
                    fontsize=7, color=color)

    ax.set_xticks(range(len(services)))
    ax.set_xticklabels(services, fontsize=8, rotation=15, ha="right")
    ax.set_yticks(range(len(communities)))
    ax.set_yticklabels(communities, fontsize=9)
    ax.set_xlabel("服务项目")
    ax.set_ylabel("小区")
    ax.set_title("各小区理论月需求热力图")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#cccccc")
        spine.set_linewidth(0.4)

    ax.tick_params(bottom=True, left=True)
    fig.tight_layout(pad=0.6)
    save(fig, "q1_r3_theoretical_demand_heatmap")


# ==================== R4: 各老人类型服务需求构成 ====================

def plot_r4(theo):
    fig, axes = plt.subplots(1, 3, figsize=(7.8, 3.2))
    elder_types = ["自理", "半失能", "失能"]
    agg = theo.groupby(["老人类型", "服务项目"])["理论月需求次数"].sum()

    for ax, typ in zip(axes, elder_types):
        vals = [agg.get((typ, s), 0) for s in SVC_LABELS]
        total = sum(vals)
        wedges, texts, autotexts = ax.pie(
            vals, colors=SVC_COLORS, autopct=lambda p: f"{p:.1f}%" if p > 3 else "",
            startangle=90, pctdistance=0.80,
            wedgeprops=dict(width=0.35, edgecolor="white", linewidth=0.5)
        )
        for t in autotexts:
            t.set_fontsize(7)
        if total >= 10000:
            ax.text(0, 0, f"{total/10000:.2f}万\n次/月", ha="center", va="center",
                    fontsize=8.5, color="#444444")
        else:
            ax.text(0, 0, f"{total:.0f}\n次/月", ha="center", va="center",
                    fontsize=8.5, color="#444444")
        ax.set_title(typ, fontsize=9)

    fig.legend(wedges, SVC_LABELS, loc="upper left", bbox_to_anchor=(1.02, 1),
               borderaxespad=0, fontsize=7.5)
    fig.suptitle("各类型老人理论月需求构成", fontsize=10)
    fig.subplots_adjust(wspace=0.10, left=0.10, right=0.88, top=0.82)
    save(fig, "q1_r4_demand_by_elder_type")


# ==================== R5: 约束前后需求对比 ====================

def plot_r5(theo, cons):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(5.5, 4.5), sharex=True,
                                    gridspec_kw={"height_ratios": [2.5, 1]})
    agg_theo = theo.groupby("服务项目")["理论月需求次数"].sum()
    agg_cons = cons.groupby("服务项目")["月均需求次数_总计"].sum()
    services = ["助餐", "日间照料", "上门护理", "康复理疗", "助浴", "紧急救助"]
    x = np.arange(len(services))
    w = 0.35

    t_vals = [agg_theo[s] for s in services]
    c_vals = [agg_cons[s] for s in services]
    ax1.bar(x - w/2, t_vals, w, color=CS, label="理论需求", zorder=3)
    ax1.bar(x + w/2, c_vals, w, color=CD, label="约束后需求", zorder=3)
    ax1.set_ylabel("月需求（次）")
    ax1.set_title("约束前后各服务月需求对比")
    ax1.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax1.grid(True, axis="y")
    ax1.tick_params(bottom=False, left=True)
    ax1.tick_params(labelbottom=False)

    ratios = [(t - c) / t * 100 for t, c in zip(t_vals, c_vals)]
    ax2.bar(x, ratios, 0.52, color=CD, alpha=0.8, zorder=3)
    ax2.set_xlabel("服务项目")
    ax2.set_xticks(x)
    ax2.set_xticklabels(services)
    ax2.set_ylabel("削减比例（%）")
    for i, v in enumerate(ratios):
        ax2.text(i, v + 0.5, f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=7.5, color=CD)
    ax2.set_ylim(0, max(ratios) * 1.3)
    ax2.grid(True, axis="y")
    ax2.tick_params(bottom=True, left=True)

    fig.subplots_adjust(hspace=0.06, top=0.91, bottom=0.10, left=0.12, right=0.94)
    save(fig, "q1_r5_constraint_impact")


# ==================== R6: 人均服务需求模式 ====================

def plot_r6(cons):
    fig, axes = plt.subplots(1, 3, figsize=(7.8, 3.2))
    elder_types = ["自理", "半失能", "失能"]

    for ax, typ in zip(axes, elder_types):
        sub = cons[cons["老人类型"] == typ]
        vals = []
        for s in SVC_LABELS:
            row = sub[sub["服务项目"] == s]
            vals.append(row["月均需求次数_每人"].iloc[0] if not row.empty else 0)

        total = sum(vals)
        wedges, texts, autotexts = ax.pie(
            vals, colors=SVC_COLORS, autopct=lambda p: f"{p:.1f}%" if p > 3 else "",
            startangle=90, pctdistance=0.80,
            wedgeprops=dict(width=0.35, edgecolor="white", linewidth=0.5)
        )
        for t in autotexts:
            t.set_fontsize(7)
        ax.text(0, 0, f"{total:.1f}\n次/人·月", ha="center", va="center",
                fontsize=8.5, color="#444444")
        ax.set_title(typ, fontsize=9)

    fig.legend(wedges, SVC_LABELS, loc="upper left", bbox_to_anchor=(1.02, 1),
               borderaxespad=0, fontsize=7.5)
    fig.suptitle("约束后人均月需求构成（按老人类型）", fontsize=10)
    fig.subplots_adjust(wspace=0.10, left=0.10, right=0.88, top=0.82)
    save(fig, "q1_r6_per_capita_demand")


# ==================== R7: 各小区5年人口热力图 ====================

def plot_pop_heatmap(pop):
    """第1至第5年末各小区三类老人数量热力图（3栏并排）"""
    fig, axes = plt.subplots(1, 3, figsize=(5.8, 4.0))
    types = ["自理老人", "半失能老人", "失能老人"]
    labels = ["自理老人 S", "半失能老人 H", "失能老人 D"]
    cmaps = [plt.cm.Blues, plt.cm.YlOrBr, plt.cm.Reds]

    pivot = pop.pivot_table(index="小区", columns="年份",
                            values=types, aggfunc="first")

    vmin, vmax = pop[types].min().min(), pop[types].max().max()

    for ax, t, lab, cmap in zip(axes, types, labels, cmaps):
        data = pivot[t].values  # shape (10, 5)
        im = ax.imshow(data, cmap=cmap, aspect="auto", vmin=vmin, vmax=vmax)
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                v = data[i, j]
                txt_color = "white" if v > (vmin + vmax) / 2 else "#333333"
                ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                        fontsize=7, color=txt_color)
        ax.set_xticks(range(5))
        ax.set_xticklabels(range(1, 6), fontsize=8)
        ax.set_yticks(range(10))
        ax.set_yticklabels(pivot.index, fontsize=9)
        ax.set_title(lab, fontsize=9)
        ax.set_xlabel("年份")
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#cccccc")
            spine.set_linewidth(0.4)
        ax.tick_params(bottom=True, left=True)

    fig.subplots_adjust(wspace=0.35, left=0.10, right=0.92)
    fig.suptitle("第1年至第5年末各小区各类老人数量", fontsize=10)
    save(fig, "q1_r7_pop_heatmap_5yr")


# ==================== Main ====================

def main():
    print("读取数据...")
    pop, theo, cons = load_data()

    print_analysis(pop, theo, cons)

    print("生成图表:")
    plot_r1(pop)
    plot_r2(pop)
    plot_pop_heatmap(pop)
    plot_r3(theo)
    plot_r4(theo)
    plot_r5(theo, cons)
    plot_r6(cons)

    print(f"\n完成！7 张图表，输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
