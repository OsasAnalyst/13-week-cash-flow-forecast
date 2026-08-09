import pandas as pd

opex = pd.DataFrame({
    'opex_line': ['payroll', 'rent', 'ad_spend', 'inventory_po'],
    'basis': ['fixed', 'fixed', 'pct_of_revenue', 'pct_of_revenue'],
    'weekly_fixed_amount': [35000, 3500, None, None],
    'pct_of_revenue': [None, None, 0.15, 0.12]
})

print(opex)

opex.to_csv('C:/Users/user/Documents/Cash flow forecast/data/processed/opex_assumptions.csv', index=False)