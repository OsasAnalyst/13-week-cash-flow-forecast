# 13-Week Rolling Cash Flow Forecast

A rolling 13-week cash flow forecasting tool built for a DTC brand that offers in-house payment plans. It uses real e-commerce transaction data as a stand-in for order volume and payment behavior, then layers in documented business assumptions to produce a live, weekly-updating cash forecast with scenario stress testing.

## The Problem

Most simple cash forecasts assume you get paid when the order ships. That breaks down fast once you're running installment plans. A customer who splits payment into three installments doesn't hand you cash the way a debit or pix payment does, and if you model them the same way, your forecast is wrong before you've even added a single risk scenario. I wanted to build something that treats collection timing as a real, measurable input instead of an assumption.

## Data and the Key Insight

I used the Olist Brazilian e-commerce dataset as a real transactional proxy for order volume, payment mix, and timing behavior. It's not literally this business's own sales data, but it's real orders and real payment records, not something simulated to look tidy.

The core finding came out of the AR days analysis: median collection lag by payment type is 2 days for boleto and 0 days for credit card, debit card, and voucher. At weekly granularity, a 2-day lag doesn't move the needle much on its own, but it's the difference between assuming instant cash and actually measuring it. I used the median rather than the mean here because the underlying distributions are right-skewed, and one 188-day outlier in the raw data would have wrecked an average.

## Opex Assumptions

Olist has no accounts payable data, so the cost side of the model is built from documented, labeled assumptions rather than fabricated transactions. These are meant to represent a plausible DTC cost structure, not a real company's actuals:

- **Payroll:** $35,000/week, fixed
- **Rent:** $3,500/week, fixed
- **Ad spend:** 15% of weekly revenue
- **Inventory PO:** 12% of weekly revenue

Payroll and rent are flat because they don't move with sales volume. Ad spend and inventory are modeled as a percentage of revenue because in a real DTC business, both scale up and down with order volume. Every number here is stated plainly as an assumption, not dressed up as a measured result, and `scripts/opex_assumptions.py` generates this set so it stays consistent and reproducible.

## Modeling Assumptions

Two further simplifications sit underneath the forecast engine, made deliberately rather than by default:

- **Cash-in is treated as equal to revenue.** The AR days analysis above found a worst-case median collection lag of 2 days (boleto). At weekly granularity, a 2-day lag inside a 7-day week doesn't meaningfully shift which week the cash lands in, so the baseline and rolling models book cash in the same week as the revenue. This is a stated simplification, not an oversight, and only holds because the measured lag is small. The AR slippage stress scenario exists specifically to test what happens when that assumption breaks.
- **Starting cash balance is set at $416,972**, calculated as roughly 4 weeks of average weekly outflow. This is a seed assumption for the model to start from, not an observed cash position from any real company, since Olist doesn't provide a starting balance.

## How It Works

The pipeline runs in three layers:

- **SQL** loads and cleans the raw order, payment, and item data, then calculates AR days by payment type and weekly order volume.
- **Python** turns those into forecast drivers, builds the 13-week baseline forecast, runs five stress scenarios, and simulates the weekly roll-forward.
- **Excel** is the live tool an operator would actually use: drop in the current week's actuals, pick a scenario from a dropdown, and the model recalculates the 13-week view and flags any week that drops below the cash risk threshold.

## The Rolling Mechanism

Each week, the forecast drops the oldest week's projection, replaces it with the actual result, and adds a new week 13 periods out. I tested this with a 3-week rolling simulation and tracked forecast-vs-actual variance to confirm the roll-forward logic behaves correctly rather than just producing a static table that looks like it rolls.

## Scenario Testing

Beyond the baseline, the model runs five stress scenarios: a demand swing using historical order volume volatility, an AR slippage delay, a vendor payment collision, an ad spend surge, and a late-paying large customer. The useful distinction that came out of this: timing shocks like AR slippage and a delayed customer payment fully recover by week 13, but real cost shocks like a lumpy vendor payment or a sustained ad spend increase create a permanent gap in the cash balance that never closes on its own. That's a more useful way to think about cash risk than just "the balance went down."

## Repository Structure

```
13-week-cash-flow-forecast/
│
├── README.md
│
├── data/
│   ├── raw/
│   │   ├── olist_orders_dataset.csv
│   │   ├── olist_order_payments_dataset.csv
│   │   └── olist_order_items_dataset.csv
│   └── processed/
│       ├── ar_days_by_payment_type.csv
│       ├── ar_days_driver.csv
│       ├── weekly_order_volume.csv
│       ├── weekly_volume_driver.csv
│       ├── opex_assumptions.csv
│       ├── baseline_forecast.csv
│       ├── scenario_comparison.csv
│       ├── scenario_lowest_points.csv
│       ├── rolling_forecast_log.csv
│       └── cash_forecast_13wk.csv
│
├── sql/
│   ├── 01_schema_and_load.sql
│   ├── 02_ar_days_by_payment_type.sql
│   └── 03_weekly_order_volume.sql
│
├── python/
│   ├── 01_driver_calculation.py
│   ├── 02_forecast_engine.py
│   ├── 03_scenario_stress_test.py
│   └── 04_roll_forecast_week.py
│
├── model/
│   └── cash_flow_forecast.xlsx
│
├── output/
│   └── weekly_cash_risk_summary.docx
│
└── scripts/
    └── opex_assumptions.py
```

## Getting Started

Clone the repo and install the Python dependencies:

```bash
pip install pandas numpy openpyxl sqlalchemy
```

The SQL scripts assume a MySQL instance with the three raw Olist CSVs loaded. Run the SQL files in order first, export the two driver tables to `data/processed/`, then run the Python scripts in order (01 through 04). The Excel model reads directly from the processed CSVs and is set up to be updated weekly by hand.

## Output

The tool produces two things each week: an updated 13-week cash position in `cash_flow_forecast.xlsx`, and a one-page cash risk summary written for a CEO or CFO who needs the headline, not the methodology. In the current build, the baseline forecast holds above the risk threshold in every one of the 13 weeks. The risk isn't in the baseline, it's in what happens if a real cost shock like the vendor payment collision or the ad spend surge actually hits.

## Next Steps

A few things I deliberately left out of this build rather than rushing:

- **Replace opex assumptions with real AP data.** Payroll, rent, ad spend, and inventory PO are currently documented, labeled placeholders rather than actual accounts payable transactions, since the Olist dataset only covers the order and payment side. The next version would swap these for real AP data if this were applied to an actual business, which would also let opex vary week to week instead of sitting flat.
- **Automate the weekly roll.** Right now the roll-forward (drop week 1, add week 14) is a manual step in Excel. The logic is already proven in `04_roll_forecast_week.py`, so the next version would trigger it on a schedule instead of by hand.
- **Extend scenarios past week 13.** The stress scenarios currently apply to the static 13-week view only. Running them against the rolling 16-week baseline would show whether a shock's impact changes depending on where in the cycle it lands.
- **Add a trend chart to the live tool.** A simple line chart of the 13-week cash balance on the Current View tab would make the weekly risk flag easier to read at a glance, especially for a non-finance stakeholder.
- **Tie the payment mix assumption to seasonality.** AR days are currently a flat median by payment type. A DTC brand running a Q4 promo would likely see installment usage shift, which would move collection timing with it.

## Contact

Osaretin Idiagbonmwen
idiagbonmwenosaretin@gmail.com
[LinkedIn](https://www.linkedin.com/in/osaretin-idiagbonmwen-33ab85339/)
