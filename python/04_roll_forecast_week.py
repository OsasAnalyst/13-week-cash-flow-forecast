import pandas as pd
import numpy as np

np.random.seed(42)

baseline = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/baseline_forecast.csv")
weekly_driver = pd.read_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/weekly_volume_driver.csv")

avg_weekly_revenue = weekly_driver["avg_weekly_revenue"].iloc[0]
avg_weekly_orders = weekly_driver["avg_weekly_orders"].iloc[0]
std_weekly_orders = weekly_driver["std_weekly_orders"].iloc[0]

print(baseline.head())


# simulate an actual for week 1 - drawing from a normal distribution centered on the forecast,
# using std_weekly_orders converted to a revenue std so it's consistent with the driver

revenue_per_order = avg_weekly_revenue / avg_weekly_orders
std_weekly_revenue = std_weekly_orders * revenue_per_order

def simulate_actual(forecast_revenue, std_revenue):
    return np.random.normal(loc=forecast_revenue, scale=std_revenue)

week1_forecast = baseline.loc[baseline["week_number"] == 1, "projected_revenue"].values[0]
week1_actual = simulate_actual(week1_forecast, std_weekly_revenue)
week1_variance = week1_actual - week1_forecast

print(f"Week 1 Forecast: {week1_forecast:.2f}")
print(f"Week 1 simulated actual: {week1_actual:.2f}")
print(f"Variance: {week1_variance:.2f}")


rolling_log = []
current_forecast = baseline.copy()

for roll in range(3):
    week_to_roll = current_forecast["week_number"].iloc[0]
    forecast_value = current_forecast["projected_revenue"].iloc[0]
    actual_value = simulate_actual(forecast_value, std_weekly_revenue)
    variance = actual_value - forecast_value

    rolling_log.append({
        "rolled_week": week_to_roll,
        "forecast_revenue": forecast_value,
        "actual_revenue": actual_value,
        "variance": variance
    })

    # drop the rolled-off week, shift window forward
    current_forecast = current_forecast.iloc[1:].reset_index(drop=True)

    # append a new week at the end, at baseline avg
    new_week_number = current_forecast["week_number"].max() + 1
    new_row = pd.DataFrame({"week_number": [new_week_number], "projected_revenue": [avg_weekly_revenue]})
    current_forecast = pd.concat([current_forecast, new_row], ignore_index=True)

rolling_log = pd.DataFrame(rolling_log)
print(rolling_log)

print(current_forecast["week_number"].tolist())

rolling_log.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/rolling_forecast_log.csv", index=False)
current_forecast.to_csv("C:/Users/user/Documents/Cash flow forecast/data/processed/cash_forecast_13wk.csv", index=False)