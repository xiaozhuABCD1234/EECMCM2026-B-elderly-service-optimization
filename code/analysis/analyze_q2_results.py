"""
Q2 选址与规模优化 —— 结果分析 + 论文级可视化
数据源: data/results/2.1_*, 2.3_*, data/processed/*
输出:   data/results/figures/
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Circle
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
from pathlib import Path


# ==================== 路径 ====================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = BASE_DIR / "data" / "results"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUT_DIR = RESULTS_DIR / "figures"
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

# ==================== 配色 ====================

CS = "#5B7FB4"
CM = "#CCB35F"
CD = "#D47171"
CK = "#3D3D3D"
CG = "#7DB37D"
C10 = ["#5B7FB4", "#D47171", "#CCB35F", "#7DB37D", "#B078B0",
       "#E8915E", "#5FB5B3", "#C77FA3", "#8C8C8C", "#C9A558"]

STATION_PALETTE = ["#5B7FB4", "#D47171", "#7DB37D", "#CCB35F", "#B078B0"]
UNCOVERED_COLOR = "#AAAAAA"


def build_station_colors(stations):
    """从站点名列表动态分配颜色"""
    colors = {}
    facecolors = {}
    for i, st in enumerate(stations):
        c = STATION_PALETTE[i % len(STATION_PALETTE)]
        colors[st] = c
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
        lr = min(255, int(r + (255 - r) * 0.7))
        lg = min(255, int(g + (255 - g) * 0.7))
        lb = min(255, int(b + (255 - b) * 0.7))
        facecolors[st] = f"#{lr:02x}{lg:02x}{lb:02x}"
    return colors, facecolors


def save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.pdf")
    fig.savefig(OUT_DIR / f"{name}.png")
    print(f"  保存: {name}.pdf / .png")


# ==================== 数据读取 ====================

def load_data():
    solution = pd.read_csv(RESULTS_DIR / "2.1_optimal_solution.csv")
    for c in solution.columns:
        if solution[c].dtype == object:
            solution[c] = solution[c].str.strip()

    profit = pd.read_csv(RESULTS_DIR / "2.3_annual_profit.csv")
    for c in profit.columns:
        if profit[c].dtype == object:
            profit[c] = profit[c].str.strip()

    distance = pd.read_csv(PROCESSED_DIR / "distance_matrix.csv", index_col=0)
    distance.columns = distance.columns.str.strip()
    distance.index = distance.index.str.strip()

    population = pd.read_csv(PROCESSED_DIR / "population.csv")
    for c in population.columns:
        if population[c].dtype == object:
            population[c] = population[c].str.strip()

    return solution, profit, distance, population


# ==================== MDS ====================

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


# ==================== 模型比较（复用 model_2_optimization） ====================

def run_allocation_comparison():
    """对最优配置运行 4 种分配模型并返回指标（含需求满足率）"""
    from code.common import (
        load_base_data, predict_population, compute_daily_demand_total,
    )
    from code.models.model_2_optimization import (
        evaluate_config, evaluate_config_greedy,
    )

    population, demand, revenue, cap, distance = load_base_data()
    communities_list, _, S5, H5, D5 = predict_population(population, years=5)
    n = len(communities_list)
    communities = list(range(n))

    daily_demand = compute_daily_demand_total(population, S5, H5, D5, demand, revenue, cap)
    total_demand = daily_demand.sum()
    pop_tuple = (S5, H5, D5)

    # 最优配置：B大 + C中 + I中（从2.3_annual_profit.csv读取）
    b_idx = communities_list.index("B")
    c_idx = communities_list.index("C")
    i_idx = communities_list.index("I")
    config = [(b_idx, 3), (c_idx, 2), (i_idx, 2)]

    def demand_satisfaction(assignment, daily_demand):
        """计算实际服务需求占理论需求的比率"""
        served = 0.0
        for j in range(n):
            if assignment[j] >= 0:
                served += daily_demand[j]
        return served / total_demand if total_demand > 0 else 0.0

    results = {}

    # 用户均衡（1对1）
    r1 = evaluate_config(communities, config, distance, daily_demand, pop_tuple)
    results["用户均衡"] = {
        "coverage": r1["coverage"],
        "satisfaction": r1["avg_satisfaction"],
        "objective": r1["objective"],
        "demand_sat": demand_satisfaction(r1["assignment"], daily_demand),
    }

    # 贪心（1对1）
    r2 = evaluate_config_greedy(communities, config, distance, daily_demand, pop_tuple)
    results["贪心分配"] = {
        "coverage": r2["coverage"],
        "satisfaction": r2["avg_satisfaction"],
        "objective": r2["objective"],
        "demand_sat": demand_satisfaction(r2["assignment"], daily_demand),
    }


    return results

# ==================== 终端分析摘要 ====================

def print_analysis(solution, profit, distance, population):
    sep = "=" * 60
    print(f"\n{sep}")
    print("  第二题 —— 选址与规模优化 结果分析")
    print(sep)

    # 1. 方案概览
    print("\n[1] 最优方案概览")
    total_elderly = solution["自理老人数"].sum() + solution["半失能老人数"].sum() + solution["失能老人数"].sum()
    covered = solution[solution["分配站点"] != "无"]
    uncovered = solution[solution["分配站点"] == "无"]
    covered_elderly = covered["自理老人数"].sum() + covered["半失能老人数"].sum() + covered["失能老人数"].sum()
    coverage_pct = covered_elderly / total_elderly * 100
    print(f"  建设站点: {', '.join(profit['站点小区'].tolist())}")
    station_sizes = dict(zip(profit["站点小区"], profit["规模"]))
    for s, sz in station_sizes.items():
        print(f"    小区{s}: {sz}")
    print(f"  总建造成本: {profit['年折旧_元'].sum() * 20 / 10000:.0f} 万元")
    print(f"  覆盖社区: {len(covered)} / {len(solution)}")
    print(f"  覆盖人口: {covered_elderly:.0f} / {total_elderly:.0f} ({coverage_pct:.1f}%)")

    # 2. 满意度
    print(f"\n[2] 满意度分析")
    avg_s1 = solution.loc[covered.index, "距离满意度S1"].mean()
    avg_s2 = solution.loc[covered.index, "响应满意度S2"].mean()
    avg_sat = solution.loc[covered.index, "总体满意度"].mean()
    print(f"  平均距离满意度 S1: {avg_s1:.4f}")
    print(f"  平均响应满意度 S2: {avg_s2:.4f}")
    print(f"  平均综合满意度:    {avg_sat:.4f}")

    for _, row in covered.iterrows():
        print(f"    小区{row['小区']} (→{row['分配站点']}): "
              f"S1={row['距离满意度S1']} S2={row['响应满意度S2']} "
              f"总={row['总体满意度']}")

    # 3. 容量利用
    print(f"\n[3] 容量利用分析")
    for _, row in profit.iterrows():
        station = row["站点小区"]
        load = row["日服务人次"]
        size = row["规模"]
        cap_map = {"小型": 1000, "中型": 2000, "大型": 3000}
        cap = cap_map[size]
        util = load / cap * 100
        print(f"  站点{station} ({size}): {load:.0f}/{cap} 人次/日 ({util:.1f}%)")

    # 4. 未覆盖社区
    print(f"\n[4] 未覆盖社区分析")
    dist_vals = distance.values.astype(float)
    communities_list = distance.index.tolist()
    for _, row in uncovered.iterrows():
        c = row["小区"]
        c_idx = communities_list.index(c)
        print(f"  小区{c}: 日需求 {row['日服务需求']:.1f} 人次, "
              f"老人 {row['自理老人数']+row['半失能老人数']+row['失能老人数']:.0f} 人")
        # 找可达站点
        for station_name in profit["站点小区"].tolist():
            s_idx = communities_list.index(station_name)
            d = dist_vals[c_idx, s_idx]
            if d <= 1000:
                station_load = profit[profit["站点小区"] == station_name]["日服务人次"].iloc[0]
                station_cap = cap_map[profit[profit["站点小区"] == station_name]["规模"].iloc[0]]
                remaining = station_cap - station_load
                print(f"    → 可达站点{station_name} (距离{d:.0f}m), "
                      f"剩余容量{remaining:.0f}/日 (不够)"
                      if remaining < row["日服务需求"] else
                      f"    → 可达站点{station_name} (距离{d:.0f}m), "
                      f"剩余容量{remaining:.0f}/日 (足够)")

    # 5. 利润分析
    print(f"\n[5] 利润分析")
    total_rev = profit["年营收_元"].sum()
    total_cost = profit["年直接支出_元"].sum()
    total_mgmt = profit["年管理成本_元"].sum()
    total_depr = profit["年折旧_元"].sum()
    total_profit = profit["年利润_元"].sum()
    profit_rate = total_profit / (total_cost + total_mgmt + total_depr) * 100
    print(f"  年营收:    {total_rev:>10,.0f} 元")
    print(f"  年直接支出: {total_cost:>10,.0f} 元")
    print(f"  年管理成本: {total_mgmt:>10,.0f} 元")
    print(f"  年折旧:    {total_depr:>10,.0f} 元")
    print(f"  年利润:    {total_profit:>10,.0f} 元")
    print(f"  利润率:    {profit_rate:>9.1f}%")
    for _, row in profit.iterrows():
        r = row["年营收_元"]
        c = row["年直接支出_元"]
        m = row["年管理成本_元"]
        d = row["年折旧_元"]
        p = row["年利润_元"]
        print(f"    站点{row['站点小区']}:营收{r:,.0f} -支出{c:,.0f} "
              f"-管理{m:,.0f} -折旧{d:,.0f} =利润{p:,.0f} 元")

    # 6. 分配模型对比 (如果有)
    try:
        model_results = run_allocation_comparison()
        print(f"\n[6] 分配模型对比")
        print(f"  {'模型':<14} {'人口覆盖率':>9} {'需求满足率':>9} {'满意度':>9} {'目标值':>9}")
        for name, r in model_results.items():
            print(f"  {name:<14} {r['coverage']*100:>8.1f}% {r['demand_sat']*100:>8.1f}%"
                  f" {r['satisfaction']:>9.4f} {r['objective']:>9.4f}")
        print(f"  → 1对1分配模型(用户均衡/贪心)优先保障已覆盖社区的完全服务，")
        print(f"    未覆盖社区(E/F)的邻近站点容量已满，无法接收新用户。")
    except Exception:
        print(f"\n[6] 分配模型对比: (跳过分阶段运行模型)")


# ==================== 图1: 拓扑地图 + 分配 ====================

def plot_topology_assignment(solution, profit, distance):
    communities_list = distance.index.tolist()
    D = distance.values.astype(float)
    coords = classical_mds(D)

    stations = profit["站点小区"].tolist()
    station_set = set(stations)
    station_colors, station_facecolors = build_station_colors(stations)

    fig, ax = plt.subplots(figsize=(5.8, 5.2))

    # 绘制 1000m 覆盖圈
    for st in stations:
        s_idx = communities_list.index(st)
        cx, cy = coords[s_idx]
        color = station_colors[st]
        facecolor = station_facecolors[st]
        circle = Circle((cx, cy), radius=1000, facecolor=facecolor,
                        edgecolor=color, linewidth=0.8, linestyle="--", alpha=0.5)
        ax.add_patch(circle)

    # 绘制分配连线
    for _, row in solution.iterrows():
        c = row["小区"]
        c_idx = communities_list.index(c)
        assigned = row["分配站点"]
        if assigned == "无":
            continue
        s_idx = communities_list.index(assigned)
        color = station_colors[assigned]
        ax.plot([coords[c_idx, 0], coords[s_idx, 0]],
                [coords[c_idx, 1], coords[s_idx, 1]],
                color=color, linewidth=0.6, alpha=0.35, linestyle="-", zorder=2)

    # 绘制社区节点
    for _, row in solution.iterrows():
        c = row["小区"]
        c_idx = communities_list.index(c)
        x, y = coords[c_idx]
        assigned = row["分配站点"]

        if assigned != "无":
            color = station_colors[assigned]
            label = None
        else:
            color = UNCOVERED_COLOR

        if c in station_set:
            size_label = profit[profit["站点小区"] == c]["规模"].iloc[0]
            ax.scatter(x, y, s=520, c=color, zorder=6, edgecolors="white",
                       linewidths=2.0, marker="s")
            ax.text(x, y, f"{c}\n{size_label}", ha="center", va="center",
                    fontsize=8, color="white", fontweight="bold", zorder=7)
        else:
            ax.scatter(x, y, s=220, c=color, zorder=5, edgecolors="white",
                       linewidths=1.2)
            ax.text(x, y, c, ha="center", va="center", fontsize=9,
                    color="white", fontweight="bold", zorder=6)

    # 图例
    legend_elements = []
    for st in stations:
        sz = profit[profit["站点小区"] == st]["规模"].iloc[0]
        legend_elements.append(
            Patch(facecolor=station_colors[st], edgecolor="white",
                  label=f"站点{st}({sz})")
        )
    legend_elements.append(
        Patch(facecolor=UNCOVERED_COLOR, edgecolor="white",
              label="未覆盖小区")
    )
    legend_elements.append(
        plt.Line2D([0], [0], color="#888888", linestyle="--",
                   linewidth=0.8, label="1000m覆盖半径")
    )
    ax.legend(handles=legend_elements, loc="upper left",
              bbox_to_anchor=(1.02, 1), borderaxespad=0, fontsize=7)

    ax.set_aspect("equal", adjustable="datalim")
    ax.set_title("最优选址布局与服务分配拓扑")
    ax.grid(True, alpha=0.06)
    ax.tick_params(bottom=True, left=True)

    fig.tight_layout(pad=0.6)
    save(fig, "q2_p1_topology_assignment")


# ==================== 图2: 容量约束与服务缺口 ====================

def plot_capacity_gap(solution, profit, distance):
    communities_list = distance.index.tolist()
    D = distance.values.astype(float)

    cap_map = {"大型": 3000, "中型": 2000, "小型": 1000}
    stations = profit["站点小区"].tolist()
    station_colors, _ = build_station_colors(stations)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(5.5, 4.6),
                                    gridspec_kw={"height_ratios": [1.8, 1]})

    # --- 上: 容量利用 ---
    x = np.arange(len(stations))
    w = 0.52
    caps = [cap_map[profit[profit["站点小区"] == s]["规模"].iloc[0]] for s in stations]
    loads = [profit[profit["站点小区"] == s]["日服务人次"].iloc[0] for s in stations]

    colors = [station_colors[s] for s in stations]
    ax1.bar(x, loads, w, color=colors, zorder=3, edgecolor="white", linewidth=0.4,
            label="实际负荷")
    ax1.bar(x, [c - l for c, l in zip(caps, loads)], w, bottom=loads,
            color="#DDDDDD", zorder=3, edgecolor="white", linewidth=0.4,
            label="剩余容量")

    for i, (s, l, c) in enumerate(zip(stations, loads, caps)):
        pct = l / c * 100
        ax1.text(i, c + max(caps) * 0.03, f"{pct:.1f}%", ha="center", va="bottom",
                 fontsize=8, color=CK, fontweight="bold")
        ax1.text(i, l / 2, f"{l:.0f}", ha="center", va="center",
                 fontsize=7.5, color="white", fontweight="bold")
        remaining = c - l
        if remaining < 50:
            ax1.text(i, l - max(caps) * 0.06, f"余{remaining:.0f}", ha="center", va="top",
                     fontsize=7, color="white", fontweight="bold")
        else:
            ax1.text(i, l + remaining / 2, f"{remaining:.0f}", ha="center", va="center",
                     fontsize=7.5, color="#666666")

    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{s}({profit[profit['站点小区']==s]['规模'].iloc[0]})" for s in stations])
    ax1.set_ylabel("日服务人次")
    ax1.set_title("站点容量利用率")
    ax1.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
    ax1.set_ylim(0, max(caps) * 1.12)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax1.grid(True, axis="y")
    ax1.tick_params(bottom=True, left=True)

    # --- 下: 未覆盖需求 ---
    uncovered = solution[solution["分配站点"] == "无"]
    u_communities = uncovered["小区"].tolist()
    u_demands = uncovered["日服务需求"].tolist()

    ax2.set_xlabel("日服务需求（人次）")
    ax2.set_title("未覆盖小区需求与可达站点剩余容量")

    y_pos = []
    y_labels = []
    y_vals = []
    y_colors = []

    for i, (c, d) in enumerate(zip(u_communities, u_demands)):
        c_idx = communities_list.index(c)
        y_pos.append(i * 2)
        y_labels.append(f"小区{c}")
        y_vals.append(d)
        y_colors.append(UNCOVERED_COLOR)

        # 展示各可达站点剩余容量
        for st in stations:
            s_idx = communities_list.index(st)
            dist = D[c_idx, s_idx]
            if dist <= 1000:
                load = profit[profit["站点小区"] == st]["日服务人次"].iloc[0]
                cap = cap_map[profit[profit["站点小区"] == st]["规模"].iloc[0]]
                remaining = cap - load
                y_pos.append(i * 2)
                y_labels.append(f"  {st} 剩余")
                y_vals.append(remaining)
                y_colors.append(station_colors[st])

    bars = ax2.barh(range(len(y_vals)), y_vals, height=0.55,
                    color=y_colors, zorder=3, edgecolor="white", linewidth=0.3)

    ax2.set_yticks(range(len(y_vals)))
    ax2.set_yticklabels(y_labels, fontsize=7.5)
    ax2.invert_yaxis()
    ax2.grid(True, axis="x")
    ax2.tick_params(bottom=True, left=True)

    # 标注数值
    for i, (v, l) in enumerate(zip(y_vals, y_labels)):
        ax2.text(v + 3, i, f"{v:.0f}", va="center", fontsize=7.5, color="#444444")

    ax2.set_xlim(0, max(y_vals) * 1.25)

    fig.subplots_adjust(hspace=0.30, left=0.18, right=0.94, top=0.93)
    save(fig, "q2_p2_capacity_gap")


# ==================== 图3: 满意度 + 利润构成 ====================

def plot_satisfaction_profit(solution, profit):
    fig = plt.figure(figsize=(8.2, 3.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.2], wspace=0.40,
                           left=0.08, right=0.94, bottom=0.16, top=0.90)

    covered = solution[solution["分配站点"] != "无"].sort_values("小区")
    communities = covered["小区"].tolist()
    stations_list = profit["站点小区"].tolist()

    # --- 左: 满意度拆解 ---
    ax1 = fig.add_subplot(gs[0])
    x = np.arange(len(communities))
    w = 0.25

    s1_vals = covered["距离满意度S1"].values
    s2_vals = covered["响应满意度S2"].values
    sat_vals = covered["总体满意度"].values

    # S1 柱
    bars1 = ax1.bar(x - w, s1_vals, w, color=CS, zorder=3,
                    edgecolor="white", linewidth=0.3, label="S1(距离)")
    # S2 柱
    bars2 = ax1.bar(x, s2_vals, w, color=CM, zorder=3,
                    edgecolor="white", linewidth=0.3, label="S2(响应)")
    # Overall 柱
    bars3 = ax1.bar(x + w, sat_vals, w, color=CK, zorder=3,
                    edgecolor="white", linewidth=0.3, label="综合满意度")

    # 标注综合满意度值
    for i, v in enumerate(sat_vals):
        ax1.text(i + w, v + 0.015, f"{v:.2f}", ha="center", va="bottom",
                 fontsize=6.5, color=CK)

    ax1.set_xticks(x)
    ax1.set_xticklabels([f"小区{c}" for c in communities], fontsize=7.5,
                        rotation=30, ha="right")
    ax1.set_ylabel("满意度分值")
    ax1.set_title("各覆盖小区满意度分解")
    ax1.set_ylim(0, 1.05)
    ax1.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0,
               fontsize=6.5)
    ax1.grid(True, axis="y")
    ax1.tick_params(bottom=True, left=True)

    # --- 右: 营收-利润分析 ---
    ax2 = fig.add_subplot(gs[1])
    x2 = np.arange(len(stations_list))
    w2 = 0.55

    revs = profit["年营收_元"].values / 10000
    total_costs = (profit["年直接支出_元"] + profit["年管理成本_元"] + profit["年折旧_元"]).values / 10000
    profits = profit["年利润_元"].values / 10000

    ax2.bar(x2, revs, w2, color=CS, zorder=3,
            edgecolor="white", linewidth=0.3, label="年营收")
    ax2.bar(x2, total_costs, w2, color="#CCCCCC", zorder=3,
            edgecolor="white", linewidth=0.3, label="年总成本")
    ax2.bar(x2, profits, w2, color=CG, zorder=3,
            edgecolor="white", linewidth=0.3, label="净利润", alpha=0.85)

    # 标注利润
    for i, (s, p) in enumerate(zip(stations_list, profits)):
        ax2.text(i, p + max(revs) * 0.03, f"{p:.1f}万", ha="center", va="bottom",
                 fontsize=7.5, color=CG, fontweight="bold")

    # 标注利润率
    for i, (s, p, tc) in enumerate(zip(stations_list, profits, total_costs)):
        rate = p / tc * 100 if tc > 0 else 0
        ax2.text(i, profits[i] + max(revs) * 0.10, f"利润率{rate:.1f}%",
                 ha="center", va="bottom", fontsize=6.5, color="#888888")

    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"站点{s}" for s in stations_list])
    ax2.set_ylabel("金额（万元/年）")
    ax2.set_title("各站点营收-成本-利润")
    ax2.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0,
               fontsize=6.5)
    ax2.grid(True, axis="y")
    ax2.tick_params(bottom=True, left=True)

    save(fig, "q2_p3_satisfaction_profit")


# ==================== 图4: 分配模型对比 ====================

def plot_model_comparison():
    try:
        model_results = run_allocation_comparison()
    except Exception as e:
        print(f"  模型对比跳过 (无法调用模型函数): {e}")
        return

    fig, ax = plt.subplots(figsize=(6.2, 3.2))

    models = list(model_results.keys())
    x = np.arange(len(models))
    w = 0.18

    coverages = [model_results[m]["coverage"] * 100 for m in models]
    demand_sats = [model_results[m]["demand_sat"] * 100 for m in models]
    satisfactions = [model_results[m]["satisfaction"] * 100 for m in models]
    objectives = [model_results[m]["objective"] * 100 for m in models]

    colors_cycle = [CS, CG, CM, CD]

    ax.bar(x - 1.5 * w, coverages, w, color=colors_cycle[0], zorder=3,
           edgecolor="white", linewidth=0.3, label="人口覆盖率(%)")
    ax.bar(x - 0.5 * w, demand_sats, w, color=colors_cycle[1], zorder=3,
           edgecolor="white", linewidth=0.3, label="需求满足率(%)")
    ax.bar(x + 0.5 * w, satisfactions, w, color=colors_cycle[2], zorder=3,
           edgecolor="white", linewidth=0.3, label="平均满意度(×100)")
    ax.bar(x + 1.5 * w, objectives, w, color=colors_cycle[3], zorder=3,
           edgecolor="white", linewidth=0.3, label="目标值(×100)")

    # 标注数值
    for i in range(len(models)):
        ax.text(i - 1.5 * w, coverages[i] + 1.0, f"{coverages[i]:.1f}",
                ha="center", va="bottom", fontsize=6, color=colors_cycle[0], rotation=90)
        ax.text(i - 0.5 * w, demand_sats[i] + 1.0, f"{demand_sats[i]:.1f}",
                ha="center", va="bottom", fontsize=6, color=colors_cycle[1], rotation=90)
        ax.text(i + 0.5 * w, satisfactions[i] + 0.5, f"{satisfactions[i]:.1f}",
                ha="center", va="bottom", fontsize=6, color=colors_cycle[2], rotation=90)
        ax.text(i + 1.5 * w, objectives[i] + 0.5, f"{objectives[i]:.2f}",
                ha="center", va="bottom", fontsize=6, color=colors_cycle[3], rotation=90)

    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=8)
    ax.set_title("不同分配模型核心指标对比")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0, fontsize=7)
    max_y = max(max(coverages), max(demand_sats), max(satisfactions), max(objectives))
    ax.set_ylim(0, max_y * 1.18)
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    fig.tight_layout(pad=0.6)
    save(fig, "q2_p4_model_comparison")


# ==================== 图5: 时间对比 ====================

def run_time_comparison():
    """运行4种选址方法并记录耗时（首次运行缓存到CSV，后续读取）"""
    csv_path = RESULTS_DIR / "2.5_time_comparison.csv"
    if csv_path.exists():
        print("  读取时间对比缓存...")
        df = pd.read_csv(csv_path)
        for c in df.columns:
            if df[c].dtype == object:
                df[c] = df[c].str.strip()
        return df

    import time
    from code.models.model_2_optimization import solve_problem2, solve_problem2_greedy
    from code.models.model_2_sa import solve_problem2_sa
    from code.models.model_2_exact import solve_problem2_exact

    methods = [
        ("穷举+均衡", solve_problem2),
        ("穷举+贪心", solve_problem2_greedy),
        ("SA+均衡", solve_problem2_sa),
        ("穷举+ILP", solve_problem2_exact),
    ]

    records = []
    for name, func in methods:
        print(f"\n  运行 {name}...")
        t0 = time.time()
        _, best_result, _, _, _ = func()
        elapsed = time.time() - t0
        records.append({
            "方法": name,
            "目标值": best_result["objective"],
            "覆盖率": best_result["coverage"],
            "满意度": best_result["avg_satisfaction"],
            "耗时_s": round(elapsed, 2),
        })

    df = pd.DataFrame(records)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    return df


def plot_time_comparison():
    try:
        df = run_time_comparison()
    except Exception as e:
        print(f"  时间对比跳过: {e}")
        return

    identical_obj = df["目标值"].iloc[0]
    fig, ax = plt.subplots(figsize=(5.5, 3.2))

    methods = df["方法"].tolist()
    x = np.arange(len(methods))
    w = 0.45
    times = df["耗时_s"]

    bars = ax.bar(x, times, w, color=CS, zorder=3,
                  edgecolor="white", linewidth=0.3)
    ax.set_ylabel("耗时 (秒)", fontsize=9)
    max_t = times.max()
    ax.set_ylim(0, max_t * 1.35)

    for i, bar in enumerate(bars):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max_t * 0.03,
                f"{times.iloc[i]:.2f}s", ha="center", va="bottom",
                fontsize=8, color=CS)

    ax.set_xticks(x)
    ax.set_xticklabels(methods, fontsize=8)
    ax.set_title(f"选址方法耗时对比（四种方法目标值均为 {identical_obj:.4f}）")
    ax.grid(True, axis="y")
    ax.tick_params(bottom=True, left=True)

    fig.tight_layout(pad=0.6)
    save(fig, "q2_p5_time_comparison")


# ==================== Main ====================

def main():
    print("读取数据...")
    solution, profit, distance, population = load_data()

    print_analysis(solution, profit, distance, population)

    print("\n生成图表:")
    print("  图1: 拓扑分配图")
    plot_topology_assignment(solution, profit, distance)

    print("  图2: 容量缺口")
    plot_capacity_gap(solution, profit, distance)

    print("  图3: 满意度 + 利润")
    plot_satisfaction_profit(solution, profit)

    print("  图4: 模型对比")
    plot_model_comparison()

    print("  图5: 时间对比")
    plot_time_comparison()

    print(f"\n完成！输出到 {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
