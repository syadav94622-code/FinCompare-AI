
import pandas as pd
import os

# File paths
INPUT_FILE = "storage/financial_metrics.csv"
OUTPUT_FILE = "storage/financial_analysis.csv"

# Read financial data
df = pd.read_csv(INPUT_FILE)

# Convert financial values to numeric
df["normalized_value"] = pd.to_numeric(
    df["normalized_value"], errors="coerce"
)

# Sort financial records
df = df.sort_values(
    ["company", "metric", "financial_year"]
)

# Calculate previous year values
df["previous_year_value"] = (
    df.groupby(["company", "metric"])["normalized_value"]
    .shift(1)
)

# Calculate year-over-year growth
df["growth_percentage"] = (
    (df["normalized_value"] - df["previous_year_value"])
    / df["previous_year_value"].abs()
) * 100

# Calculate profit margin
revenue = df[df["metric"].str.lower() == "revenue"][
    ["company", "financial_year", "normalized_value"]
].rename(columns={"normalized_value": "revenue"})

profit = df[df["metric"].str.lower() == "net_profit"][
    ["company", "financial_year", "normalized_value"]
].rename(columns={"normalized_value": "net_profit"})

comparison = pd.merge(
    revenue,
    profit,
    on=["company", "financial_year"],
    how="inner"
)

comparison["profit_margin_percentage"] = (
    comparison["net_profit"] / comparison["revenue"]
) * 100

# Save results
df.to_csv(OUTPUT_FILE, index=False)

comparison.to_csv(
    "storage/company_profitability.csv",
    index=False
)

print("Financial analysis completed successfully!")
print("\nGrowth Analysis:")
print(df[["company", "financial_year", "metric",
          "growth_percentage"]])

print("\nProfitability Analysis:")
print(comparison)
