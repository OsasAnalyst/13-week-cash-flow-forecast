import pandas as pd

baseline = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/baseline_forecast.csv")
weekly_driver = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/weekly_volume_driver.csv")
opex = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/opex_assumptions.csv")

print(weekly_driver.head())

avg_weekly_orders = weekly_driver["avg_weekly_orders"].iloc[0]
std_weekly_orders = weekly_driver["std_weekly_orders"].iloc[0]

worst_case_orders = avg_weekly_orders - std_weekly_orders
best_case_orders = avg_weekly_orders + std_weekly_orders

print(f"Avg weekly orders: {avg_weekly_orders:.1f}")
print(f"Worst case (-1 std): {worst_case_orders:.1f}")
print(f"Best case (+1 std): {best_case_orders:.1f}")

avg_weekly_revenue = weekly_driver["avg_weekly_revenue"].iloc[0]
revenue_per_order = avg_weekly_revenue / avg_weekly_orders

worst_case_revenue = worst_case_orders * revenue_per_order
best_case_revenue = best_case_orders * revenue_per_order

print(f"Revenue per order: {revenue_per_order:.2f}")
print(f"Worst case revenue/week: {worst_case_revenue:.2f}")
print(f"Best case revenue/week: {best_case_revenue:.2f}")


def build_senario(weekly_revenue, opex, starting_cash_balance, n_weeks=13):
    scenario = pd.DataFrame({
        "week_number": range(1,14),
        "projected_revenue": [weekly_revenue] * n_weeks
    })

    scenario["cash_inflow"] = scenario["projected_revenue"]

    scenario["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
    scenario["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
    scenario["ad_spend"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]
    scenario["inventory_po"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]

    scenario["cash_outflow"] = scenario["payroll"] + scenario["rent"] + scenario["ad_spend"] + scenario["inventory_po"]
    scenario["net_cash_flow"] = scenario["cash_inflow"] - scenario["cash_outflow"]
    scenario["cash_balance"] = starting_cash_balance + scenario["net_cash_flow"].cumsum()

    return scenario



starting_cash_balance = 416972

baseline_scenario = build_senario(avg_weekly_revenue, opex, starting_cash_balance)
worst_scenario = build_senario(worst_case_revenue, opex, starting_cash_balance)
best_scenario = build_senario(best_case_revenue, opex, starting_cash_balance)

print(worst_scenario[["week_number", "cash_balance"]].tail(1))
print(best_scenario[["week_number", "cash_balance"]].tail(1))

comparison = pd.DataFrame({
    "week_number": baseline_scenario["week_number"],
    "worst_case_balance": worst_scenario["cash_balance"],
    "baseline_balance": baseline_scenario["cash_balance"],
    "best_case_balance": best_scenario["cash_balance"]
})

pd.options.display.float_format = "{:.2f}".format
print(comparison)

comparison.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/scenario_comparison.csv", index=False)


# adding the actual risk scenarios now, not just the std dev swing
# doing these one at a time - AR slippage, vendor collision, ad spend surge, then the whale customer


# AR slippage
# what happens if boleto stops clearing fast and the payment actually drags into next week

ar_driver = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/ar_days_driver.csv")

total_orders = ar_driver["order_count"].sum()
boleto_share = ar_driver.loc[ar_driver["payment_type"] == "boleto", "order_count"].values[0] / total_orders

print(f"Boleto share of order volume: {boleto_share:.2%}")

def build_ar_slippage_scenario(weekly_revenue, opex, starting_cash_balance, boleto_share, shock_week=6, n_weeks=13):
    scenario = pd.DataFrame({
        "week_number": range(1, n_weeks + 1),
        "projected_revenue": [weekly_revenue] * n_weeks
    })

    boleto_revenue_shock_week = weekly_revenue * boleto_share

    # normal case: cash_inflow = revenue booked that week
    scenario["cash_inflow"] = scenario["projected_revenue"]

    # shock: boleto collections for this one week get delayed, so that week comes up short
    scenario.loc[scenario["week_number"] == shock_week, "cash_inflow"] -= boleto_revenue_shock_week

    # recovery: the delayed boleto revenue lands the following week, on top of that week's normal inflow
    scenario.loc[scenario["week_number"] == shock_week + 1, "cash_inflow"] += boleto_revenue_shock_week

    scenario["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
    scenario["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
    scenario["ad_spend"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]
    scenario["inventory_po"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]

    scenario["cash_outflow"] = scenario["payroll"] + scenario["rent"] + scenario["ad_spend"] + scenario["inventory_po"]
    scenario["net_cash_flow"] = scenario["cash_inflow"] - scenario["cash_outflow"]
    scenario["cash_balance"] = starting_cash_balance + scenario["net_cash_flow"].cumsum()

    return scenario

ar_slippage_scenario = build_ar_slippage_scenario(avg_weekly_revenue, opex, starting_cash_balance, boleto_share)
print(ar_slippage_scenario[["week_number", "cash_inflow", "net_cash_flow", "cash_balance"]])



# vendor payment collision
# testing what happens when a big bill hits a week that's already tight

def build_vendor_collision_scenario(weekly_revenue, opex, starting_cash_balance, shock_week=9, lump_weeks=6, n_weeks=13):
    scenario = pd.DataFrame({
        "week_number": range(1, n_weeks + 1),
        "projected_revenue": [weekly_revenue] * n_weeks
    })

    scenario["cash_inflow"] = scenario["projected_revenue"]

    scenario["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
    scenario["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
    scenario["ad_spend"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]

    inventory_pct = opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]
    normal_weekly_inventory = scenario["projected_revenue"] * inventory_pct

    # normal weeks: smoothed inventory spend as usual
    scenario["inventory_po"] = normal_weekly_inventory

    # shock week: a bulk vendor payment lands - lump_weeks worth of spend hits at once
    scenario.loc[scenario["week_number"] == shock_week, "inventory_po"] = normal_weekly_inventory * lump_weeks

    scenario["cash_outflow"] = scenario["payroll"] + scenario["rent"] + scenario["ad_spend"] + scenario["inventory_po"]
    scenario["net_cash_flow"] = scenario["cash_inflow"] - scenario["cash_outflow"]
    scenario["cash_balance"] = starting_cash_balance + scenario["net_cash_flow"].cumsum()

    return scenario

vendor_collision_scenario = build_vendor_collision_scenario(avg_weekly_revenue, opex, starting_cash_balance)
print(vendor_collision_scenario[["week_number", "inventory_po", "net_cash_flow", "cash_balance"]])


# ad spend surge
# what happens if we choose to push harder on ads for a few weeks

def build_ad_spend_surge_scenario(weekly_revenue, opex, starting_cash_balance, surge_start=4, surge_end=6, surge_rate=0.25, n_weeks=13):
    scenario = pd.DataFrame({
        "week_number": range(1, n_weeks + 1),
        "projected_revenue": [weekly_revenue] * n_weeks
    })

    scenario["cash_inflow"] = scenario["projected_revenue"]

    scenario["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
    scenario["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
    scenario["inventory_po"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]

    normal_ad_pct = opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]

    # normal weeks: ad spend at the usual rate
    scenario["ad_spend"] = scenario["projected_revenue"] * normal_ad_pct

    # surge window: ad spend jumps to surge_rate for a few weeks - a deliberate push, not an accident
    surge_mask = (scenario["week_number"] >= surge_start) & (scenario["week_number"] <= surge_end)
    scenario.loc[surge_mask, "ad_spend"] = scenario.loc[surge_mask, "projected_revenue"] * surge_rate

    scenario["cash_outflow"] = scenario["payroll"] + scenario["rent"] + scenario["ad_spend"] + scenario["inventory_po"]
    scenario["net_cash_flow"] = scenario["cash_inflow"] - scenario["cash_outflow"]
    scenario["cash_balance"] = starting_cash_balance + scenario["net_cash_flow"].cumsum()

    return scenario

ad_spend_surge_scenario = build_ad_spend_surge_scenario(avg_weekly_revenue, opex, starting_cash_balance)
print(ad_spend_surge_scenario[["week_number", "ad_spend", "net_cash_flow", "cash_balance"]])


# the whale customer
# testing what a single concentrated payment being delayed does to cash

def build_whale_delay_scenario(weekly_revenue, opex, starting_cash_balance, shock_week=10, delay_weeks=3, whale_share=0.08, n_weeks=13):
    scenario = pd.DataFrame({
        "week_number": range(1, n_weeks + 1),
        "projected_revenue": [weekly_revenue] * n_weeks
    })

    whale_amount = weekly_revenue * whale_share

    scenario["cash_inflow"] = scenario["projected_revenue"]

    # whale's payment doesn't come in on schedule this week
    scenario.loc[scenario["week_number"] == shock_week, "cash_inflow"] -= whale_amount

    # it eventually lands, delay_weeks later
    arrival_week = shock_week + delay_weeks
    scenario.loc[scenario["week_number"] == arrival_week, "cash_inflow"] += whale_amount

    scenario["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
    scenario["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
    scenario["ad_spend"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]
    scenario["inventory_po"] = scenario["projected_revenue"] * opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]

    scenario["cash_outflow"] = scenario["payroll"] + scenario["rent"] + scenario["ad_spend"] + scenario["inventory_po"]
    scenario["net_cash_flow"] = scenario["cash_inflow"] - scenario["cash_outflow"]
    scenario["cash_balance"] = starting_cash_balance + scenario["net_cash_flow"].cumsum()

    return scenario

whale_delay_scenario = build_whale_delay_scenario(avg_weekly_revenue, opex, starting_cash_balance)
print(whale_delay_scenario[["week_number", "cash_inflow", "net_cash_flow", "cash_balance"]])


comparison = pd.DataFrame({
    "week_number": baseline_scenario["week_number"],
    "baseline": baseline_scenario["cash_balance"],
    "worst_case_stddev": worst_scenario["cash_balance"],
    "best_case_stddev": best_scenario["cash_balance"],
    "ar_slippage": ar_slippage_scenario["cash_balance"],
    "vendor_collision": vendor_collision_scenario["cash_balance"],
    "ad_spend_surge": ad_spend_surge_scenario["cash_balance"],
    "whale_delay": whale_delay_scenario["cash_balance"]
})

pd.set_option("display.width", None)
pd.set_option("display.max_columns", None)
print(comparison)

comparison.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/scenario_comparison.csv", index=False)

scenario_cols = ["baseline", "worst_case_stddev", "best_case_stddev", "ar_slippage", "vendor_collision", "ad_spend_surge", "whale_delay"]

gap_summary = []
for col in scenario_cols:
    gap = comparison["baseline"] - comparison[col]
    worst_gap = gap.max()
    week_of_worst_gap = comparison.loc[gap.idxmax(), "week_number"]
    gap_summary.append({"scenario": col, "worst_gap_vs_baseline": worst_gap, "week_of_worst_gap": week_of_worst_gap})

gap_summary = pd.DataFrame(gap_summary)
print(gap_summary)

gap_summary.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/scenario_lowest_points.csv", index=False)

