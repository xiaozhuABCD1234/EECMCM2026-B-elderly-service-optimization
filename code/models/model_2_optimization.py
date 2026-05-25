import os
import numpy as np
import pandas as pd

from code.common import (
    RESULTS_DIR,
    PROCESSED_DIR,
    STATION_COST,
    DAILY_CAP,
    DAILY_MGMT,
    SIZE_LABEL,
    BUDGET,
    MAX_DIST,
    DAYS_PER_YEAR,
    DAYS_PER_MONTH,
    DEATH_RATE,
    NEW_ELDERLY_RATE,
    SELF_TO_SEMI,
    SEMI_TO_DISABLED,
    W1, W2, W3,
    s1_distance,
    s2_response,
    overall_satisfaction,
    load_base_data,
    predict_population,
    compute_daily_demand_total,
    compute_daily_service_demand,
    enumerate_feasible_configs,
)


def assign_communities(communities, config, distance_matrix, daily_demand):
    n = len(communities)
    stations = {idx: size for idx, size in config}
    if not stations:
        return [-1] * n, {}, np.zeros(n), {}

    dist_matrix = distance_matrix.values
    station_list = list(stations.keys())

    neighborhood = {}
    for j in range(n):
        candidates = []
        for i in station_list:
            d = dist_matrix[j][i]
            if d <= MAX_DIST:
                candidates.append((i, d))
        candidates.sort(key=lambda x: x[1])
        neighborhood[j] = [c[0] for c in candidates]

    community_order = sorted(range(n), key=lambda j: daily_demand[j], reverse=True)

    remaining_cap = {i: DAILY_CAP[stations[i]] for i in station_list}
    assignment = [-1] * n
    s1_values = np.zeros(n)
    station_loads = {i: 0.0 for i in station_list}

    for j in community_order:
        for i in neighborhood[j]:
            if remaining_cap[i] >= daily_demand[j]:
                assignment[j] = i
                remaining_cap[i] -= daily_demand[j]
                station_loads[i] += daily_demand[j]
                s1_values[j] = s1_distance(dist_matrix[j, i])
                break

    s2_values = {}
    for i in station_list:
        cap = DAILY_CAP[stations[i]]
        ratio = station_loads[i] / cap if cap > 0 else 0.0
        s2_values[i] = s2_response(ratio)

    return assignment, remaining_cap, s1_values, s2_values


def assign_user_equilibrium(
    communities, config, distance_matrix, daily_demand, max_iter=30
):
    """
    用户均衡分配：迭代至每小区选择满意度最高的服务站。
    满意度 = W1×s1(距离) + W2×s2(负载率) + W3×S3 (S3=0.60)
    s2 取决于站点负载，形成固定点问题 → 最佳响应动态求解。
    """
    n = len(communities)
    stations = {idx: size for idx, size in config}
    if not stations:
        return [-1] * n, {}, np.zeros(n), {}

    dist_matrix = distance_matrix.values
    station_list = list(stations.keys())
    cap = {i: DAILY_CAP[stations[i]] for i in station_list}

    # ---- Phase 1: 初始分配（贪心·距离优先） ----
    neighborhood = {}
    for j in range(n):
        candidates = [
            (i, dist_matrix[j][i])
            for i in station_list
            if dist_matrix[j][i] <= MAX_DIST
        ]
        candidates.sort(key=lambda x: x[1])
        neighborhood[j] = [c[0] for c in candidates]

    remaining_cap = {i: DAILY_CAP[stations[i]] for i in station_list}
    assignment = [-1] * n
    station_loads = {i: 0.0 for i in station_list}

    for j in sorted(range(n), key=lambda j: daily_demand[j], reverse=True):
        for i in neighborhood[j]:
            if remaining_cap[i] >= daily_demand[j]:
                assignment[j] = i
                remaining_cap[i] -= daily_demand[j]
                station_loads[i] += daily_demand[j]
                break

    # ---- Phase 2: 迭代至用户均衡 ----
    s2_vals = {i: s2_response(station_loads[i] / cap[i]) for i in station_list}

    for _ in range(max_iter):
        switched = False

        for j in range(n):
            assigned_i = assignment[j]

            if assigned_i >= 0:
                d_current = dist_matrix[j][assigned_i]
                s1_current = s1_distance(d_current) if d_current <= MAX_DIST else 0.0
                sat_current = W1 * s1_current + W2 * s2_vals[assigned_i] + W3 * 0.6

                best_i = assigned_i
                best_sat = sat_current

                for i in station_list:
                    if i == assigned_i:
                        continue
                    d = dist_matrix[j][i]
                    if d > MAX_DIST:
                        continue
                    new_load = station_loads[i] + daily_demand[j]
                    if new_load > cap[i]:
                        continue
                    s1_i = s1_distance(d)
                    new_s2_i = s2_response(new_load / cap[i])
                    sat_i = W1 * s1_i + W2 * new_s2_i + W3 * 0.6
                    if sat_i > best_sat:
                        best_sat = sat_i
                        best_i = i

                if best_i != assigned_i:
                    station_loads[assigned_i] -= daily_demand[j]
                    station_loads[best_i] += daily_demand[j]
                    remaining_cap[assigned_i] += daily_demand[j]
                    remaining_cap[best_i] -= daily_demand[j]
                    assignment[j] = best_i
                    s2_vals[assigned_i] = s2_response(
                        station_loads[assigned_i] / cap[assigned_i]
                    )
                    s2_vals[best_i] = s2_response(station_loads[best_i] / cap[best_i])
                    switched = True

        # 容量变化后，尝试为未覆盖小区寻找站点
        for j in range(n):
            if assignment[j] >= 0:
                continue
            for i in neighborhood[j]:
                if remaining_cap[i] >= daily_demand[j]:
                    assignment[j] = i
                    remaining_cap[i] -= daily_demand[j]
                    station_loads[i] += daily_demand[j]
                    s2_vals[i] = s2_response(station_loads[i] / cap[i])
                    switched = True
                    break

        if not switched:
            break

    s1_values = np.zeros(n)
    for j in range(n):
        if assignment[j] >= 0:
            d = dist_matrix[j][assignment[j]]
            s1_values[j] = s1_distance(d)

    return assignment, remaining_cap, s1_values, s2_vals


S3_Q2 = 0.6


def evaluate_config(communities, config, distance_matrix, daily_demand, population):
    S5, H5, D5 = population
    total_elderly = (S5 + H5 + D5).sum()

    assignment, remaining_cap, s1_values, s2_values = assign_user_equilibrium(
        communities, config, distance_matrix, daily_demand
    )

    n = len(communities)
    satisfaction_scores = np.zeros(n)
    covered_elderly = 0.0
    covered_count = 0

    for j in range(n):
        if assignment[j] >= 0:
            covered_elderly += S5[j] + H5[j] + D5[j]
            covered_count += 1
            s1 = s1_values[j]
            s2 = s2_values.get(assignment[j], 0.6)
            s3 = S3_Q2
            satisfaction_scores[j] = overall_satisfaction(s1, s2, s3)
        else:
            satisfaction_scores[j] = 0.0

    coverage = covered_elderly / total_elderly if total_elderly > 0 else 0.0
    avg_satisfaction = (
        np.mean(satisfaction_scores[satisfaction_scores > 0])
        if covered_count > 0
        else 0.0
    )
    objective = 0.5 * coverage + 0.5 * avg_satisfaction

    return {
        "assignment": assignment,
        "coverage": coverage,
        "avg_satisfaction": avg_satisfaction,
        "satisfaction_scores": satisfaction_scores,
        "objective": objective,
        "s1_values": s1_values,
        "s2_values": dict(s2_values),
        "covered_count": covered_count,
    }


def compare_allocation_models(
    communities, config, distance_matrix, daily_demand, population, communities_list
):
    """对给定配置，运行所有分配模型并打印对比"""
    print(f"\n  配置: {[(communities_list[i], SIZE_LABEL[s]) for i, s in config]}")
    print(f"  {'模型':<18} {'覆盖率':>8} {'满意度':>8} {'目标值':>8} {'覆盖数':>6}")

    # 用户均衡（一对一）
    r1 = evaluate_config(communities, config, distance_matrix, daily_demand, population)
    print(
        f"  {'均衡(1对1)':<18} {r1['coverage'] * 100:>7.1f}% {r1['avg_satisfaction']:>8.4f} {r1['objective']:>8.4f} {r1['covered_count']:>4}/{len(communities)}"
    )

    r0 = evaluate_config_greedy(
        communities, config, distance_matrix, daily_demand, population
    )
    print(
        f"  {'贪心(1对1)':<18} {r0['coverage'] * 100:>7.1f}% {r0['avg_satisfaction']:>8.4f} {r0['objective']:>8.4f} {r0['covered_count']:>4}/{len(communities)}"
    )


def evaluate_config_greedy(
    communities, config, distance_matrix, daily_demand, population
):
    """贪心分配（一对一，作为对比基线）"""
    S5, H5, D5 = population
    total_elderly = (S5 + H5 + D5).sum()

    assignment, remaining_cap, s1_values, s2_values = assign_communities(
        communities, config, distance_matrix, daily_demand
    )

    n = len(communities)
    satisfaction_scores = np.zeros(n)
    covered_elderly = 0.0
    covered_count = 0

    for j in range(n):
        if assignment[j] >= 0:
            covered_elderly += S5[j] + H5[j] + D5[j]
            covered_count += 1
            s1 = s1_values[j]
            s2 = s2_values.get(assignment[j], 0.6)
            s3 = S3_Q2
            satisfaction_scores[j] = overall_satisfaction(s1, s2, s3)
        else:
            satisfaction_scores[j] = 0.0

    coverage = covered_elderly / total_elderly if total_elderly > 0 else 0.0
    avg_satisfaction = (
        np.mean(satisfaction_scores[satisfaction_scores > 0])
        if covered_count > 0
        else 0.0
    )
    objective = 0.5 * coverage + 0.5 * avg_satisfaction

    return {
        "assignment": assignment,
        "coverage": coverage,
        "avg_satisfaction": avg_satisfaction,
        "satisfaction_scores": satisfaction_scores,
        "objective": objective,
        "s1_values": s1_values,
        "s2_values": dict(s2_values),
        "covered_count": covered_count,
    }


def compute_annual_profit(
    config, assignment, population, S5, H5, D5, demand, revenue, cap, n,
    satisfaction_scores=None,
):
    """基于社区级分项服务需求准确计算年度利润。

    有效服务人次 = 理论需求人次 × 服务满意度（S，取值 0.6~1.0）。
    """
    stations = {idx: size for idx, size in config}
    services = demand.index.tolist()
    revenue_series = revenue["单次营收_元"]
    cost_series = revenue["单次直接支出_元"]

    service_daily = compute_daily_service_demand(
        population, S5, H5, D5, demand, revenue, cap
    )

    total_revenue = 0.0
    total_direct_cost = 0.0
    daily_visits_per_station = {i: 0.0 for i in stations}

    per_station_revenue = {i: 0.0 for i in stations}
    per_station_cost = {i: 0.0 for i in stations}

    for j in range(n):
        i = assignment[j]
        if i < 0:
            continue
        eff = satisfaction_scores[j] if satisfaction_scores is not None else 1.0
        for s_idx, service in enumerate(services):
            visits = service_daily[j, s_idx] * eff
            rev = revenue_series.get(service, 0)
            cost = cost_series.get(service, 0)
            daily_visits_per_station[i] += visits
            per_station_revenue[i] += visits * rev * DAYS_PER_YEAR
            per_station_cost[i] += visits * cost * DAYS_PER_YEAR

    total_revenue = sum(per_station_revenue.values())
    total_direct_cost = sum(per_station_cost.values())

    annual_mgmt = sum(DAILY_MGMT[stations[i]] * DAYS_PER_YEAR for i in stations)
    construction_cost = sum(STATION_COST[stations[i]] * 10000 for i in stations)
    annual_depreciation = construction_cost / 20.0

    profit = total_revenue - total_direct_cost - annual_mgmt - annual_depreciation

    result = {
        "annual_revenue": total_revenue,
        "annual_direct_cost": total_direct_cost,
        "annual_mgmt_cost": annual_mgmt,
        "annual_depreciation": annual_depreciation,
        "annual_profit": profit,
        "construction_cost": construction_cost,
    }

    per_station = {}
    for idx, size in config:
        sta_mgmt = DAILY_MGMT[size] * DAYS_PER_YEAR
        sta_depr = STATION_COST[size] * 10000 / 20.0
        sta_profit = (
            per_station_revenue[idx] - per_station_cost[idx] - sta_mgmt - sta_depr
        )
        per_station[idx] = {
            "size": SIZE_LABEL[size],
            "daily_visits": round(daily_visits_per_station[idx], 1),
            "annual_revenue": per_station_revenue[idx],
            "annual_direct_cost": per_station_cost[idx],
            "annual_mgmt_cost": sta_mgmt,
            "annual_depreciation": sta_depr,
            "annual_profit": sta_profit,
        }

    result["per_station"] = per_station
    return result


def solve_problem2():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap, distance = load_base_data()
    communities_list, _, S5, H5, D5 = predict_population(population, years=5)
    n = len(communities_list)
    communities = list(range(n))

    daily_demand = compute_daily_demand_total(
        population, S5, H5, D5, demand, revenue, cap
    )

    print("5年末各小区老人数量：")
    for i, c in enumerate(communities_list):
        total = S5[i] + H5[i] + D5[i]
        print(
            f"  {c}: 自理={S5[i]:.1f}, 半失能={H5[i]:.1f}, 失能={D5[i]:.1f}, 总计={total:.1f}"
        )

    print(f"\n各小区日需服务人次：")
    for i, c in enumerate(communities_list):
        print(f"  {c}: {daily_demand[i]:.1f} 人次/日")
    print(f"  总计: {daily_demand.sum():.1f} 人次/日")

    configs = enumerate_feasible_configs(n)
    print(f"\n可行建站方案总数：{len(configs)}")

    best = None
    best_result = None

    scored = []
    for idx, config in enumerate(configs):
        if idx % 5000 == 0:
            print(f"  评估进度：{idx}/{len(configs)}")

        pop_tuple = (S5, H5, D5)
        result = evaluate_config(communities, config, distance, daily_demand, pop_tuple)
        scored.append((config, result["objective"], result))

        if best is None or result["objective"] >= best_result["objective"]:
            best = config
            best_result = result

    print(f"\n{'=' * 60}")
    print("2.1 最优方案")
    print(f"{'=' * 60}")
    print(f"建设站点数：{len(best)}")
    total_budget = sum(STATION_COST[size] for _, size in best)
    print(f"总建设成本：{total_budget} 万元（预算 {BUDGET} 万元）")

    # 并列最优检测
    best_obj = best_result["objective"]
    tied = [s for s in scored if abs(s[1] - best_obj) < 1e-6]
    if len(tied) > 1:
        print(f"\n并列最优方案（共 {len(tied)} 个，目标值 = {best_obj:.6f}）：")
        for cfg, obj, _ in tied:
            c_names = [(communities_list[i], SIZE_LABEL[s]) for i, s in cfg]
            print(f"  {c_names}")

    for idx, size in best:
        c_name = communities_list[idx]
        print(f"  小区 {c_name}: {SIZE_LABEL[size]} ({STATION_COST[size]}万元)")

    coverage_pct = best_result["coverage"] * 100
    print(f"\n服务覆盖率：{coverage_pct:.1f}%")
    print(f"平均满意度：{best_result['avg_satisfaction']:.4f}")

    print(f"\n各小区满意度：")
    for i, c in enumerate(communities_list):
        assigned = best_result["assignment"][i]
        station_name = communities_list[assigned] if assigned >= 0 else "无"
        s1 = best_result["s1_values"][i]
        s2 = best_result["s2_values"].get(assigned, 0.0)
        sat = best_result["satisfaction_scores"][i]
        print(
            f"  小区 {c}: 分配到站点 {station_name} | S1={s1:.2f} S2={s2:.2f} 总={sat:.4f}"
        )

    profit_result = compute_annual_profit(
        best, best_result["assignment"], population, S5, H5, D5, demand, revenue, cap, n,
        satisfaction_scores=best_result["satisfaction_scores"],
    )

    print(f"\n2.3 年度利润分析：")
    print(f"  年营收：{profit_result['annual_revenue']:.0f} 元")
    print(f"  年直接支出：{profit_result['annual_direct_cost']:.0f} 元")
    print(f"  年管理成本：{profit_result['annual_mgmt_cost']:.0f} 元")
    print(f"  年折旧：{profit_result['annual_depreciation']:.0f} 元")
    print(f"  年利润：{profit_result['annual_profit']:.0f} 元")

    for idx, info in profit_result["per_station"].items():
        c_name = communities_list[idx]
        print(
            f"  站点 {c_name} ({info['size']}): "
            f"日服务 {info['daily_visits']} 人次, "
            f"年利润 {info['annual_profit']:.0f} 元"
        )

    result_records = []
    for i, c in enumerate(communities_list):
        assigned = best_result["assignment"][i]
        station_name = communities_list[assigned] if assigned >= 0 else "无"
        size = SIZE_LABEL[dict(best).get(assigned, 0)] if assigned >= 0 else "无"
        result_records.append(
            {
                "小区": c,
                "自理老人数": round(S5[i], 1),
                "半失能老人数": round(H5[i], 1),
                "失能老人数": round(D5[i], 1),
                "分配站点": station_name,
                "站点规模": size,
                "距离满意度S1": round(float(best_result["s1_values"][i]), 4),
                "响应满意度S2": round(
                    float(best_result["s2_values"].get(assigned, 0.0)), 4
                ),
                "总体满意度": round(float(best_result["satisfaction_scores"][i]), 4),
                "日服务需求": round(daily_demand[i], 1),
            }
        )

    result_df = pd.DataFrame(result_records)
    result_df.to_csv(
        os.path.join(RESULTS_DIR, "2.1_optimal_solution.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    profit_records = []
    for idx, info in profit_result["per_station"].items():
        c_name = communities_list[idx]
        profit_records.append(
            {
                "站点小区": c_name,
                "规模": info["size"],
                "日服务人次": info["daily_visits"],
                "年营收_元": round(info["annual_revenue"]),
                "年直接支出_元": round(info["annual_direct_cost"]),
                "年管理成本_元": round(info["annual_mgmt_cost"]),
                "年折旧_元": round(info["annual_depreciation"]),
                "年利润_元": round(info["annual_profit"]),
            }
        )
    profit_df = pd.DataFrame(profit_records)
    profit_df.to_csv(
        os.path.join(RESULTS_DIR, "2.3_annual_profit.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    print(f"\n{'=' * 60}")
    print("分配模型对比 (最优配置)")
    print(f"{'=' * 60}")
    compare_allocation_models(
        communities, best, distance, daily_demand, pop_tuple, communities_list
    )

    return best, best_result, profit_result, daily_demand, (S5, H5, D5)



def solve_problem2_greedy():
    """穷举所有可行配置 + 贪心分配（对照基线）"""
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap, distance = load_base_data()
    communities_list, _, S5, H5, D5 = predict_population(population, years=5)
    n = len(communities_list)
    communities = list(range(n))

    daily_demand = compute_daily_demand_total(
        population, S5, H5, D5, demand, revenue, cap
    )

    print("5年末各小区老人数量：")
    for i, c in enumerate(communities_list):
        total = S5[i] + H5[i] + D5[i]
        print(
            f"  {c}: 自理={S5[i]:.1f}, 半失能={H5[i]:.1f}, 失能={D5[i]:.1f}, 总计={total:.1f}"
        )

    print(f"\n各小区日需服务人次：")
    for i, c in enumerate(communities_list):
        print(f"  {c}: {daily_demand[i]:.1f} 人次/日")
    print(f"  总计: {daily_demand.sum():.1f} 人次/日")

    configs = enumerate_feasible_configs(n)
    print(f"\n可行建站方案总数：{len(configs)}")

    best = None
    best_result = None
    pop_tuple = (S5, H5, D5)

    for idx, config in enumerate(configs):
        if idx % 5000 == 0:
            print(f"  评估进度：{idx}/{len(configs)}")

        result = evaluate_config_greedy(communities, config, distance, daily_demand, pop_tuple)
        if best is None or result["objective"] >= best_result["objective"]:
            best = config
            best_result = result

    print(f"\n{'=' * 60}")
    print("2.1 最优方案 (贪心分配)")
    print(f"{'=' * 60}")
    print(f"建设站点数：{len(best)}")
    total_budget = sum(STATION_COST[size] for _, size in best)
    print(f"总建设成本：{total_budget} 万元（预算 {BUDGET} 万元）")

    for idx, size in best:
        c_name = communities_list[idx]
        print(f"  小区 {c_name}: {SIZE_LABEL[size]} ({STATION_COST[size]}万元)")

    coverage_pct = best_result["coverage"] * 100
    print(f"\n服务覆盖率：{coverage_pct:.1f}%")
    print(f"平均满意度：{best_result['avg_satisfaction']:.4f}")

    print(f"\n各小区满意度：")
    for i, c in enumerate(communities_list):
        assigned = best_result["assignment"][i]
        station_name = communities_list[assigned] if assigned >= 0 else "无"
        s1 = best_result["s1_values"][i]
        s2 = best_result["s2_values"].get(assigned, 0.0)
        sat = best_result["satisfaction_scores"][i]
        print(
            f"  小区 {c}: 分配到站点 {station_name} | S1={s1:.2f} S2={s2:.2f} 总={sat:.4f}"
        )

    profit_result = compute_annual_profit(
        best, best_result["assignment"], population, S5, H5, D5, demand, revenue, cap, n,
        satisfaction_scores=best_result["satisfaction_scores"],
    )

    print(f"\n2.3 年度利润分析：")
    print(f"  年营收：{profit_result['annual_revenue']:.0f} 元")
    print(f"  年直接支出：{profit_result['annual_direct_cost']:.0f} 元")
    print(f"  年管理成本：{profit_result['annual_mgmt_cost']:.0f} 元")
    print(f"  年折旧：{profit_result['annual_depreciation']:.0f} 元")
    print(f"  年利润：{profit_result['annual_profit']:.0f} 元")

    for idx, info in profit_result["per_station"].items():
        c_name = communities_list[idx]
        print(
            f"  站点 {c_name} ({info['size']}): "
            f"日服务 {info['daily_visits']} 人次, "
            f"年利润 {info['annual_profit']:.0f} 元"
        )

    result_records = []
    for i, c in enumerate(communities_list):
        assigned = best_result["assignment"][i]
        station_name = communities_list[assigned] if assigned >= 0 else "无"
        size = SIZE_LABEL[dict(best).get(assigned, 0)] if assigned >= 0 else "无"
        result_records.append(
            {
                "小区": c,
                "自理老人数": round(S5[i], 1),
                "半失能老人数": round(H5[i], 1),
                "失能老人数": round(D5[i], 1),
                "分配站点": station_name,
                "站点规模": size,
                "距离满意度S1": round(float(best_result["s1_values"][i]), 4),
                "响应满意度S2": round(
                    float(best_result["s2_values"].get(assigned, 0.0)), 4
                ),
                "总体满意度": round(float(best_result["satisfaction_scores"][i]), 4),
                "日服务需求": round(daily_demand[i], 1),
            }
        )

    result_df = pd.DataFrame(result_records)
    result_df.to_csv(
        os.path.join(RESULTS_DIR, "2.1_optimal_solution_greedy.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    profit_records = []
    for idx, info in profit_result["per_station"].items():
        c_name = communities_list[idx]
        profit_records.append(
            {
                "站点小区": c_name,
                "规模": info["size"],
                "日服务人次": info["daily_visits"],
                "年营收_元": round(info["annual_revenue"]),
                "年直接支出_元": round(info["annual_direct_cost"]),
                "年管理成本_元": round(info["annual_mgmt_cost"]),
                "年折旧_元": round(info["annual_depreciation"]),
                "年利润_元": round(info["annual_profit"]),
            }
        )
    profit_df = pd.DataFrame(profit_records)
    profit_df.to_csv(
        os.path.join(RESULTS_DIR, "2.3_annual_profit_greedy.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    print(f"\n{'=' * 60}")
    print("分配模型对比 (最优配置)")
    print(f"{'=' * 60}")
    compare_allocation_models(
        communities, best, distance, daily_demand, pop_tuple, communities_list
    )

    return best, best_result, profit_result, daily_demand, (S5, H5, D5)


if __name__ == "__main__":
    solve_problem2()
