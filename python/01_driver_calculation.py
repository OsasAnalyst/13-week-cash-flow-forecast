import pandas as pd

ar_days = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/ar_days_by_payment_type.csv", sep=";")
weekly_volume = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/weekly_order_volume.csv", sep=";")

print(ar_days.head())
print(ar_days.dtypes)
print(ar_days.shape)

print(weekly_volume.head())
print(weekly_volume.dtypes)
print(weekly_volume.shape)

pd.set_option("display.max_rows", None)
print(weekly_volume[["order_week", "week_start_approx", "order_count", "total_revenue"]])

# Filter weekly_volume to 201701–201834 (drop the pre-launch and truncated-tail rows)
weekly_clean = weekly_volume[
    (weekly_volume["order_week"] >= 201701) &
    (weekly_volume["order_week"] <= 201834)
].copy()

print(weekly_clean.shape)
print(weekly_clean.head())
print(weekly_clean.tail())

# Primary driver - trailing 13 weeks
trailing_13 = weekly_clean.tail(13)

avg_weekly_orders_13wk = trailing_13["order_count"].mean()
avg_weekly_revenue_13wk = trailing_13["total_revenue"].mean()
std_weekly_orders_13wk = trailing_13["order_count"].std()

print(f"avg orders/week: {avg_weekly_orders_13wk:.1f}")
print(f"avg revenue/week: {avg_weekly_revenue_13wk:.2f}")
print(f"std orders/week: {std_weekly_orders_13wk:.1f}")


# Supporting context - full clean range
avg_weekly_orders_full = weekly_clean["order_count"].mean()
std_weekly_orders_full = weekly_clean["order_count"].std()

print(f"avg orders/week: {avg_weekly_orders_full:.1f}")
print(f"std orders/week: {std_weekly_orders_full:.1f}")


print(ar_days[["payment_type", "order_count", "avg_ar_days", "median_ar_days"]])

# median chosen over mean - a few slow outlier orders were skewing the average but median holds steady
ar_driver = ar_days[["payment_type", "median_ar_days", "order_count"]].copy()
ar_driver = ar_driver.rename(columns={"median_ar_days":"ar_days"})

print(ar_driver)

# Weekly volume driver summary
weekly_driver = pd.DataFrame({
    "avg_weekly_orders": [avg_weekly_orders_13wk],
    "avg_weekly_revenue": [avg_weekly_revenue_13wk],
    "std_weekly_orders": [std_weekly_orders_13wk],
    "avg_weekly_orders_full_range": [avg_weekly_orders_full],
    "std_weekly_orders_full_range": [std_weekly_orders_full]
})

print(weekly_driver)

# Export both driver tables
weekly_driver.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/weekly_volume_driver.csv", index=False)
ar_driver.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/ar_days_driver.csv", index=False)
