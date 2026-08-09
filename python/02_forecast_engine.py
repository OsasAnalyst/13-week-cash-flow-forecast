import pandas as pd

weekly_driver = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/weekly_volume_driver.csv")
opex = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/opex_assumptions.csv")

print(weekly_driver)
print(opex)


avg_weekly_revenue = weekly_driver["avg_weekly_revenue"].iloc[0]

forecast = pd.DataFrame({
    "week_number" : range(1,14),
    "projected_revenue" : [avg_weekly_revenue] * 13
})

print(forecast)

# checked AR days earlier, worst case was 2 days which is nothing on a weekly view
# so treating cash in as equal to revenue for now
forecast["cash_inflow"] = forecast["projected_revenue"]

print(forecast)

fixed_total = opex.loc[opex["basis"] == "fixed", "weekly_fixed_amount"].sum()
pct_total = opex.loc[opex["basis"] == "pct_of_revenue", "pct_of_revenue"].sum()

print(f"Fixed weekly opex: {fixed_total}")
print(f"Combined pct of revenue: {pct_total}")

forecast["cash_outflow"] = fixed_total + (forecast["projected_revenue"] * pct_total)

print(forecast)

forecast["payroll"] = opex.loc[opex["opex_line"] == "payroll", "weekly_fixed_amount"].values[0]
forecast["rent"] = opex.loc[opex["opex_line"] == "rent", "weekly_fixed_amount"].values[0]
forecast["ad_spend"] = forecast["projected_revenue"] * opex.loc[opex["opex_line"] == "ad_spend", "pct_of_revenue"].values[0]
forecast["inventory_po"] = forecast["projected_revenue"] * opex.loc[opex["opex_line"] == "inventory_po", "pct_of_revenue"].values[0]

forecast["cash_outflow"] = forecast["payroll"] + forecast["rent"] + forecast["ad_spend"] + forecast["inventory_po"]

print(forecast[["week_number", "projected_revenue", "cash_inflow", "payroll", "rent", "ad_spend", "inventory_po", "cash_outflow"]])

forecast["net_cash_flow"] = forecast["cash_inflow"] - forecast["cash_outflow"]

starting_cash_balance = 416972  # ~4 weeks of avg outflow

forecast["cash_balance"] = starting_cash_balance + forecast["net_cash_flow"].cumsum()

print(forecast[["week_number", "cash_inflow", "cash_outflow", "net_cash_flow", "cash_balance"]])

pd.options.display.float_format = "{:.2f}".format
print(forecast[["week_number", "cash_inflow", "cash_outflow", "net_cash_flow", "cash_balance"]])

forecast.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/baseline_forecast.csv", index=False)