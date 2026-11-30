import json
from generation.financial_lookup import compare_revenue

# Synthetic data for testing only
facts = [
    {
        "fact_id": "F1",
        "company": "ExampleCo",
        "fiscal_year": "2025-26",
        "metric": "Revenue from operations",
        "scope": "Consolidated",
        "value_crore": "10000"
    },
    {
        "fact_id": "F2",
        "company": "DemoCo",
        "fiscal_year": "2025-26",
        "metric": "Revenue from operations",
        "scope": "Consolidated",
        "value_crore": "8000"
    }
]

print("TEST 1: Answerable comparison")

result = compare_revenue(
    facts,
    ["ExampleCo", "DemoCo"],
    "2025-26"
)

print(json.dumps(result, indent=2))


print("\nTEST 2: Partial comparison")

result = compare_revenue(
    facts,
    ["ExampleCo", "UnknownCo"],
    "2025-26"
)

print(json.dumps(result, indent=2))


print("\nTEST 3: Unsupported fiscal year")

result = compare_revenue(
    facts,
    ["ExampleCo"],
    "2040-41"
)

print(json.dumps(result, indent=2))