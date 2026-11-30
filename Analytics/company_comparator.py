
import pandas as pd

INPUT_FILE = "storage/financial_metrics.csv"
OUTPUT_FILE = "storage/company_comparison.csv"

# Read financial data
df = pd.read_csv(INPUT_FILE)

# Convert values into numbers
df["normalized_value"] = pd.to_numeric(
    df["normalized_value"], errors="coerce"
)

# Remove rows without financial values
df = df.dropna(subset=["normalized_value"])

# Select latest financial year
latest_year = df["financial_year"].max()

latest_data = df[
    df["financial_year"] == latest_year
].copy()

# Check that units are consistent across companies
for metric in latest_data["metric"].unique():
    units = latest_data.loc[
        latest_data["metric"] == metric,
        "normalized_unit"
    ].dropna().unique()

    if len(units) > 1:
        raise ValueError(
            f"Inconsistent units for {metric}: {units}"
        )

# Convert data into comparison format
comparison = latest_data.pivot(
    index="company",
    columns="metric",
    values="normalized_value"
).reset_index()

# Calculate profit margin
if "revenue" in comparison.columns and "net_profit" in comparison.columns:
    comparison["profit_margin_percentage"] = (
        comparison["net_profit"] / comparison["revenue"]
    ) * 100

# Rank companies by revenue
if "revenue" in comparison.columns:
    comparison["revenue_rank"] = (
        comparison["revenue"]
        .rank(ascending=False, method="min")
    )

# Rank companies by net profit
if "net_profit" in comparison.columns:
    comparison["profit_rank"] = (
        comparison["net_profit"]
        .rank(ascending=False, method="min")
    )

# Save comparison
comparison.to_csv(OUTPUT_FILE, index=False)

print("Company comparison completed!")
print("\nFinancial Year:", latest_year)
print("\nCompany Comparison:")
print(comparison.to_string(index=False))
