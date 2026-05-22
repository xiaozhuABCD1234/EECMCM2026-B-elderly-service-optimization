import os
import numpy as np
import pandas as pd

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "processed")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "results")

DEATH_RATE = 0.05
NEW_ELDERLY_RATE = 0.07
SELF_TO_SEMI = 0.045
SEMI_TO_DISABLED = 0.10


def load_data():
    population = pd.read_csv(os.path.join(PROCESSED_DIR, "population.csv"), index_col=0)
    demand = pd.read_csv(os.path.join(PROCESSED_DIR, "service_demand_per_capita.csv"), index_col=0)
    revenue = pd.read_csv(os.path.join(PROCESSED_DIR, "service_revenue_cost.csv"), index_col=0)
    cap = pd.read_csv(os.path.join(PROCESSED_DIR, "consumption_cap.csv"))
    return population, demand, revenue, cap


def predict_population(population, years=5):
    """1.1 递推预测未来5年每个小区各类老人数量"""
    communities = population.index.tolist()
    n = len(communities)

    S = population["自理老人"].values.astype(float)
    H = population["半失能老人"].values.astype(float)
    D = population["失能老人"].values.astype(float)

    history = [{"year": 0, "S": S.copy(), "H": H.copy(), "D": D.copy()}]

    for t in range(1, years + 1):
        T = S + H + D
        new_elderly = NEW_ELDERLY_RATE * T
        S_raw = S + new_elderly
        H_raw = H
        D_raw = D

        S_surv = S_raw * (1 - DEATH_RATE)
        H_surv = H_raw * (1 - DEATH_RATE)
        D_surv = D_raw * (1 - DEATH_RATE)

        S_next = S_surv * (1 - SELF_TO_SEMI)
        H_next = S_surv * SELF_TO_SEMI + H_surv * (1 - SEMI_TO_DISABLED)
        D_next = H_surv * SEMI_TO_DISABLED + D_surv

        S, H, D = S_next, H_next, D_next
        history.append({"year": t, "S": S.copy(), "H": H.copy(), "D": D.copy()})

    return communities, history


def format_population_table(communities, history, years=None):
    """将预测结果格式化为DataFrame"""
    if years is None:
        years = list(range(len(history)))
    records = []
    for item in history:
        y = item["year"]
        if y not in years:
            continue
        for i, community in enumerate(communities):
            total = item["S"][i] + item["H"][i] + item["D"][i]
            records.append({
                "年份": y,
                "小区": community,
                "自理老人": round(item["S"][i]),
                "半失能老人": round(item["H"][i]),
                "失能老人": round(item["D"][i]),
                "老人总数": round(total),
            })
    return pd.DataFrame(records)


def theoretical_monthly_demand(communities, demand, history, year=5):
    """1.2 第5年末各小区理论月需求次数"""
    item = history[year]
    S = item["S"]
    H = item["H"]
    D = item["D"]

    services = demand.index.tolist()
    result_records = []

    for i, community in enumerate(communities):
        for service in services:
            total = (
                S[i] * demand.loc[service, "自理"]
                + H[i] * demand.loc[service, "半失能"]
                + D[i] * demand.loc[service, "失能"]
            )
            result_records.append({
                "小区": community,
                "服务项目": service,
                "理论月需求次数": round(total),
            })

    return pd.DataFrame(result_records)


def constrained_monthly_demand(communities, population, demand, revenue, cap, history, year=5):
    """1.3 考虑消费约束后各小区各类老人月均服务需求次数"""
    item = history[year]
    S_end = item["S"]
    H_end = item["H"]
    D_end = item["D"]

    incomes = population["人均月收入_元"].values
    services = demand.index.tolist()
    revenue_series = revenue["单次营收_元"]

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

            theoretical_costs = []
            for service in services:
                d = demand.loc[service, elderly_type]
                p = revenue_series.get(service, 0)
                theoretical_costs.append(d * p)
            total_cost = sum(theoretical_costs)

            if total_cost > limit_amount:
                ratio = limit_amount / total_cost
            else:
                ratio = 1.0

            for j, service in enumerate(services):
                d = demand.loc[service, elderly_type]
                constrained_d = round(d * ratio) if ratio < 1.0 else d
                result_records.append({
                    "小区": community,
                    "老人类型": elderly_type,
                    "服务项目": service,
                    "月均需求次数_每人": constrained_d,
                    "月均需求次数_总计": round(constrained_d * count),
                })

    return pd.DataFrame(result_records)


def solve_problem1():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    population, demand, revenue, cap = load_data()
    communities, history = predict_population(population, years=5)

    pop_table = format_population_table(communities, history, years=[1, 2, 3, 4, 5])
    pop_table.to_csv(os.path.join(RESULTS_DIR, "1.1_population_prediction.csv"), index=False, encoding="utf-8-sig")
    print("1.1 人口预测完成，保存至 data/results/1.1_population_prediction.csv")

    pivot1 = pop_table.pivot_table(
        index=["年份"], columns="小区",
        values=["自理老人", "半失能老人", "失能老人", "老人总数"],
    )
    print(pivot1.to_string(float_format=lambda x: f"{x:.0f}"))

    theo_demand = theoretical_monthly_demand(communities, demand, history, year=5)
    theo_demand.to_csv(os.path.join(RESULTS_DIR, "1.2_theoretical_demand.csv"), index=False, encoding="utf-8-sig")
    print("\n1.2 理论月需求预测完成，保存至 data/results/1.2_theoretical_demand.csv")

    pivot2 = theo_demand.pivot_table(index="小区", columns="服务项目", values="理论月需求次数")
    print(pivot2.to_string())

    const_demand = constrained_monthly_demand(communities, population, demand, revenue, cap, history, year=5)
    const_demand.to_csv(os.path.join(RESULTS_DIR, "1.3_constrained_demand.csv"), index=False, encoding="utf-8-sig")
    print("\n1.3 消费约束后需求预测完成，保存至 data/results/1.3_constrained_demand.csv")

    pivot3 = const_demand[const_demand["老人类型"] == "自理"].pivot_table(
        index="小区", columns="服务项目", values="月均需求次数_每人"
    )
    print("--- 自理老人每人月均需求 ---")
    print(pivot3.to_string())


if __name__ == "__main__":
    solve_problem1()
