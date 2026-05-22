import os
import pandas as pd
import numpy as np

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "processed")


def read_attachment1():
    """附件1：小区基础数据"""
    filepath = os.path.join(RAW_DIR, "附件1：小区基础数据.xlsx")

    population = pd.read_excel(filepath, sheet_name="人口与老人结构", header=None, skiprows=2)
    population = population.iloc[:, :7]
    population.columns = ["小区编号", "总人口", "60+老人数", "自理老人", "半失能老人", "失能老人", "人均月收入_元"]
    population["小区编号"] = population["小区编号"].str.strip()
    population = population.set_index("小区编号")

    transfers = pd.read_excel(filepath, sheet_name="转移概率", header=None, skiprows=2)
    transfers = transfers.iloc[:, :2]
    transfers.columns = ["转移类型", "年度转移概率"]
    transfers["转移类型"] = transfers["转移类型"].str.strip()
    transfer_dict = dict(zip(transfers["转移类型"], transfers["年度转移概率"]))

    return population, transfer_dict


def read_attachment2():
    """附件2：服务需求数据"""
    filepath = os.path.join(RAW_DIR, "附件2：服务需求数据.xlsx")

    demand = pd.read_excel(filepath, sheet_name="每位老人月均服务需求次数", header=None, skiprows=2)
    demand = demand.iloc[:, :4]
    demand.columns = ["服务项目", "自理", "半失能", "失能"]
    demand["服务项目"] = demand["服务项目"].str.strip()
    demand = demand.set_index("服务项目")

    revenue = pd.read_excel(filepath, sheet_name="服务营收及支出", header=None, skiprows=2)
    revenue = revenue.iloc[:, :3]
    revenue.columns = ["服务项目", "单次营收_元", "单次直接支出_元"]
    revenue["服务项目"] = revenue["服务项目"].str.strip()
    revenue["单次营收_元"] = pd.to_numeric(revenue["单次营收_元"], errors="coerce").fillna(0)
    revenue["单次直接支出_元"] = pd.to_numeric(revenue["单次直接支出_元"], errors="coerce").fillna(0)
    revenue = revenue.set_index("服务项目")

    cap = pd.read_excel(filepath, sheet_name="月服务消费上限", header=None, skiprows=1, nrows=3)
    cap = cap.iloc[:, :2]
    cap.columns = ["老人类型", "消费上限比例"]
    cap["消费上限比例"] = cap["消费上限比例"].str.extract(r"(\d+)")[0].astype(float) / 100
    cap["老人类型"] = cap["老人类型"].str.replace("老人", "").str.strip()

    return demand, revenue, cap


def read_attachment3():
    """附件3：服务站建设与运营成本"""
    filepath = os.path.join(RAW_DIR, "附件3：服务站建设与运营成本.xlsx")
    cost = pd.read_excel(filepath, sheet_name="服务站建设与运营成本", header=None, skiprows=2, nrows=3)
    cost = cost.iloc[:, :4]
    cost.columns = ["站点规模", "一次性建设成本_万元", "日均固定管理成本_元", "日最大服务人次"]
    cost["站点规模"] = cost["站点规模"].str.strip()
    cost = cost.set_index("站点规模")
    return cost


def read_attachment4():
    """附件4：小区间距离矩阵"""
    filepath = os.path.join(RAW_DIR, "附件4：小区间距离矩阵.xlsx")
    raw = pd.read_excel(filepath, sheet_name="小区间距离矩阵", header=None)
    communities = raw.iloc[1, 1:].tolist()
    dist = raw.iloc[2:12, 1:11]
    dist.index = communities
    dist.columns = communities
    dist = dist.astype(float).astype(int)
    return dist


def read_attachment5():
    """附件5：满意度评分规则"""
    s1_rules = [
        ("<=300m", 300, 1.00),
        ("300-500m", 500, 0.90),
        ("500-650m", 650, 0.75),
        ("650-1000m", 1000, 0.60),
    ]
    s2_rules = [
        ("<=0.60", 0.60, 1.00),
        ("0.60-0.75", 0.75, 0.93),
        ("0.75-0.85", 0.85, 0.85),
        ("0.85-0.95", 0.95, 0.72),
        ("0.95-1.00", 1.00, 0.60),
    ]
    s3_rules = [
        ("平价 <=基准价", 1.00, 1.00),
        ("微溢价 <=10%", 1.10, 0.90),
        ("中溢价 10%-20%", 1.20, 0.75),
        ("高溢价 >20%", float("inf"), 0.60),
    ]
    return {"S1": s1_rules, "S2": s2_rules, "S3": s3_rules}


def clean_and_save():
    """读取所有附件并保存清洗后的数据"""
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    population, transfer_dict = read_attachment1()
    demand, revenue, cap = read_attachment2()
    cost = read_attachment3()
    distance = read_attachment4()
    satisfaction_rules = read_attachment5()

    population.to_csv(os.path.join(PROCESSED_DIR, "population.csv"), encoding="utf-8-sig")
    pd.Series(transfer_dict, name="年度转移概率").to_csv(
        os.path.join(PROCESSED_DIR, "transfer_probs.csv"), encoding="utf-8-sig"
    )
    demand.to_csv(os.path.join(PROCESSED_DIR, "service_demand_per_capita.csv"), encoding="utf-8-sig")
    revenue.to_csv(os.path.join(PROCESSED_DIR, "service_revenue_cost.csv"), encoding="utf-8-sig")
    cap.to_csv(os.path.join(PROCESSED_DIR, "consumption_cap.csv"), encoding="utf-8-sig", index=False)
    cost.to_csv(os.path.join(PROCESSED_DIR, "station_cost.csv"), encoding="utf-8-sig")
    distance.to_csv(os.path.join(PROCESSED_DIR, "distance_matrix.csv"), encoding="utf-8-sig")

    print("Data cleaning complete. All files saved to data/processed/")
    return population, transfer_dict, demand, revenue, cap, cost, distance, satisfaction_rules


if __name__ == "__main__":
    clean_and_save()
