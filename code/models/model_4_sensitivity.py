import os
import copy
import numpy as np
import pandas as pd
from itertools import product

from code import common
from code.models import model_2_optimization as m2
from code.models import model_3_pricing as m3

RESULTS_DIR = common.RESULTS_DIR

SCENARIOS = [
    {
        "name": "基线",
        "new_rate": 0.07, "self_to_semi": 0.045, "semi_to_dis": 0.10,
        "budget": 120, "mgmt_mult": 1.0,
    },
    {
        "name": "人口参数变化",
        "new_rate": 0.08, "self_to_semi": 0.055, "semi_to_dis": 0.095,
        "budget": 120, "mgmt_mult": 1.0,
    },
    {
        "name": "成本+20%",
        "new_rate": 0.07, "self_to_semi": 0.045, "semi_to_dis": 0.10,
        "budget": 120, "mgmt_mult": 1.2,
    },
    {
        "name": "预算140万",
        "new_rate": 0.07, "self_to_semi": 0.045, "semi_to_dis": 0.10,
        "budget": 140, "mgmt_mult": 1.0,
    },
]


def run_q2(scenario):
    population, demand, revenue, cap, distance = common.load_base_data()
    communities_list, _, S5, H5, D5 = common.predict_population(
        population, years=5, params={
            "death_rate": 0.05,
            "new_rate": scenario["new_rate"],
            "self_to_semi": scenario["self_to_semi"],
            "semi_to_dis": scenario["semi_to_dis"],
        },
    )
    n = len(communities_list)
    communities = list(range(n))
    daily_demand = common.compute_daily_demand_total(
        population, S5, H5, D5, demand, revenue, cap,
    )

    configs = common.enumerate_feasible_configs(n, budget=scenario["budget"])
    pop_tuple = (S5, H5, D5)

    best = None
    best_result = None
    for idx, config in enumerate(configs):
        result = m2.evaluate_config(communities, config, distance, daily_demand, pop_tuple)
        if best is None or result["objective"] >= best_result["objective"]:
            best = config
            best_result = result

    profit_result = m2.compute_annual_profit(
        best, best_result["assignment"], population, S5, H5, D5,
        demand, revenue, cap, n,
        satisfaction_scores=best_result["satisfaction_scores"],
    )

    service_daily = common.compute_daily_service_demand(
        population, S5, H5, D5, demand, revenue, cap,
    )
    services = list(demand.index)

    return {
        "config_raw": best,
        "config": [(communities_list[i], common.SIZE_LABEL[s]) for i, s in best],
        "coverage": best_result["coverage"],
        "avg_satisfaction": best_result["avg_satisfaction"],
        "objective": best_result["objective"],
        "assignment": best_result["assignment"],
        "s1_values": best_result["s1_values"],
        "s2_values": best_result["s2_values"],
        "satisfaction_scores": best_result["satisfaction_scores"],
        "annual_profit": profit_result["annual_profit"],
        "annual_revenue": profit_result["annual_revenue"],
        "annual_direct_cost": profit_result["annual_direct_cost"],
        "annual_mgmt_cost": profit_result["annual_mgmt_cost"],
        "annual_depreciation": profit_result["annual_depreciation"],
        "construction_cost": profit_result["construction_cost"],
        "pop_tuple": pop_tuple,
        "daily_demand": daily_demand,
        "communities_list": communities_list,
        "service_daily": service_daily,
        "services": services,
        "n": n,
    }


def run_q3(scenario, q2_result):
    population, demand, revenue, cap, distance = common.load_base_data()
    comm_names = q2_result["communities_list"]
    n = q2_result["n"]
    assignment = q2_result["assignment"]
    comm_to_idx = {c: i for i, c in enumerate(comm_names)}
    elderly_counts = sum(q2_result["pop_tuple"])

    base_prices = revenue["单次直接支出_元"].values.astype(float)
    direct_costs = revenue["单次直接支出_元"].values.astype(float)

    rows = []
    for i, c in enumerate(comm_names):
        si = assignment[i]
        if si < 0:
            rows.append({"小区": c, "分配站点": "无", "站点规模": "无",
                         "距离满意度S1": 0.0, "响应满意度S2": 0.0})
        else:
            station_name = comm_names[si]
            size_label = None
            for idx, sz in q2_result["config_raw"]:
                if idx == si:
                    size_label = common.SIZE_LABEL[sz]
                    break
            rows.append({"小区": c, "分配站点": station_name,
                         "站点规模": size_label,
                         "距离满意度S1": q2_result["s1_values"][i],
                         "响应满意度S2": q2_result["s2_values"].get(si, 0.6)})

    q2_df = pd.DataFrame(rows)
    stations, comm_to_station, comm_to_s1 = m3.build_station_info(q2_df, comm_names)
    service_daily = q2_result["service_daily"]
    services = q2_result["services"]

    overall_satisfaction_q3 = np.zeros(n)
    overall_s3 = np.ones(n)

    results = []
    total_subsidy = 0.0
    total_profit = 0.0

    for station_name in sorted(stations.keys()):
        info = stations[station_name]
        if scenario["mgmt_mult"] != 1.0:
            info = dict(info)
            info["size"] = info["size"]

        result = m3.optimize_station(
            station_name, info,
            base_prices, direct_costs, service_daily,
            elderly_counts, comm_to_s1, comm_to_idx, services,
        )

        if result is None:
            results.append(None)
            continue

        results.append(result)
        total_subsidy += result["subsidy"]
        total_profit += result["profit"]

        for j, c in enumerate(info["assigned"]):
            c_idx = comm_to_idx[c]
            overall_satisfaction_q3[c_idx] = result["s_j"][j]
            overall_s3[c_idx] = result["s3_j"][j]

    covered = overall_satisfaction_q3 > 0
    w_avg_s = np.average(
        overall_satisfaction_q3[covered],
        weights=elderly_counts[covered],
    ) if covered.sum() > 0 else 0.0
    w_avg_s3 = np.average(
        overall_s3[covered],
        weights=elderly_counts[covered],
    ) if covered.sum() > 0 else 0.0

    return {
        "total_subsidy": total_subsidy,
        "total_profit": total_profit,
        "overall_satisfaction": overall_satisfaction_q3,
        "overall_s3": overall_s3,
        "weighted_avg_s": w_avg_s,
        "weighted_avg_s3": w_avg_s3,
    }


def run_scenario(scenario):
    name = scenario["name"]
    print(f"\n{'=' * 70}")
    print(f"场景：{name}")
    print(f"{'=' * 70}")

    original_mgmt = None
    if scenario["mgmt_mult"] != 1.0:
        original_mgmt = common.DAILY_MGMT.copy()
        for k in common.DAILY_MGMT:
            common.DAILY_MGMT[k] = int(common.DAILY_MGMT[k] * scenario["mgmt_mult"])
        print(f"  管理成本调整: x{scenario['mgmt_mult']}")
        for k in sorted(common.DAILY_MGMT):
            print(f"    {common.SIZE_LABEL[k]}: {original_mgmt[k]} → {common.DAILY_MGMT[k]} 元/日")

    try:
        print(f"  人口参数: 增长率={scenario['new_rate']}, "
              f"自理→半失能={scenario['self_to_semi']}, "
              f"半失能→失能={scenario['semi_to_dis']}")
        print(f"  预算: {scenario['budget']} 万元")

        q2_result = run_q2(scenario)

        print(f"\n  Q2 最优方案:")
        print(f"    站点: {', '.join(f'{n}({s})' for n, s in q2_result['config'])}")
        print(f"    建设成本: {q2_result['construction_cost'] / 10000:.0f} 万元")
        print(f"    覆盖率: {q2_result['coverage'] * 100:.1f}%")
        print(f"    平均满意度(Q2): {q2_result['avg_satisfaction']:.4f}")
        print(f"    年利润(Q2): {q2_result['annual_profit']:.0f} 元")

        q3_result = run_q3(scenario, q2_result)

        print(f"\n  Q3 定价结果:")
        print(f"    加权平均满意度(Q3): {q3_result['weighted_avg_s']:.4f}")
        print(f"    加权平均 S₃: {q3_result['weighted_avg_s3']:.4f}")
        print(f"    总补贴: {q3_result['total_subsidy']:.0f} 元")
        print(f"    总利润(Q3): {q3_result['total_profit']:.0f} 元")

        return {**q2_result, **q3_result,
                **{"q2_satisfaction": q2_result["avg_satisfaction"],
                   "construction_cost_wan": q2_result["construction_cost"] / 10000}}

    finally:
        if original_mgmt is not None:
            common.DAILY_MGMT.clear()
            common.DAILY_MGMT.update(original_mgmt)


def print_comparison(all_results):
    print(f"\n\n{'=' * 70}")
    print("4.2 方案对比汇总")
    print(f"{'=' * 70}")

    names = [r["name"] for r in all_results]
    header = f"{'指标':<24}"
    for n in names:
        header += f"  {n:>16}"
    print(header)
    print("-" * len(header))

    def row(label, fmt, key):
        line = f"{label:<24}"
        for r in all_results:
            val = r.get(key, r.get(key + "_q3", 0)) if key in r else r.get(key, 0)
            line += f"  {val:>16{fmt}}"
        return line

    print(row("站点配置", "s", "config_str"))
    print(row("建设成本（万元）", ".0f", "construction_cost_wan"))
    print(row("覆盖率", ".1%", "coverage"))
    print(row("Q2平均满意度", ".4f", "q2_satisfaction"))
    print(row("Q3加权平均满意度", ".4f", "weighted_avg_s"))
    print(row("Q3加权平均S₃", ".4f", "weighted_avg_s3"))
    print(row("Q3年补贴（元）", ".0f", "total_subsidy"))
    print(row("Q2年利润（元）", ".0f", "annual_profit"))
    print(row("Q3年利润（元）", ".0f", "total_profit"))


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    results = []
    for scenario in SCENARIOS:
        result = run_scenario(scenario)
        result["name"] = scenario["name"]
        config_str = ", ".join(f"{n}({s})" for n, s in result["config"])
        result["config_str"] = config_str
        results.append(result)

    print_comparison(results)

    records = []
    for r in results:
        records.append({
            "场景": r["name"],
            "站点配置": r["config_str"],
            "覆盖率": round(r["coverage"] * 100, 1),
            "Q3加权满意度": round(r["weighted_avg_s"], 4),
            "Q3平均S3": round(r["weighted_avg_s3"], 4),
            "Q2年利润_万元": round(r["annual_profit"] / 10000, 1),
            "Q3年利润_万元": round(r["total_profit"] / 10000, 1),
            "年补贴_万元": round(r["total_subsidy"] / 10000, 1),
            "建设成本_万元": round(r["construction_cost_wan"], 0),
        })
    pd.DataFrame(records).to_csv(
        os.path.join(RESULTS_DIR, "4.2_sensitivity_comparison.csv"),
        index=False, encoding="utf-8-sig",
    )

    print(f"\n\n{'=' * 70}")
    print("4.3 模型的不确定因素与应对策略")
    print(f"{'=' * 70}")
    print("""
  1. 人口结构波动风险：转移概率率和新增率基于历史数据估计，
     实际值可能偏离。应每1-2年根据最新人口数据更新预测，
     动态调整站点规模和定价策略。

  2. 建设与运营成本通胀：固定管理成本和建设成本可能随
     物价上涨。建议建立成本指数联动机制，定期（如每3年）
     重评估成本参数，必要时调整政府补贴标准。

  3. 老人消费行为变化：消费上限比例和需求频次可能随
     收入增长、健康意识变化而改变。模型假设消费约束
     为线性比例，实际行为可能非线性。应定期开展需求调查，
     校准消费参数。

  4. 竞争性养老服务的出现：社区周边可能出现其他养老服务机构，
     分流需求。可通过引入动态竞争模型来扩展当前框架。

   5. 政策突变的鲁棒性：补贴标准、利润率上限等政策参数
     可能调整。建议在方案设计中预留10-15%的弹性空间，
     以应对政策环境变化。
""")


def solve_problem4():
    main()


if __name__ == "__main__":
    main()
