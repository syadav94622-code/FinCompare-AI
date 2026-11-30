import pandas as pd
from pathlib import Path

# Get the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# CSV file location
FILE_PATH = BASE_DIR / "storage" / "financial_metrics.csv"

# Check if file exists
if not FILE_PATH.exists():
    raise FileNotFoundError(f"CSV file not found: {FILE_PATH}")

# Load dataset
df = pd.read_csv(FILE_PATH)

print("Dataset loaded successfully!")
print(df.head())
