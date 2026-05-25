import os
import numpy as np
import pandas as pd
from itertools import combinations

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "results")

# --- 人口参数 ---
DEATH_RATE = 0.05
NEW_ELDERLY_RATE = 0.07
SELF_TO_SEMI = 0.045
SEMI_TO_DISABLED = 0.10

# --- 站点参数 ---
STATION_COST = {1: 18, 2: 32, 3: 45}
DAILY_CAP = {1: 1000, 2: 2000, 3: 3000}
DAILY_MGMT = {1: 2000, 2: 3200, 3: 4400}
SIZE_LABEL = {1: "小型", 2: "中型", 3: "大型"}
BUDGET = 120
MAX_DIST = 1000
DAYS_PER_YEAR = 365
DAYS_PER_MONTH = 30

# --- 补贴参数 ---
SUBSIDY_PER_VISIT = 2
SUBSIDY_DAILY_CAP = {1: 1000, 2: 1800, 3: 2600}
MAX_PROFIT_RATE = 0.08
MIN_PROFIT_RATE = 0.0


W1 = 0.2
W2 = 0.3
W3 = 0.5


def s1_distance(d):
    if d <= 300:
        return 1.00
    if d <= 500:
        return 0.90
    if d <= 650:
        return 0.75
    if d <= MAX_DIST:
        return 0.60
    return 0.0


def s2_response(ratio):
    if ratio <= 0.60:
        return 1.00
    if ratio <= 0.75:
        return 0.93
    if ratio <= 0.85:
        return 0.85
    if ratio <= 0.95:
        return 0.72
    if ratio <= 1.00:
        return 0.60
    return 0.0


def s3_price(price_ratio):
    if price_ratio <= 1.00:
        return 1.00
    if price_ratio <= 1.10:
        return 0.90
    if price_ratio <= 1.20:
        return 0.75
    return 0.60


def overall_satisfaction(s1, s2, s3):
    s = W1 * s1 + W2 * s2 + W3 * s3
    return max(0.6, min(1.0, s))


def load_base_data():
    population = pd.read_csv(os.path.join(PROCESSED_DIR, "population.csv"), index_col=0)
    demand = pd.read_csv(os.path.join(PROCESSED_DIR, "service_demand_per_capita.csv"), index_col=0)
    revenue = pd.read_csv(os.path.join(PROCESSED_DIR, "service_revenue_cost.csv"), index_col=0)
    cap = pd.read_csv(os.path.join(PROCESSED_DIR, "consumption_cap.csv"))
    distance = pd.read_csv(os.path.join(PROCESSED_DIR, "distance_matrix.csv"), index_col=0)
    return population, demand, revenue, cap, distance


def predict_population(population, years=5, params=None):
    """
    统一人口递推预测（队列要素法，Cohort-Component Method）。

    时序（按年度离散模型）：
      1. 死亡率作用于现有老人（S, H, D）
      2. 健康状态转移（自理→半失能、半失能→失能）
      3. 新进老人（刚满60岁）加入自理状态

    新增老人不承受当年度死亡率和转移率的人口学依据：
      队列要素法中，第 t+1 年初的 x 岁人口由第 t 年初的 x-1 岁人口乘以
      存活率(age=x-1) 得到（Shryock & Siegel, 1973, Ch.18）。
      存活率 = 1 - q_{x-1}，即使用 59 岁的死亡率而非 60+ 的综合死亡率。
      换言之，新进老人在 59→60 岁的存活过程中已经历了死亡筛选，
      不应再被当年度 60+ 的死亡率削减——这相当于重复计死。

      Lexis 图视角（Preston, Heuveline & Guillot, 2001, Ch.6）：
      一年内满 60 岁的人上半年暴露于 q₅₉，下半年暴露于 q₆₀。
      标准离散队列模型简化为用起点年龄死亡率 q₅₉ 覆盖全年，
      因此新进人口（已通过 q₅₉ 筛选）进入队列后不再被当年死亡率削减。

      同理，转移概率 p1, p2 为基础年全体 60+ 的平均值，
      新进 60 岁老人的实际转移率低于该均值，不在第一年施加是保守且标准的做法。

    引用：
      - Shryock & Siegel (1973). The Methods and Materials of Demography, Ch.18.
      - Preston, Heuveline & Guillot (2001). Demography: Measuring and
        Modeling Population Processes, Ch.6 (The Lexis Diagram).
      - 王广州 (2018). 人口预测方法与应用.
      - Eurostat (2025). EUROPOP2025 Methodology.
    """
    p = params or {}
    death_rate = p.get("death_rate", DEATH_RATE)
    new_rate = p.get("new_rate", NEW_ELDERLY_RATE)
    p_self_semi = p.get("self_to_semi", SELF_TO_SEMI)
    p_semi_dis = p.get("semi_to_dis", SEMI_TO_DISABLED)

    communities = population.index.tolist()
    n = len(communities)

    S = population["自理老人"].values.astype(float)
    H = population["半失能老人"].values.astype(float)
    D = population["失能老人"].values.astype(float)

    history = [{"year": 0, "S": S.copy(), "H": H.copy(), "D": D.copy()}]

    for t in range(1, years + 1):
        # Step 1: 死亡率作用于现有老人
        S_surv = S * (1 - death_rate)
        H_surv = H * (1 - death_rate)
        D_surv = D * (1 - death_rate)

        # Step 2: 健康状态转移（失能不能恢复）
        S_trans = S_surv * (1 - p_self_semi)
        H_trans = S_surv * p_self_semi + H_surv * (1 - p_semi_dis)
        D_trans = H_surv * p_semi_dis + D_surv

        # Step 3: 新进老人（刚满60岁）加入自理状态
        #         毛流入 = new_rate × 年初总老年人口
        #         不作死亡或转移削减（见 docstring 依据）
        new_elderly = new_rate * (S + H + D)

        S_next = S_trans + new_elderly
        H_next = H_trans
        D_next = D_trans

        S, H, D = S_next, H_next, D_next
        history.append({"year": t, "S": S.copy(), "H": H.copy(), "D": D.copy()})

    end_item = history[years]
    return communities, history, end_item["S"], end_item["H"], end_item["D"]


def compute_daily_demand_total(population, S, H, D, demand, revenue, cap):
    """
    计算各小区每日服务总需求量（人次/日），已考虑收入消费约束。
    返回: (n,) ndarray
    """
    communities = population.index.tolist()
    n = len(communities)
    incomes = population["人均月收入_元"].values
    services = demand.index.tolist()
    revenue_series = revenue["单次营收_元"]

    cap_dict = dict(zip(cap["老人类型"], cap["消费上限比例"]))
    self_cap = cap_dict["自理"]
    semi_cap = cap_dict["半失能"]
    dis_cap = cap_dict["失能"]

    daily_per_community = np.zeros(n)
    FREE_SERVICES = {"紧急救助"}

    for i in range(n):
        income = incomes[i]
        for elderly_type, count, limit_pct in [
            ("自理", S[i], self_cap),
            ("半失能", H[i], semi_cap),
            ("失能", D[i], dis_cap),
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
                daily_per_community[i] += constrained_d * count

    return daily_per_community / DAYS_PER_MONTH


def enumerate_feasible_configs(n_communities, budget=BUDGET):
    """在预算约束下枚举所有可行的(站点位置, 规模)组合"""
    all_configs = []
    for n_small in range(0, 7):
        for n_medium in range(0, 4):
            for n_large in range(0, 3):
                total_cost = n_small * STATION_COST[1] + n_medium * STATION_COST[2] + n_large * STATION_COST[3]
                if total_cost > budget:
                    continue
                if n_small + n_medium + n_large == 0:
                    all_configs.append([])
                    continue
                if n_small + n_medium + n_large > n_communities:
                    continue

                for small_combs in combinations(range(n_communities), n_small):
                    small_set = set(small_combs)
                    remaining = [i for i in range(n_communities) if i not in small_set]
                    for med_combs in combinations(remaining, n_medium):
                        med_set = set(med_combs)
                        remaining2 = [i for i in remaining if i not in med_set]
                        for large_combs in combinations(remaining2, n_large):
                            config = []
                            for idx in small_combs:
                                config.append((idx, 1))
                            for idx in med_combs:
                                config.append((idx, 2))
                            for idx in large_combs:
                                config.append((idx, 3))
                            all_configs.append(config)

    return all_configs


def compute_daily_service_demand(population, S, H, D, demand, revenue, cap):
    """
    计算各小区 × 各服务的每日需求量矩阵（人次/日），已考虑收入消费约束。
    返回: (n_communities, n_services) ndarray
    """
    communities = population.index.tolist()
    n = len(communities)
    incomes = population["人均月收入_元"].values
    services = demand.index.tolist()
    revenue_series = revenue["单次营收_元"]

    cap_dict = dict(zip(cap["老人类型"], cap["消费上限比例"]))
    self_cap = cap_dict["自理"]
    semi_cap = cap_dict["半失能"]
    dis_cap = cap_dict["失能"]

    daily_demand = np.zeros((n, len(services)))
    FREE_SERVICES = {"紧急救助"}

    for i in range(n):
        income = incomes[i]
        for elderly_type, count, limit_pct in [
            ("自理", S[i], self_cap),
            ("半失能", H[i], semi_cap),
            ("失能", D[i], dis_cap),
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

            for j, service in enumerate(services):
                d = demand.loc[service, elderly_type]
                constrained_d = d if service in FREE_SERVICES else d * ratio
                daily_demand[i, j] += constrained_d * count

    return daily_demand / DAYS_PER_MONTH
