import csv
from decimal import Decimal


def load_facts(path="data/facts.csv"):
    with open(path, encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def normalize(value):
    return str(value).strip().casefold().replace("–", "-")


def compare_revenue(
    facts,
    companies,
    fiscal_year,
    metric="Revenue from operations",
    scope="Consolidated"
):
    claims = []
    missing = []

    for company in companies:

        matches = [
            row for row in facts
            if normalize(row["company"]) == normalize(company)
            and normalize(row["fiscal_year"]) == normalize(fiscal_year)
            and normalize(row["metric"]) == normalize(metric)
            and normalize(row["scope"]) == normalize(scope)
        ]

        if not matches:
            missing.append(company)
            continue

        if len(matches) > 1:
            return {
                "status": "error",
                "claims": [],
                "message": f"Multiple matching records for {company}"
            }

        row = matches[0]

        try:
            value = Decimal(
                str(row["value_crore"]).replace(",", "")
            )

            if not value.is_finite():
                raise ValueError("Invalid value")

        except (ArithmeticError, ValueError):
            return {
                "status": "error",
                "claims": [],
                "message": f"Invalid financial value for {company}"
            }

        claims.append({
            "text": (
                f"{company}'s consolidated revenue "
                f"for FY {fiscal_year} was "
                f"INR {value:,.2f} crore."
            ),
            "evidence_ids": [row["fact_id"]]
        })

    if not claims:
        status = "not_found"
    elif missing:
        status = "partial"
    else:
        status = "answered"

    return {
        "status": status,
        "claims": claims,
        "missing_companies": missing,
        "message": (
            "Not found in the reports."
            if not claims else ""
        )
    }