
UNIT_CONVERSION = {
    "crore": 1,
    "million": 0.1,
    "lakh": 0.01,
    "thousand": 0.00001,
    "billion": 100
}

def normalize_to_crore(value, unit):
    unit = unit.lower().strip()

    if unit not in UNIT_CONVERSION:
        raise ValueError(f"Unsupported unit: {unit}")

    return float(value) * UNIT_CONVERSION[unit]


if __name__ == "__main__":
    result = normalize_to_crore(500, "million")
    print("Converted value:", result, "INR crore")

