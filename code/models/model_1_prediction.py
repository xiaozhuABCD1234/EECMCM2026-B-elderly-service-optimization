import os
import numpy as np
import pandas as pd

from code.common import (
    RESULTS_DIR,
    PROCESSED_DIR,
    DEATH_RATE,
    NEW_ELDERLY_RATE,
    SELF_TO_SEMI,
    SEMI_TO_DISABLED,
    DAYS_PER_MONTH,
    predict_population,
    load_base_data,
)


def theoretical_monthly_demand(communities, demand, history, year=5):
    """1.2 第5年末各小区理论月需求次数（分自理、半失能、失能）"""
    item = history[year]
    S = item["S"]
    H = item["H"]
    D = item["D"]

    services = demand.index.tolist()
    elderly_types = ["自理", "半失能", "失能"]
    pop_arrays = [S, H, D]

    result_records = []
    for i, community in enumerate(communities):
        for svc in services:
            for et, pop_arr in zip(elderly_types, pop_arrays):
                d = demand.loc[svc, et]
                total = d * pop_arr[i]
                result_records.append(
                    {
                        "小区": community,
                        "老人类型": et,
                        "服务项目": svc,
                        "理论月需求次数": round(total),
                    }
                )

    return pd.DataFrame(result_records)


def constrained_monthly_demand(
    communities, population, demand, revenue, cap, history, year=5
):
    """1.3 考虑消费约束后各小区各类老人月均服务需求次数"""
    item = history[year]
    S_end = item["S"]
    H_end = item["H"]
    D_end = item["D"]

    incomes = population["人均月收入_元"].values
    services = demand.index.tolist()
    revenue_series = revenue["单次营收_元"]

    FREE_SERVICES = {"紧急救助"}

    cap_dict = dict(zip(cap["老人类型"], cap["消费上限比例"]))
    self_cap = cap_dict["自理"]
    semi_cap = cap_dict["半失能"]
    dis_cap = cap_dict["失能"]

    result_records = []

    for i, community in enumerate(communities):
        income = incomes[i]

        for elderly_type, count, limit_pct in [
            ("自理", S_end[i], self_cap),
            ("半失能", H_end[i], semi_cap),
            ("失能", D_end[i], dis_cap),
        ]:
            limit_amount = income * limit_pct

            paid_cost = 0.0
            for service in services:
                if service in FREE_SERVICES:
                    continue
                d = demand.loc[service, elderly_type]
                p = revenue_series.get(service, 0)
                paid_cost += d * p

            ratio = min(1.0, limit_amount / paid_cost) if paid_cost > 0 else 1.0

            for service in services:
                d = demand.loc[service, elderly_type]
                constrained_d = d if service in FREE_SERVICES else d * ratio
                total_val = round(constrained_d * count)
                result_records.append(
                    {
                        "小区": community,
                        "老人类型": elderly_type,
                        "服务项目": service,
                        "月均需求次数_每人": round(constrained_d, 2),
                        "月均需求次数_总计": total_val,
                    }
                )

    return pd.DataFrame(result_records)


def format_population_table(communities, history, years=None):
    if years is None:
        years = list(range(len(history)))
    records = []
    for item in history:
        y = item["year"]
        if y not in years:
            continue
        for i, community in enumerate(communities):
            total = item["S"][i] + item["H"][i] + item["D"][i]
            records.append(
                {
                    "年份": y,
                    "小区": community,
                    "自理老人": round(item["S"][i], 1),
                    "半失能老人": round(item["H"][i], 1),
                    "失能老人": round(item["D"][i], 1),
                    "老人总数": round(total, 1),
                }
            )
    return pd.DataFrame(records)


def solve_problem1():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap, _ = load_base_data()
    communities, history, S5, H5, D5 = predict_population(population, years=5)

    pop_table = format_population_table(communities, history, years=[1, 2, 3, 4, 5])
    pop_table.to_csv(
        os.path.join(RESULTS_DIR, "1.1_population_prediction.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    print("1.1 人口预测完成，保存至 data/results/1.1_population_prediction.csv")

    pivot1 = pop_table.pivot_table(
        index=["年份"],
        columns="小区",
        values=["自理老人", "半失能老人", "失能老人", "老人总数"],
    )
    print(pivot1.to_string(float_format=lambda x: f"{x:.1f}"))

    theo_demand = theoretical_monthly_demand(communities, demand, history, year=5)
    theo_demand.to_csv(
        os.path.join(RESULTS_DIR, "1.2_theoretical_demand.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    print("\n1.2 理论月需求预测完成，保存至 data/results/1.2_theoretical_demand.csv")

    pivot2 = theo_demand.pivot_table(
        index="小区", columns="服务项目", values="理论月需求次数"
    )
    print(pivot2.to_string())

    const_demand = constrained_monthly_demand(
        communities, population, demand, revenue, cap, history, year=5
    )
    const_demand.to_csv(
        os.path.join(RESULTS_DIR, "1.3_constrained_demand.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    print(
        "\n1.3 消费约束后需求预测完成，保存至 data/results/1.3_constrained_demand.csv"
    )

    pivot3 = const_demand[const_demand["老人类型"] == "自理"].pivot_table(
        index="小区", columns="服务项目", values="月均需求次数_每人"
    )
    print("--- 自理老人每人月均需求 ---")
    print(pivot3.to_string())


if __name__ == "__main__":
    solve_problem1()
