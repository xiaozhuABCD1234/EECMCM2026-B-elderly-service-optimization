import os
import numpy as np
import pandas as pd
import pulp

from code.common import (
    RESULTS_DIR,
    STATION_COST,
    DAILY_CAP,
    DAILY_MGMT,
    SIZE_LABEL,
    BUDGET,
    MAX_DIST,
    DAYS_PER_YEAR,
    s1_distance,
    s2_response,
    overall_satisfaction,
    load_base_data,
    predict_population,
    compute_daily_demand_total,
    enumerate_feasible_configs,
)

from code.models.model_2_optimization import (
    assign_user_equilibrium,
    evaluate_config,
    compute_annual_profit,
)


def inner_ilp_coverage(
    stations, communities, distance_matrix, daily_demand, S5, H5, D5
):
    """
    给定站点配置，ILP 求近似最优分配。
    目标 = 覆盖率(0.5) + 距离满意度(0.2×0.5) + S3基础(0.5×0.5)
    不含 s2（负载满意度）项，因 s2 是负载率的分段函数，无法在线性规划中
    线性表达（需 Big-M + 乘积线性化，单次求解 ~0.2s 而非 ~5ms）。
    ILP 结果将用完整目标函数（含 s2）重评后与贪心+均衡比较。
    """
    n = len(communities)
    k = len(stations)
    elderly = S5 + H5 + D5

    station_list = list(stations.keys())
    cap = {i: DAILY_CAP[stations[i]] for i in station_list}
    dist_matrix = distance_matrix.values

    feasible = np.zeros((k, n), dtype=bool)
    s1_param = np.zeros((k, n))
    for i_idx, i in enumerate(station_list):
        for j in communities:
            d = dist_matrix[j, i]
            feasible[i_idx, j] = d <= MAX_DIST
            s1_param[i_idx, j] = s1_distance(d) if d <= MAX_DIST else 0.0

    prob = pulp.LpProblem("max_coverage", pulp.LpMaximize)

    x = {}
    for i_idx in range(k):
        for j in communities:
            if feasible[i_idx, j]:
                x[(i_idx, j)] = pulp.LpVariable(f"x_{i_idx}_{j}", cat="Binary")
            else:
                x[(i_idx, j)] = pulp.LpVariable(
                    f"x_{i_idx}_{j}", lowBound=0, upBound=0, cat="Binary"
                )

    u = {j: pulp.LpVariable(f"u_{j}", cat="Binary") for j in communities}

    total_elderly = elderly.sum()
    w_elderly = 0.5 / total_elderly
    w_s1 = 0.5 / n * 0.2
    w_base = 0.5 / n * 0.5

    prob += pulp.lpSum(
        (1 - u[j]) * (w_elderly * elderly[j] + w_base)
        + pulp.lpSum(x[(i_idx, j)] * w_s1 * s1_param[i_idx, j] for i_idx in range(k))
        for j in communities
    )

    for j in communities:
        prob += pulp.lpSum(x[(i_idx, j)] for i_idx in range(k)) + u[j] == 1

    for i_idx, i in enumerate(station_list):
        prob += (
            pulp.lpSum(daily_demand[j] * x[(i_idx, j)] for j in communities) <= cap[i]
        )

    prob.solve(pulp.PULP_CBC_CMD(msg=False))

    if pulp.LpStatus[prob.status] != "Optimal":
        return None

    assignment = [-1] * n
    station_loads = {i: 0.0 for i in station_list}

    for i_idx, i in enumerate(station_list):
        for j in communities:
            if pulp.value(x[(i_idx, j)]) > 0.5:
                assignment[j] = i
                station_loads[i] += daily_demand[j]

    s1_values = np.zeros(n)
    s2_values = {}
    for i_idx, i in enumerate(station_list):
        for j in communities:
            if assignment[j] == i:
                s1_values[j] = s1_param[i_idx, j]
        ratio = station_loads[i] / cap[i] if cap[i] > 0 else 0.0
        s2_values[i] = s2_response(ratio)

    satisfaction_scores = np.zeros(n)
    for j in communities:
        if assignment[j] >= 0:
            s1 = s1_values[j]
            s2 = s2_values.get(assignment[j], 0.6)
            s3 = 0.6
            satisfaction_scores[j] = overall_satisfaction(s1, s2, s3)

    return assignment, s1_values, s2_values, satisfaction_scores, station_loads


def build_result_dict(
    config, assignment, s1_values, s2_values, satisfaction_scores, population
):
    S5, H5, D5 = population
    total_elderly = (S5 + H5 + D5).sum()
    n = len(S5)

    covered_elderly = sum(S5[j] + H5[j] + D5[j] for j in range(n) if assignment[j] >= 0)
    covered_count = sum(1 for j in range(n) if assignment[j] >= 0)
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
        "s2_values": s2_values,
        "covered_count": covered_count,
    }


def solve_problem2_exact():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap, distance = load_base_data()
    communities_list, _, S5, H5, D5 = predict_population(population, years=5)
    n = len(communities_list)
    communities = list(range(n))

    daily_demand = compute_daily_demand_total(
        population, S5, H5, D5, demand, revenue, cap
    )
    pop_tuple = (S5, H5, D5)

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

    # ---- Phase 1: Greedy enumeration (fast) ----
    scored = []
    best = None
    best_result = None

    for idx, config in enumerate(configs):
        if idx % 5000 == 0:
            print(f"  评估进度：{idx}/{len(configs)}")

        result = evaluate_config(communities, config, distance, daily_demand, pop_tuple)
        scored.append((config, result["objective"]))

        if best is None or result["objective"] > best_result["objective"]:
            best = config
            best_result = result

    print(f"\n贪心最优目标值：{best_result['objective']:.6f}")
    print(f"  配置：{[(communities_list[i], SIZE_LABEL[s]) for i, s in best]}")

    # ---- Phase 2: ILP improvement for top-5 configs ----
    scored.sort(key=lambda x: x[1], reverse=True)
    top_configs = [s[0] for s in scored[:5]]

    print(f"\n对最优的5个配置做 ILP 内层优化...")
    ilp_best = best
    ilp_best_result = best_result

    for rank, config in enumerate(top_configs):
        stations = {idx: size for idx, size in config}
        if not stations:
            continue
        ilp_result = inner_ilp_coverage(
            stations, communities, distance, daily_demand, S5, H5, D5
        )
        if ilp_result is None:
            continue

        assignment, s1_values, s2_values, satisfaction_scores, _ = ilp_result
        result_dict = build_result_dict(
            config, assignment, s1_values, s2_values, satisfaction_scores, pop_tuple
        )

        # 用户均衡后处理
        eq_assign, _, eq_s1, eq_s2 = assign_user_equilibrium(
            communities, config, distance, daily_demand
        )
        eq_sat_scores = np.zeros(n)
        for j in communities:
            if eq_assign[j] >= 0:
                s1 = eq_s1[j]
                s2v = eq_s2.get(eq_assign[j], 0.6)
                eq_sat_scores[j] = overall_satisfaction(s1, s2v, 1.0)
        eq_dict = build_result_dict(
            config, eq_assign, eq_s1, eq_s2, eq_sat_scores, pop_tuple
        )

        greedy_obj = next(obj for c, obj in scored if c == config)
        print(
            f"  第{rank + 1}名: 贪心={greedy_obj:.6f}  ILP={result_dict['objective']:.6f}  均衡={eq_dict['objective']:.6f}"
        )

        if result_dict["objective"] > ilp_best_result["objective"]:
            ilp_best = config
            ilp_best_result = result_dict

        if eq_dict["objective"] > ilp_best_result["objective"]:
            ilp_best = config
            ilp_best_result = eq_dict

    best = ilp_best
    best_result = ilp_best_result

    print(f"\n{'=' * 60}")
    print("2.1 最优方案 (Exact ILP)")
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
                "小区": str(c),
                "自理老人数": round(float(S5[i]), 1),
                "半失能老人数": round(float(H5[i]), 1),
                "失能老人数": round(float(D5[i]), 1),
                "分配站点": str(station_name),
                "站点规模": str(size),
                "距离满意度S1": round(float(best_result["s1_values"][i]), 4),
                "响应满意度S2": round(
                    float(best_result["s2_values"].get(assigned, 0.0)), 4
                ),
                "总体满意度": round(float(best_result["satisfaction_scores"][i]), 4),
                "日服务需求": round(float(daily_demand[i]), 1),
            }
        )

    result_df = pd.DataFrame(result_records)
    result_df.to_csv(
        os.path.join(RESULTS_DIR, "2.1_optimal_solution_exact.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    profit_records = []
    for idx, info in profit_result["per_station"].items():
        c_name = communities_list[idx]
        profit_records.append(
            {
                "站点小区": str(c_name),
                "规模": str(info["size"]),
                "日服务人次": round(float(info["daily_visits"]), 1),
                "年营收_元": round(float(info["annual_revenue"])),
                "年直接支出_元": round(float(info["annual_direct_cost"])),
                "年管理成本_元": round(float(info["annual_mgmt_cost"])),
                "年折旧_元": round(float(info["annual_depreciation"])),
                "年利润_元": round(float(info["annual_profit"])),
            }
        )
    profit_df = pd.DataFrame(profit_records)
    profit_df.to_csv(
        os.path.join(RESULTS_DIR, "2.3_annual_profit_exact.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    return best, best_result, profit_result, daily_demand, pop_tuple


if __name__ == "__main__":
    solve_problem2_exact()
