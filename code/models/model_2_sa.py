import os
import math
import random
import pandas as pd

from code.common import (
    RESULTS_DIR,
    STATION_COST,
    DAILY_MGMT,
    SIZE_LABEL,
    BUDGET,
    DAYS_PER_YEAR,
    load_base_data,
    predict_population,
    compute_daily_demand_total,
)

from code.models.model_2_optimization import (
    assign_communities,
    evaluate_config,
    compute_annual_profit,
)

SIZE_VALUES = [1, 2, 3]


def random_initial_state(n):
    state = [0] * n
    cost = 0.0
    for i in range(n):
        if random.random() < 0.4:
            s = random.choice(SIZE_VALUES)
            if cost + STATION_COST[s] <= BUDGET:
                state[i] = s
                cost += STATION_COST[s]
    return state


def state_to_config(state):
    return [(i, size) for i, size in enumerate(state) if size > 0]


def config_cost(state):
    return sum(STATION_COST[s] for s in state if s > 0)


def fitness(state, communities, distance, daily_demand, pop_tuple):
    config = state_to_config(state)
    result = evaluate_config(communities, config, distance, daily_demand, pop_tuple)
    cost = config_cost(state)
    penalty = max(0, cost - BUDGET) * 0.5
    return result["objective"] - penalty, result


def neighbor(state):
    n = len(state)
    new = state[:]
    r = random.random()

    built = [i for i, s in enumerate(new) if s > 0]
    empty = [i for i, s in enumerate(new) if s == 0]

    if r < 0.40 and built:
        i = random.choice(built)
        candidates = [s for s in SIZE_VALUES if s != new[i]]
        if candidates:
            new[i] = random.choice(candidates)

    elif r < 0.65 and empty:
        i = random.choice(empty)
        s = random.choice(SIZE_VALUES)
        new[i] = s

    elif r < 0.82 and built:
        i = random.choice(built)
        new[i] = 0

    else:
        if len(built) >= 2:
            i, j = random.sample(built, 2)
            new[i], new[j] = new[j], new[i]

    return new


def solve_sa(
    communities,
    distance,
    daily_demand,
    pop_tuple,
    t0=0.1,
    alpha=0.95,
    steps_per_temp=100,
    max_no_improve=50,
    t_min=1e-6,
    max_iters=3000,
):
    n = len(communities)
    current = random_initial_state(n)
    current_fit, current_result = fitness(
        current, communities, distance, daily_demand, pop_tuple
    )

    best_state = current[:]
    best_fit = current_fit
    best_result = current_result

    t = t0
    no_improve = 0
    iteration = 0

    while t > t_min and no_improve < max_no_improve and iteration < max_iters:
        improved_this_temp = False

        for _ in range(steps_per_temp):
            iteration += 1
            candidate = neighbor(current)
            cand_fit, cand_result = fitness(
                candidate, communities, distance, daily_demand, pop_tuple
            )

            delta = cand_fit - current_fit
            if delta > 0 or random.random() < math.exp(delta / t):
                current = candidate
                current_fit = cand_fit
                current_result = cand_result

                if current_fit > best_fit:
                    best_state = current[:]
                    best_fit = current_fit
                    best_result = current_result
                    improved_this_temp = True

        if improved_this_temp:
            no_improve = 0
        else:
            no_improve += 1

        t *= alpha

    return best_state, best_result, iteration


def solve_sa_with_stats(
    communities,
    distance,
    daily_demand,
    pop_tuple,
    n_restarts=5,
    **sa_kwargs,
):
    best_overall = None
    best_fit_overall = -float("inf")
    best_state_overall = None
    total_iters = 0

    for restart in range(n_restarts):
        state, result, iters = solve_sa(
            communities, distance, daily_demand, pop_tuple, **sa_kwargs
        )
        total_iters += iters
        fit_val = result["objective"]

        if fit_val > best_fit_overall:
            best_fit_overall = fit_val
            best_overall = result
            best_state_overall = state

        print(f"  第{restart + 1}次重启: 目标={fit_val:.6f}, 迭代={iters}次")

    return best_state_overall, best_overall, total_iters


def solve_problem2_sa():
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

    print(f"\n开始模拟退火搜索（5次重启）...")
    best_state, best_result, total_iters = solve_sa_with_stats(
        communities,
        distance,
        daily_demand,
        pop_tuple,
        n_restarts=5,
    )

    best = state_to_config(best_state)

    print(f"\n{'=' * 60}")
    print("2.1 最优方案 (SA)")
    print(f"{'=' * 60}")
    print(f"建设站点数：{len(best)}")
    print(f"SA总迭代次数: {total_iters}")
    total_cost = sum(STATION_COST[size] for _, size in best)
    print(f"总建设成本：{total_cost} 万元（预算 {BUDGET} 万元）")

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
        best,
        best_result["assignment"],
        population,
        S5,
        H5,
        D5,
        demand,
        revenue,
        cap,
        n,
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
        os.path.join(RESULTS_DIR, "2.1_optimal_solution_sa.csv"),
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
        os.path.join(RESULTS_DIR, "2.3_annual_profit_sa.csv"),
        index=False,
        encoding="utf-8-sig",
    )

    return best, best_result, profit_result, daily_demand, pop_tuple


if __name__ == "__main__":
    solve_problem2_sa()
