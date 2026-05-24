import os
import numpy as np
import pandas as pd
from itertools import product

from code.common import (
    RESULTS_DIR,
    STATION_COST,
    DAILY_MGMT,
    SIZE_LABEL,
    DAYS_PER_YEAR,
    SUBSIDY_PER_VISIT,
    SUBSIDY_DAILY_CAP,
    MAX_PROFIT_RATE,
    MIN_PROFIT_RATE,
    W1, W2, W3,
    load_base_data,
    predict_population,
    compute_daily_service_demand,
)

SERVICES = ["助餐", "日间照料", "上门护理", "康复理疗", "助浴"]
EMERGENCY = "紧急救助"

S3_LEVELS = [
    (1.0, 1.00),
    (1.1, 0.90),
    (1.2, 0.75),
    (1.5, 0.60),
]


def load_q2_solution():
    df = pd.read_csv(os.path.join(RESULTS_DIR, "2.1_optimal_solution.csv"))
    return df


def build_station_info(q2_df, comm_names):
    comm_to_station = {}
    comm_to_s1 = {}
    stations = {}

    for _, row in q2_df.iterrows():
        c = row["小区"]
        station = row["分配站点"]
        comm_to_station[c] = station
        comm_to_s1[c] = row["距离满意度S1"]
        if station == "无":
            continue
        if station not in stations:
            size_map = {"小型": 1, "中型": 2, "大型": 3}
            stations[station] = {
                "size": size_map[row["站点规模"]],
                "assigned": [],
                "s2": row["响应满意度S2"],
            }
        stations[station]["assigned"].append(c)

    return stations, comm_to_station, comm_to_s1


def evaluate_station_pricing(
    station_name, size, assigned_comms,
    base_prices, direct_costs, service_daily,
    elderly_counts, s1_map, s2_val, comm_to_idx,
    services,
):
    n_services = len(base_prices)
    emergency_idx = services.index(EMERGENCY)
    opt_indices = [k for k in range(n_services) if k != emergency_idx]
    n_opt = len(opt_indices)

    comm_indices = np.array([comm_to_idx[c] for c in assigned_comms])
    n_assigned = len(comm_indices)

    comm_demands = service_daily[comm_indices, :]
    comm_elderly = elderly_counts[comm_indices]
    s1_vals = np.array([s1_map[c] for c in assigned_comms])

    mgmt = DAILY_MGMT[size] * DAYS_PER_YEAR
    depr = STATION_COST[size] * 10000 / 20.0
    daily_cap = SUBSIDY_DAILY_CAP[size]
    annual_subsidy_cap = daily_cap * DAYS_PER_YEAR

    total_elderly_assigned = comm_elderly.sum()

    best = None
    best_obj = -np.inf

    for levels in product(range(len(S3_LEVELS)), repeat=n_opt):
        s3_k = np.ones(n_services)
        prices = base_prices.copy().astype(float)
        for k_idx, opt_k in enumerate(opt_indices):
            ratio, s3 = S3_LEVELS[levels[k_idx]]
            s3_k[opt_k] = s3
            prices[opt_k] = base_prices[opt_k] * ratio

        demand_total = comm_demands.sum(axis=1)
        weighted_s3 = comm_demands @ s3_k
        s3_j = np.divide(
            weighted_s3, demand_total,
            out=np.ones(n_assigned), where=demand_total > 0,
        )

        s_j = W1 * s1_vals + W2 * s2_val + W3 * s3_j
        np.clip(s_j, 0.6, 1.0, out=s_j)

        eff_visits = comm_demands * s_j[:, np.newaxis]
        annual_visits = eff_visits * DAYS_PER_YEAR

        station_revenue = (annual_visits @ prices).sum()
        station_direct_cost = (annual_visits @ direct_costs).sum()

        non_emerg_mask = np.ones(n_services, dtype=bool)
        non_emerg_mask[emergency_idx] = False
        non_emerg_annual = annual_visits[:, non_emerg_mask].sum()
        subsidy = min(non_emerg_annual * SUBSIDY_PER_VISIT, annual_subsidy_cap)

        profit = station_revenue - station_direct_cost + subsidy - mgmt - depr
        total_cost = station_direct_cost + mgmt + depr
        profit_rate = profit / total_cost if total_cost > 0 else 0.0

        if profit_rate < MIN_PROFIT_RATE - 1e-9:
            continue
        if profit_rate > MAX_PROFIT_RATE + 1e-9:
            continue

        weighted_s = float(np.sum(comm_elderly * s_j))

        if weighted_s > best_obj:
            best_obj = weighted_s
            best = {
                "station": station_name,
                "levels": levels,
                "s3_k": s3_k.copy(),
                "prices": prices.copy(),
                "s_j": s_j.copy(),
                "s3_j": s3_j.copy(),
                "profit_rate": float(profit_rate),
                "subsidy": float(subsidy),
                "annual_revenue": float(station_revenue),
                "annual_direct_cost": float(station_direct_cost),
                "profit": float(profit),
                "weighted_satisfaction": float(weighted_s),
                "avg_satisfaction": float(weighted_s / total_elderly_assigned),
            }

    return best


def solve_uniform_s3_1(
    station_name, size, assigned_comms,
    base_prices, direct_costs, service_daily,
    elderly_counts, s1_map, s2_val, comm_to_idx,
    services,
):
    n_services = len(base_prices)
    emergency_idx = services.index(EMERGENCY)
    opt_indices = [k for k in range(n_services) if k != emergency_idx]
    n_opt = len(opt_indices)

    comm_indices = np.array([comm_to_idx[c] for c in assigned_comms])
    n_assigned = len(comm_indices)

    comm_demands = service_daily[comm_indices, :]
    comm_elderly = elderly_counts[comm_indices]
    s1_vals = np.array([s1_map[c] for c in assigned_comms])

    mgmt = DAILY_MGMT[size] * DAYS_PER_YEAR
    depr = STATION_COST[size] * 10000 / 20.0
    daily_cap = SUBSIDY_DAILY_CAP[size]
    annual_subsidy_cap = daily_cap * DAYS_PER_YEAR
    total_elderly_assigned = comm_elderly.sum()

    s3_k = np.ones(n_services)

    demand_total = comm_demands.sum(axis=1)
    weighted_s3 = comm_demands @ s3_k
    s3_j = np.divide(
        weighted_s3, demand_total,
        out=np.ones(n_assigned), where=demand_total > 0,
    )

    s_j_const = W1 * s1_vals + W2 * s2_val + W3 * s3_j
    np.clip(s_j_const, 0.6, 1.0, out=s_j_const)

    def compute_for_multiplier(m):
        prices = base_prices.copy().astype(float)
        prices[opt_indices] = base_prices[opt_indices] * m

        s_j = s_j_const.copy()

        eff_visits = comm_demands * s_j[:, np.newaxis]
        annual_visits = eff_visits * DAYS_PER_YEAR

        station_revenue = (annual_visits @ prices).sum()
        station_direct_cost = (annual_visits @ direct_costs).sum()

        non_emerg_mask = np.ones(n_services, dtype=bool)
        non_emerg_mask[emergency_idx] = False
        non_emerg_annual = annual_visits[:, non_emerg_mask].sum()
        subsidy = min(non_emerg_annual * SUBSIDY_PER_VISIT, annual_subsidy_cap)

        profit = station_revenue - station_direct_cost + subsidy - mgmt - depr
        total_cost = station_direct_cost + mgmt + depr
        profit_rate = profit / total_cost if total_cost > 0 else 0.0
        return float(profit_rate), s_j, float(subsidy), float(station_revenue), float(station_direct_cost), float(profit)

    pr_at_base, *_ = compute_for_multiplier(1.0)

    if MIN_PROFIT_RATE - 1e-9 <= pr_at_base <= MAX_PROFIT_RATE + 1e-9:
        _, s_j, subsidy, rev, cost, profit = compute_for_multiplier(1.0)
        weighted_s = np.sum(comm_elderly * s_j)
        return {
                "station": station_name,
                "levels": tuple([0] * n_opt),
                "s3_k": np.ones(n_services),
                "prices": base_prices.copy().astype(float),
                "s_j": s_j.copy(),
                "s3_j": s3_j.copy(),
                "profit_rate": float(pr_at_base),
                "subsidy": float(subsidy),
                "annual_revenue": float(rev),
                "annual_direct_cost": float(cost),
                "profit": float(profit),
                "weighted_satisfaction": float(weighted_s),
                "avg_satisfaction": float(weighted_s / total_elderly_assigned),
                "uniform_multiplier": 1.0,
            }

    if pr_at_base > MAX_PROFIT_RATE:
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = (lo + hi) / 2.0
            pr, *_ = compute_for_multiplier(mid)
            if pr > MAX_PROFIT_RATE:
                hi = mid
            else:
                lo = mid
        valid_m = lo

        pr_valid, s_j, subsidy, rev, cost, profit = compute_for_multiplier(valid_m)
        if pr_valid >= MIN_PROFIT_RATE - 1e-9 and pr_valid <= MAX_PROFIT_RATE + 1e-9:
            weighted_s = np.sum(comm_elderly * s_j)
            final_prices = base_prices.copy().astype(float)
            final_prices[opt_indices] = base_prices[opt_indices] * valid_m
            return {
                "station": station_name,
                "levels": None,
                "s3_k": np.ones(n_services),
                "prices": final_prices,
                "s_j": s_j.copy(),
                "s3_j": s3_j.copy(),
                "profit_rate": float(pr_valid),
                "subsidy": float(subsidy),
                "annual_revenue": float(rev),
                "annual_direct_cost": float(cost),
                "profit": float(profit),
                "weighted_satisfaction": float(weighted_s),
                "avg_satisfaction": float(weighted_s / total_elderly_assigned),
                "uniform_multiplier": valid_m,
            }

    return None


def optimize_station(station_name, info, base_prices, direct_costs, service_daily,
                     elderly_counts, s1_map, comm_to_idx, services):
    size = info["size"]
    assigned = info["assigned"]
    s2_val = info["s2"]

    uniform_result = solve_uniform_s3_1(
        station_name, size, assigned,
        base_prices, direct_costs, service_daily,
        elderly_counts, s1_map, s2_val, comm_to_idx,
        services,
    )

    if uniform_result is not None:
        return uniform_result

    enum_result = evaluate_station_pricing(
        station_name, size, assigned,
        base_prices, direct_costs, service_daily,
        elderly_counts, s1_map, s2_val, comm_to_idx,
        services,
    )

    if enum_result is not None:
        return enum_result

    return None


def solve_problem3():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap, distance = load_base_data()
    communities_list, _, S5, H5, D5 = predict_population(population, years=5)
    n = len(communities_list)

    service_daily = compute_daily_service_demand(
        population, S5, H5, D5, demand, revenue, cap
    )
    services = list(demand.index)

    base_prices = revenue["单次直接支出_元"].values.astype(float)
    direct_costs = revenue["单次直接支出_元"].values.astype(float)

    q2_df = load_q2_solution()
    comm_names = list(population.index)
    comm_to_idx = {c: i for i, c in enumerate(comm_names)}
    elderly_counts = S5 + H5 + D5

    stations, comm_to_station, comm_to_s1 = build_station_info(q2_df, comm_names)

    print("=" * 70)
    print("问题 3：服务定价与政府补贴优化")
    print("=" * 70)

    all_results = []
    overall_satisfaction = np.zeros(n)
    overall_s3 = np.ones(n)
    overall_prices_per_community = {}

    for station_name in sorted(stations.keys()):
        info = stations[station_name]
        result = optimize_station(
            station_name, info,
            base_prices, direct_costs, service_daily,
            elderly_counts, comm_to_s1, comm_to_idx,
            services,
        )

        if result is None:
            print(f"\n  站点 {station_name}：未找到可行定价方案")
            all_results.append(None)
            continue

        all_results.append(result)

        for j, c in enumerate(info["assigned"]):
            c_idx = comm_to_idx[c]
            overall_satisfaction[c_idx] = result["s_j"][j]
            overall_s3[c_idx] = result["s3_j"][j]
            overall_prices_per_community[c] = {
                s: result["prices"][k]
                for k, s in enumerate(services)
            }

        mult_str = ""
        if "uniform_multiplier" in result and result["uniform_multiplier"] is not None:
            mult_str = f" (统一乘数={result['uniform_multiplier']:.4f})"

        print(f"\n  站点 {station_name} ({SIZE_LABEL[info['size']]}){mult_str}")
        print(f"    利润率：{result['profit_rate'] * 100:.2f}%")
        print(f"    年补贴：{result['subsidy']:.0f} 元")
        print(f"    年营收：{result['annual_revenue']:.0f} 元")
        print(f"    年直接支出：{result['annual_direct_cost']:.0f} 元")
        print(f"    年利润：{result['profit']:.0f} 元")
        print(f"    加权满意度：{result['weighted_satisfaction']:.2f}")
        print(f"    平均满意度：{result['avg_satisfaction']:.4f}")
        print(f"    服务定价：")
        emergency_idx = services.index(EMERGENCY)
        for k, s in enumerate(services):
            if k == emergency_idx:
                print(f"      {s}：免费（公益）")
            else:
                s3_val = result["s3_k"][k]
                ratio = result["prices"][k] / base_prices[k] if base_prices[k] > 0 else 0
                print(f"      {s}：{result['prices'][k]:.2f} 元/次 (S₃={s3_val:.2f}, 基准价倍数={ratio:.4f})")

        print(f"    各社区满意度：")
        for j, c in enumerate(info["assigned"]):
            c_idx = comm_to_idx[c]
            s1 = comm_to_s1[c]
            print(f"      {c}：S₁={s1:.2f}, S₂={info['s2']:.2f}, S₃={result['s3_j'][j]:.4f}, "
                  f"S={result['s_j'][j]:.4f}")

    print(f"\n{'=' * 70}")
    print("3.2 定价总结报告")
    print(f"{'=' * 70}")

    total_subsidy = sum(r["subsidy"] for r in all_results if r is not None)
    total_profit = sum(r["profit"] for r in all_results if r is not None)
    total_revenue = sum(r["annual_revenue"] for r in all_results if r is not None)
    total_cost = sum(r["annual_direct_cost"] for r in all_results if r is not None)
    covered_elderly = elderly_counts[overall_satisfaction > 0].sum()
    total_elderly = elderly_counts.sum()
    avg_s = np.average(
        overall_satisfaction[overall_satisfaction > 0],
        weights=elderly_counts[overall_satisfaction > 0],
    ) if covered_elderly > 0 else 0.0
    avg_s3 = np.average(
        overall_s3[overall_satisfaction > 0],
        weights=elderly_counts[overall_satisfaction > 0],
    ) if covered_elderly > 0 else 0.0

    print(f"  政府补贴总额：{total_subsidy:.0f} 元/年")
    print(f"  各站利润总额：{total_profit:.0f} 元/年")
    print(f"  总营收：{total_revenue:.0f} 元/年")
    print(f"  总直接支出：{total_cost:.0f} 元/年")
    print(f"  加权平均满意度：{avg_s:.4f}")
    print(f"  加权平均 S₃：{avg_s3:.4f}")
    print(f"  覆盖老人数：{covered_elderly:.0f}/{total_elderly:.0f} ({covered_elderly/total_elderly*100:.1f}%)")

    print(f"\n{'=' * 70}")
    print("各社区满意度明细")
    print(f"{'=' * 70}")
    for i, c in enumerate(comm_names):
        station = comm_to_station[c]
        if station == "无":
            print(f"  {c}：未覆盖")
        else:
            sat = overall_satisfaction[i]
            s3 = overall_s3[i]
            print(f"  {c} → 站点 {station}：S={sat:.4f}, S₃={s3:.4f}")

    print(f"\n{'=' * 70}")
    print("3.3 可及性影响分析（按老人类型）")
    print(f"{'=' * 70}")

    for elder_type, arr in [("自理", S5), ("半失能", H5), ("失能", D5)]:
        total = arr.sum()
        covered = arr[overall_satisfaction > 0].sum()
        avg_s_type = np.average(
            overall_satisfaction[overall_satisfaction > 0],
            weights=arr[overall_satisfaction > 0],
        ) if covered > 0 else 0.0
        avg_s3_type = np.average(
            overall_s3[overall_satisfaction > 0],
            weights=arr[overall_satisfaction > 0],
        ) if covered > 0 else 0.0
        print(f"  {elder_type}老人：覆盖 {covered:.0f}/{total:.0f} ({covered/total*100:.1f}%), "
              f"平均S={avg_s_type:.4f}, 平均S₃={avg_s3_type:.4f}")

    result_records = []
    for i, c in enumerate(comm_names):
        station = comm_to_station[c]
        if station == "无":
            result_records.append({
                "小区": c,
                "分配站点": "无",
                "总体满意度": 0.0,
                "S3满意度": 0.0,
                "距离满意度S1": 0.0,
                "响应满意度S2": 0.0,
            })
        else:
            info = stations[station]
            result_records.append({
                "小区": c,
                "分配站点": station,
                "总体满意度": round(float(overall_satisfaction[i]), 4),
                "S3满意度": round(float(overall_s3[i]), 4),
                "距离满意度S1": round(float(comm_to_s1[c]), 4),
                "响应满意度S2": round(float(info["s2"]), 4),
            })

    result_df = pd.DataFrame(result_records)
    result_df.to_csv(
        os.path.join(RESULTS_DIR, "3.2_optimal_pricing.csv"),
        index=False, encoding="utf-8-sig",
    )

    pricing_records = []
    for r in all_results:
        if r is None:
            continue
        station_name = r.get("station", "?")
        for k, s in enumerate(services):
            if s == EMERGENCY:
                continue
            base = base_prices[k]
            pricing_records.append({
                "站点": station_name,
                "服务项目": s,
                "基准价_元": base,
                "定价_元": round(r["prices"][k], 2),
                "价格倍数": round(r["prices"][k] / base, 4) if base > 0 else 0,
                "S3满意度": r["s3_k"][k],
            })

    pricing_df = pd.DataFrame(pricing_records)
    pricing_df.to_csv(
        os.path.join(RESULTS_DIR, "3.2_station_pricing.csv"),
        index=False, encoding="utf-8-sig",
    )

    profit_records = []
    for r in all_results:
        if r is None:
            continue
        station_name = r.get("station", "?")
        profit_records.append({
            "站点": station_name,
            "年营收_元": round(r["annual_revenue"]),
            "年直接支出_元": round(r["annual_direct_cost"]),
            "年补贴_元": round(r["subsidy"]),
            "年利润_元": round(r["profit"]),
            "利润率": f"{r['profit_rate']*100:.2f}%",
            "平均满意度": round(r["avg_satisfaction"], 4),
        })

    profit_df = pd.DataFrame(profit_records)
    profit_df.to_csv(
        os.path.join(RESULTS_DIR, "3.2_profit_analysis.csv"),
        index=False, encoding="utf-8-sig",
    )

    return all_results, overall_satisfaction, overall_s3


if __name__ == "__main__":
    solve_problem3()
