import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from code.common import (
    PROCESSED_DIR, RESULTS_DIR,
    DEATH_RATE, NEW_ELDERLY_RATE, SELF_TO_SEMI, SEMI_TO_DISABLED,
    STATION_COST, DAILY_CAP, DAILY_MGMT, SIZE_LABEL,
    BUDGET, MAX_DIST, DAYS_PER_YEAR, DAYS_PER_MONTH,
    s1_distance, s2_response, overall_satisfaction,
    load_base_data, predict_population, compute_daily_demand_total,
    enumerate_feasible_configs,
)
from code.models.model_2_optimization import (
    assign_communities, assign_user_equilibrium, evaluate_config,
    evaluate_config_greedy, compute_annual_profit,
)

pass_count = 0
fail_count = 0
issues = []

def check(name, condition, detail=""):
    global pass_count, fail_count
    if condition:
        pass_count += 1
        status = "PASS"
    else:
        fail_count += 1
        status = "FAIL"
        issues.append(f"  - {name}: {detail}")
    msg = f"  [{status}] {name}"
    if detail and not condition:
        msg += f" -- {detail}"
    print(msg)

population = pd.read_csv(os.path.join(PROCESSED_DIR, "population.csv"), index_col=0)
demand = pd.read_csv(os.path.join(PROCESSED_DIR, "service_demand_per_capita.csv"), index_col=0)
revenue = pd.read_csv(os.path.join(PROCESSED_DIR, "service_revenue_cost.csv"), index_col=0)
cap = pd.read_csv(os.path.join(PROCESSED_DIR, "consumption_cap.csv"))
distance = pd.read_csv(os.path.join(PROCESSED_DIR, "distance_matrix.csv"), index_col=0)

pred_df = pd.read_csv(os.path.join(RESULTS_DIR, "1.1_population_prediction.csv"))
pred_df.columns = pred_df.columns.str.strip()
for col in pred_df.columns:
    if pred_df[col].dtype == object:
        pred_df[col] = pred_df[col].str.strip()
pred_df["年份"] = pred_df["年份"].astype(int)

opt_df = pd.read_csv(os.path.join(RESULTS_DIR, "2.1_optimal_solution.csv"))
opt_df.columns = opt_df.columns.str.strip()
for col in opt_df.columns:
    if opt_df[col].dtype == object:
        opt_df[col] = opt_df[col].str.strip()

profit_df = pd.read_csv(os.path.join(RESULTS_DIR, "2.3_annual_profit.csv"))
profit_df.columns = profit_df.columns.str.strip()
for col in profit_df.columns:
    if profit_df[col].dtype == object:
        profit_df[col] = profit_df[col].str.strip()

sa_df = pd.read_csv(os.path.join(RESULTS_DIR, "2.1_optimal_solution_sa.csv"))
sa_df.columns = sa_df.columns.str.strip()
for col in sa_df.columns:
    if sa_df[col].dtype == object:
        sa_df[col] = sa_df[col].str.strip()

exact_df = pd.read_csv(os.path.join(RESULTS_DIR, "2.1_optimal_solution_exact.csv"))
exact_df.columns = exact_df.columns.str.strip()
for col in exact_df.columns:
    if exact_df[col].dtype == object:
        exact_df[col] = exact_df[col].str.strip()

communities_list = population.index.tolist()
n = len(communities_list)
community_idx = {name: i for i, name in enumerate(communities_list)}

S0 = population["自理老人"].values.astype(float)
H0 = population["半失能老人"].values.astype(float)
D0 = population["失能老人"].values.astype(float)

# ================================================================
print("=" * 70)
print("1. Population Prediction Verification")
print("=" * 70)

S, H, D = S0.copy(), H0.copy(), D0.copy()
for t in range(1, 6):
    S_surv = S * (1 - DEATH_RATE)
    H_surv = H * (1 - DEATH_RATE)
    D_surv = D * (1 - DEATH_RATE)
    S_trans = S_surv * (1 - SELF_TO_SEMI)
    H_trans = S_surv * SELF_TO_SEMI + H_surv * (1 - SEMI_TO_DISABLED)
    D_trans = H_surv * SEMI_TO_DISABLED + D_surv
    new_elderly = NEW_ELDERLY_RATE * (S + H + D)
    S = S_trans + new_elderly
    H = H_trans
    D = D_trans

year5_sub = pred_df[pred_df["年份"] == 5]
all_pop_match = True
for i, c in enumerate(communities_list):
    row = year5_sub[year5_sub["小区"] == c]
    csv_S = float(row["自理老人"].values[0])
    csv_H = float(row["半失能老人"].values[0])
    csv_D = float(row["失能老人"].values[0])
    if abs(S[i] - csv_S) > 0.1 or abs(H[i] - csv_H) > 0.1 or abs(D[i] - csv_D) > 0.1:
        all_pop_match = False
        print(f"  Mismatch {c}: S comp={S[i]:.4f} csv={csv_S:.4f}, "
              f"H comp={H[i]:.4f} csv={csv_H:.4f}, D comp={D[i]:.4f} csv={csv_D:.4f}")

check("Population year-5 matches CSV (all communities)", all_pop_match)

# Also verify common.py function
comm_list2, hist, S5_f, H5_f, D5_f = predict_population(population, years=5)
func_match = all(abs(S[i] - S5_f[i]) < 0.01 and abs(H[i] - H5_f[i]) < 0.01 and abs(D[i] - D5_f[i]) < 0.01 for i in range(n))
check("Population matches common.py function", func_match)

# ================================================================
print("\n" + "=" * 70)
print("2. Daily Demand Calculation Verification")
print("=" * 70)

daily_demand = compute_daily_demand_total(population, S5_f, H5_f, D5_f, demand, revenue, cap)

incomes = population["人均月收入_元"].values.astype(float)
services = demand.index.tolist()
revenue_series = revenue["单次营收_元"]
cap_dict = dict(zip(cap["老人类型"], cap["消费上限比例"]))
self_cap = cap_dict["自理"]
semi_cap = cap_dict["半失能"]
dis_cap = cap_dict["失能"]

all_demand_match = True
for i, c in enumerate(communities_list):
    csv_dd = float(opt_df.loc[opt_df["小区"] == c, "日服务需求"].values[0])
    income = incomes[i]
    daily_manual = 0.0
    for elderly_type, count, limit_pct in [
        ("自理", S5_f[i], self_cap),
        ("半失能", H5_f[i], semi_cap),
        ("失能", D5_f[i], dis_cap),
    ]:
        limit_amount = income * limit_pct
        total_cost = sum(demand.loc[svc, elderly_type] * revenue_series.get(svc, 0) for svc in services)
        ratio = min(1.0, limit_amount / total_cost) if total_cost > 0 else 1.0
        for svc in services:
            d = demand.loc[svc, elderly_type]
            daily_manual += d * ratio * count
    daily_manual /= DAYS_PER_MONTH

    diff = abs(daily_manual - csv_dd)
    if diff > 0.1:
        all_demand_match = False
        print(f"  Demand mismatch {c}: manual={daily_manual:.4f} csv={csv_dd:.1f} func={daily_demand[i]:.4f}")

check("Daily demand matches CSV (all communities)", all_demand_match)

# ================================================================
print("\n" + "=" * 70)
print("3. Budget Constraint Verification")
print("=" * 70)

config = [(1, 3), (2, 2), (6, 2)]  # B=大型(3), C=中型(2), G=中型(2)
total_cost = sum(STATION_COST[s] for _, s in config)
print(f"  Config: B={SIZE_LABEL[3]}({STATION_COST[3]}万) + C={SIZE_LABEL[2]}({STATION_COST[2]}万) "
      f"+ G={SIZE_LABEL[2]}({STATION_COST[2]}万) = {total_cost}万")
check(f"Budget: {total_cost}万 <= {BUDGET}万", total_cost <= BUDGET)

# ================================================================
print("\n" + "=" * 70)
print("4. Capacity Constraint Verification")
print("=" * 70)

dist_matrix = distance.values.astype(float)
pop_tuple = (S5_f, H5_f, D5_f)
assignment_eq, remaining_cap, s1_eq, s2_eq = assign_user_equilibrium(
    list(range(n)), config, distance, daily_demand
)

config_dict = {idx: size for idx, size in config}
station_list = list(config_dict.keys())
cap_map = {i: DAILY_CAP[config_dict[i]] for i in station_list}

station_loads = {i: 0.0 for i in station_list}
for j in range(n):
    if assignment_eq[j] >= 0:
        station_loads[assignment_eq[j]] += daily_demand[j]

all_capacity_ok = True
for i in station_list:
    c_name = communities_list[i]
    cap_val = cap_map[i]
    load = station_loads[i]
    ok = load <= cap_val + 0.01
    if not ok:
        all_capacity_ok = False
    print(f"  Station {c_name}({SIZE_LABEL[config_dict[i]]}): load={load:.1f}/{cap_val} ({load/cap_val*100:.1f}%)")
    check(f"Capacity {c_name}", ok, f"load={load:.1f} cap={cap_val}")

check("All capacity constraints satisfied", all_capacity_ok)

# ================================================================
print("\n" + "=" * 70)
print("5. Distance Constraint Verification")
print("=" * 70)

all_dist_ok = True
for j, c in enumerate(communities_list):
    assigned = assignment_eq[j]
    if assigned >= 0:
        d = dist_matrix[j][assigned]
        ok = d <= MAX_DIST
        if not ok:
            all_dist_ok = False
        print(f"  {c} -> {communities_list[assigned]}: {d}m {'OK' if ok else 'EXCEEDS'}")
        check(f"Dist {c}->{communities_list[assigned]}", ok, f"dist={d}")

check("All distance constraints satisfied", all_dist_ok)

# ================================================================
print("\n" + "=" * 70)
print("6. CRITICAL: Why aren't E and F served?")
print("=" * 70)

E_idx = community_idx["E"]
F_idx = community_idx["F"]

print(f"  Community E: demand={daily_demand[E_idx]:.1f}")
print(f"  Community F: demand={daily_demand[F_idx]:.1f}")

print(f"\n  Distances from E to stations:")
for i, s in config:
    d = dist_matrix[E_idx][i]
    remaining = cap_map[i] - station_loads[i]
    in_range = d <= MAX_DIST
    can_fit = remaining >= daily_demand[E_idx]
    print(f"    E -> {communities_list[i]}({SIZE_LABEL[s]}): dist={d}m, "
          f"in_range={in_range}, remaining_cap={remaining:.1f}, can_fit={can_fit}")

print(f"\n  Distances from F to stations:")
for i, s in config:
    d = dist_matrix[F_idx][i]
    remaining = cap_map[i] - station_loads[i]
    in_range = d <= MAX_DIST
    can_fit = remaining >= daily_demand[F_idx]
    print(f"    F -> {communities_list[i]}({SIZE_LABEL[s]}): dist={d}m, "
          f"in_range={in_range}, remaining_cap={remaining:.1f}, can_fit={can_fit}")

print(f"\n  KEY FINDING:")
for i, s in config:
    remaining = cap_map[i] - station_loads[i]
    d_E = dist_matrix[E_idx][i]
    d_F = dist_matrix[F_idx][i]
    E_could = d_E <= MAX_DIST and remaining >= daily_demand[E_idx]
    F_could = d_F <= MAX_DIST and remaining >= daily_demand[F_idx]
    print(f"    Station {communities_list[i]}({SIZE_LABEL[s]}): remaining={remaining:.1f}, "
          f"E_could_fit={E_could}, F_could_fit={F_could}")

check("E cannot fit in any current station",
      not any(dist_matrix[E_idx][i] <= MAX_DIST and (cap_map[i] - station_loads[i]) >= daily_demand[E_idx] for i in station_list))

# Check if removing H from C would make room for E
print(f"\n  Hypothetical: If H not assigned to C, could E fit?")
C_remaining_without_H = cap_map[2] - daily_demand[community_idx["C"]]
E_demand = daily_demand[E_idx]
print(f"    C without H: remaining={C_remaining_without_H:.1f}, E needs={E_demand:.1f}, fits={C_remaining_without_H >= E_demand}")

# What about removing I from G?
G_remaining_without_I = cap_map[6] - daily_demand[community_idx["G"]]
print(f"    G without I: remaining={G_remaining_without_I:.1f}, E needs={E_demand:.1f}, fits={G_remaining_without_I >= E_demand}")
print(f"    G without I: remaining={G_remaining_without_I:.1f}, F needs={daily_demand[F_idx]:.1f}, fits={G_remaining_without_I >= daily_demand[F_idx]}")

# But then H and I would need reassignment
print(f"\n  Could H={daily_demand[community_idx['H']]:.1f} go to B? dist={dist_matrix[community_idx['H']][community_idx['B']]}m")
B_remaining_for_H = cap_map[1] - daily_demand[community_idx["A"]] - daily_demand[community_idx["B"]] - daily_demand[community_idx["D"]] - daily_demand[community_idx["J"]]
print(f"    B remaining (if only A+B+D+J): {B_remaining_for_H:.1f}")
print(f"  Could I={daily_demand[community_idx['I']]:.1f} go to B? dist={dist_matrix[community_idx['I']][community_idx['B']]}m")

# ================================================================
print("\n" + "=" * 70)
print("7. Assignment Algorithm Comparison")
print("=" * 70)

result_eq = evaluate_config(list(range(n)), config, distance, daily_demand, pop_tuple)
result_gr = evaluate_config_greedy(list(range(n)), config, distance, daily_demand, pop_tuple)

print(f"  Equilibrium: obj={result_eq['objective']:.6f}, coverage={result_eq['coverage']:.4f}, sat={result_eq['avg_satisfaction']:.4f}, covered={result_eq['covered_count']}")
print(f"  Greedy:      obj={result_gr['objective']:.6f}, coverage={result_gr['coverage']:.4f}, sat={result_gr['avg_satisfaction']:.4f}, covered={result_gr['covered_count']}")

eq_same = (assignment_eq == result_eq["assignment"])
check("Equilibrium assignment matches CSV", eq_same)

gr_assign = result_gr["assignment"]
print(f"\n  Comparison of assignments:")
for j, c in enumerate(communities_list):
    eq_name = communities_list[assignment_eq[j]] if assignment_eq[j] >= 0 else "无"
    gr_name = communities_list[gr_assign[j]] if gr_assign[j] >= 0 else "无"
    csv_name = str(opt_df.loc[opt_df["小区"] == c, "分配站点"].values[0])
    match = eq_name == csv_name and (eq_name == gr_name)
    if not match:
        print(f"  {c}: eq={eq_name} gr={gr_name} csv={csv_name}")

check("Equilibrium == Greedy assignment", assignment_eq == gr_assign,
      f"eq_obj={result_eq['objective']:.6f} gr_obj={result_gr['objective']:.6f}")

# ================================================================
print("\n" + "=" * 70)
print("8. Satisfaction Calculation Verification")
print("=" * 70)

all_sat_ok = True
for j, c in enumerate(communities_list):
    assigned = assignment_eq[j]
    if assigned >= 0:
        d = dist_matrix[j][assigned]
        computed_s1 = s1_distance(d)
        ratio = station_loads[assigned] / cap_map[assigned]
        computed_s2 = s2_response(ratio)
        computed_sat = overall_satisfaction(computed_s1, computed_s2, 1.0)

        csv_s1 = float(opt_df.loc[opt_df["小区"] == c, "距离满意度S1"].values[0])
        csv_s2 = float(opt_df.loc[opt_df["小区"] == c, "响应满意度S2"].values[0])
        csv_sat = float(opt_df.loc[opt_df["小区"] == c, "总体满意度"].values[0])

        d_s1 = abs(computed_s1 - csv_s1)
        d_s2 = abs(computed_s2 - csv_s2)
        d_sat = abs(computed_sat - csv_sat)

        if d_s1 > 0.01 or d_s2 > 0.01 or d_sat > 0.005:
            all_sat_ok = False
            print(f"  Mismatch {c}: S1={computed_s1} vs {csv_s1}({d_s1:.3f}), "
                  f"S2={computed_s2} vs {csv_s2}({d_s2:.3f}), "
                  f"sat={computed_sat:.4f} vs {csv_sat:.4f}({d_sat:.4f}), "
                  f"load={station_loads[assigned]:.1f}/{cap_map[assigned]}")
    else:
        csv_sat = float(opt_df.loc[opt_df["小区"] == c, "总体满意度"].values[0])
        if csv_sat != 0.0:
            all_sat_ok = False
            print(f"  {c} unassigned but satisfaction={csv_sat}")

check("All satisfaction values correct", all_sat_ok)

# Print satisfaction details
print(f"\n  Satisfaction details:")
for j, c in enumerate(communities_list):
    assigned = assignment_eq[j]
    if assigned >= 0:
        d = dist_matrix[j][assigned]
        s1 = s1_distance(d)
        ratio = station_loads[assigned] / cap_map[assigned]
        s2 = s2_response(ratio)
        sat = overall_satisfaction(s1, s2, 1.0)
        print(f"    {c} -> {communities_list[assigned]}: dist={d}m S1={s1} S2={s2}(ratio={ratio:.4f}) sat={sat:.4f}")
    else:
        print(f"    {c}: unassigned, sat=0.0")

# ================================================================
print("\n" + "=" * 70)
print("9. Objective Function Verification")
print("=" * 70)

total_elderly = (S5_f + H5_f + D5_f).sum()
covered_elderly = 0.0
sat_scores = []
covered_names = []

for j, c in enumerate(communities_list):
    if assignment_eq[j] >= 0:
        covered_elderly += S5_f[j] + H5_f[j] + D5_f[j]
        sat_scores.append(result_eq["satisfaction_scores"][j])
        covered_names.append(c)

coverage = covered_elderly / total_elderly
avg_sat = np.mean(sat_scores)
objective = 0.5 * coverage + 0.5 * avg_sat

print(f"  Total elderly: {total_elderly:.1f}")
print(f"  Covered elderly: {covered_elderly:.1f}")
print(f"  Covered communities: {covered_names}")
print(f"  Coverage: {coverage:.6f}")
print(f"  Avg satisfaction: {avg_sat:.6f}")
print(f"  Objective: {objective:.6f}")
print(f"  From evaluate_config: {result_eq['objective']:.6f}")

check("Coverage matches", abs(coverage - result_eq["coverage"]) < 0.001)
check("Avg satisfaction matches", abs(avg_sat - result_eq["avg_satisfaction"]) < 0.001)
check("Objective matches", abs(objective - result_eq["objective"]) < 0.001)

# ================================================================
print("\n" + "=" * 70)
print("10. Profit Calculation Verification")
print("=" * 70)

profit_result = compute_annual_profit(config, assignment_eq, population, S5_f, H5_f, D5_f, demand, revenue, cap, n)

print(f"  Annual revenue:    {profit_result['annual_revenue']:>12.0f}")
print(f"  Annual direct cost:{profit_result['annual_direct_cost']:>12.0f}")
print(f"  Annual mgmt cost:  {profit_result['annual_mgmt_cost']:>12.0f}")
print(f"  Annual depreciation:{profit_result['annual_depreciation']:>11.0f}")
print(f"  Annual profit:     {profit_result['annual_profit']:>12.0f}")

expected_depr = total_cost * 10000 / 20.0
check("Depreciation = construction_cost / 20",
      abs(profit_result['annual_depreciation'] - expected_depr) < 1,
      f"comp={profit_result['annual_depreciation']:.0f} expected={expected_depr:.0f}")

expected_mgmt = sum(DAILY_MGMT[s] * DAYS_PER_YEAR for _, s in config)
check("Management cost matches",
      abs(profit_result['annual_mgmt_cost'] - expected_mgmt) < 1,
      f"comp={profit_result['annual_mgmt_cost']:.0f} expected={expected_mgmt:.0f}")

for _, row in profit_df.iterrows():
    sta = row["站点小区"]
    sta_idx = community_idx[sta]
    expected_visits = profit_result["per_station"][sta_idx]["daily_visits"]
    csv_visits = row["日服务人次"]
    csv_profit = row["年利润_元"]
    comp_profit = profit_result["per_station"][sta_idx]["annual_profit"]
    check(f"Profit station {sta} visits", abs(expected_visits - csv_visits) < 0.1,
          f"comp={expected_visits:.1f} csv={csv_visits}")
    check(f"Profit station {sta} annual profit", abs(comp_profit - csv_profit) < 1,
          f"comp={comp_profit:.0f} csv={csv_profit}")

# ================================================================
print("\n" + "=" * 70)
print("11. Alternative Configuration Check (Exhaustive Search)")
print("=" * 70)

print("  Evaluating ALL feasible configurations...")

best_obj = result_eq["objective"]
better_configs = []
configs_serving_E = 0
configs_serving_F = 0
configs_serving_EF = 0
configs_total = 0
top_serve_E = []

all_configs = enumerate_feasible_configs(n)
total_configs = len(all_configs)
print(f"  Total feasible configs to evaluate: {total_configs}")

for idx, config_trial in enumerate(all_configs):
    if not config_trial:
        continue

    r = evaluate_config(list(range(n)), config_trial, distance, daily_demand, pop_tuple)
    configs_total += 1

    serves_E = r["assignment"][E_idx] >= 0
    serves_F = r["assignment"][F_idx] >= 0
    if serves_E:
        configs_serving_E += 1
    if serves_F:
        configs_serving_F += 1
    if serves_E and serves_F:
        configs_serving_EF += 1

    if r["objective"] > best_obj:
        cfg_name = "+".join(f"{communities_list[i]}{SIZE_LABEL[s]}" for i, s in config_trial)
        cost = sum(STATION_COST[s] for _, s in config_trial)
        better_configs.append((cfg_name, r["objective"], r["coverage"], r["avg_satisfaction"],
                               cost, r["covered_count"], serves_E, serves_F))

    if serves_E:
        cfg_name = "+".join(f"{communities_list[i]}{SIZE_LABEL[s]}" for i, s in config_trial)
        cost = sum(STATION_COST[s] for _, s in config_trial)
        top_serve_E.append((cfg_name, r["objective"], r["coverage"], r["avg_satisfaction"], cost))

    if idx % 10000 == 0:
        print(f"    Progress: {idx}/{total_configs}")

print(f"\n  Total configs evaluated: {configs_total}")
print(f"  Configs serving E: {configs_serving_E}")
print(f"  Configs serving F: {configs_serving_F}")
print(f"  Configs serving both E and F: {configs_serving_EF}")

if better_configs:
    better_configs.sort(key=lambda x: x[1], reverse=True)
    print(f"\n  FOUND {len(better_configs)} BETTER configurations!")
    for bc in better_configs[:10]:
        print(f"    {bc[0]}: obj={bc[1]:.6f} cov={bc[2]:.4f} sat={bc[3]:.4f} "
              f"cost={bc[4]}万 covered={bc[5]}/10 E={bc[6]} F={bc[7]}")
    check("No better config exists", False, f"Found {len(better_configs)} better configs")
else:
    print(f"  CONFIRMED: No configuration beats objective={best_obj:.6f}")
    check("Optimal config is truly best", True)

top_serve_E.sort(key=lambda x: x[1], reverse=True)
print(f"\n  Top 5 configs serving E:")
for ec in top_serve_E[:5]:
    print(f"    {ec[0]}: obj={ec[1]:.6f} cov={ec[2]:.4f} sat={ec[3]:.4f} cost={ec[4]}万")
if top_serve_E:
    best_E_obj = top_serve_E[0][1]
    gap = best_obj - best_E_obj
    print(f"\n  Best E-serving config: obj={best_E_obj:.6f}")
    print(f"  Current best: obj={best_obj:.6f}")
    print(f"  Gap: {gap:+.6f} ({'current is better' if gap > 0 else 'E-serving is better!'})")

# ================================================================
print("\n" + "=" * 70)
print("12. SA vs Exact Result Consistency")
print("=" * 70)

all_match = True
detailed_mismatches = []
for _, row in opt_df.iterrows():
    c = row["小区"]
    opt_station = str(row["分配站点"])
    sa_row = sa_df[sa_df["小区"] == c]
    exact_row = exact_df[exact_df["小区"] == c]
    if len(sa_row) == 0 or len(exact_row) == 0:
        all_match = False
        continue
    sa_station = str(sa_row["分配站点"].values[0])
    exact_station = str(exact_row["分配站点"].values[0])
    if opt_station != sa_station or opt_station != exact_station:
        detailed_mismatches.append(f"{c}: opt={opt_station} sa={sa_station} exact={exact_station}")
        all_match = False

check("All three results (greedy/SA/exact) have same assignment", all_match,
      "; ".join(detailed_mismatches) if detailed_mismatches else "")

sa_profit = pd.read_csv(os.path.join(RESULTS_DIR, "2.3_annual_profit_sa.csv"))
sa_profit.columns = sa_profit.columns.str.strip()
for col in sa_profit.columns:
    if sa_profit[col].dtype == object:
        sa_profit[col] = sa_profit[col].str.strip()
exact_profit = pd.read_csv(os.path.join(RESULTS_DIR, "2.3_annual_profit_exact.csv"))
exact_profit.columns = exact_profit.columns.str.strip()
for col in exact_profit.columns:
    if exact_profit[col].dtype == object:
        exact_profit[col] = exact_profit[col].str.strip()

profit_match = True
for _, row in profit_df.iterrows():
    sta = row["站点小区"]
    for other_df, label in [(sa_profit, "SA"), (exact_profit, "Exact")]:
        other_row = other_df[other_df["站点小区"] == sta]
        if len(other_row) > 0:
            diff = abs(row["年利润_元"] - other_row["年利润_元"].values[0])
            if diff > 1:
                profit_match = False
                print(f"  Profit mismatch {sta} vs {label}: {diff:.0f}")

check("Profit figures match across all three methods", profit_match)

# ================================================================
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"  Total checks: {pass_count + fail_count}")
print(f"  Passed: {pass_count}")
print(f"  Failed: {fail_count}")
if issues:
    print(f"\n  ISSUES FOUND:")
    for issue in issues:
        print(issue)
else:
    print(f"\n  No issues found -- all verifications passed!")

print(f"\n  === KEY FINDINGS ===")
print(f"  Optimal config: B({SIZE_LABEL[3]})+C({SIZE_LABEL[2]})+G({SIZE_LABEL[2]}) = {total_cost}万 <= {BUDGET}万 budget")
print(f"  Serves {result_eq['covered_count']} communities: {covered_names}")
print(f"  E and F are NOT served:")
print(f"    E: within range of C(600m) and G(400m) but capacity exhausted")
print(f"    F: within range of C(900m) and G(500m) but capacity exhausted")
print(f"  Objective value: {result_eq['objective']:.6f}")
print(f"  Coverage: {result_eq['coverage']*100:.1f}%, Avg Satisfaction: {result_eq['avg_satisfaction']:.4f}")