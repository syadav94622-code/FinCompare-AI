import re
from src.retrieval import load_chunks
from generation.citation_validator import normalize, make_citation


def employee_lookup(question):

    q = question.lower().strip().rstrip("?.!")

    pattern = (
        r"(?:compare|show|give|list|tell me)"
        r"\s+(?:me\s+)?(?:the\s+)?"
        r"(?:total\s+|permanent\s+)?"
        r"(?:employee count|employees|headcount|workforce)"
        r"\s+(?:of|for)\s+"
        r"(?:all three companies|all companies)"
        r"(?:\s+(?:in|for)\s+fy\s*2026)?"
    )

    if not re.fullmatch(pattern, q):
        return None

    companies = ["TCS", "Infosys", "HCLTech"]
    chunks = load_chunks()
    rows = []
    citations = []
    missing = []

    permanent_only = "permanent" in q

    for company in companies:

        candidates = {}

        for chunk in chunks:

            if chunk["company"] != company:
                continue

            if chunk["fiscal_year"] != "FY2026":
                continue

            text = normalize(chunk["text"])

            match = re.search(
                r"Permanent\s*\([DE]\)\s*"
                r"(\d+(?:\s*,\s*\d+)*)\s+(?=\d)"
                r".*?Other than Permanent\s*\([EF]\)\s*"
                r"(\d+(?:\s*,\s*\d+)*)\s+(?=\d)"
                r".*?Total employees\s*\("
                r"[DE]\s*\+\s*[EF]\)\s*"
                r"(\d+(?:\s*,\s*\d+)*)\s+(?=\d)",
                text,
                re.I
            )

            if not match:
                continue

            values = [
                int(re.sub(r"\D", "", v))
                for v in match.groups()
            ]

            permanent, other, total = values

            if permanent + other != total:
                continue

            # Exclude small subgroup disclosures.
            if total < 10000:
                continue

            record = dict(
                chunk,
                page=int(chunk["pdf_page"]),
                report=chunk["report_id"],
                source_url=chunk.get("source_url", "")
            )

            citation = make_citation(
                record, match.group(0)
            )

            candidates[tuple(values)] = citation

        if len(candidates) != 1:
            missing.append(company)
            continue

        values, citation = next(
            iter(candidates.items())
        )

        permanent, other, total = values

        citations.append(citation)

        rows.append(
            f"| {company} | {permanent:,} | "
            f"{other:,} | {total:,} | "
            f"[{len(citations)}] |"
        )

    if not rows:
        return {
            "status": "not_found",
            "answer": (
                "Employee count could not be verified "
                "from the uploaded reports."
            ),
            "citations": [],
            "mode": "none"
        }

    answer = (
        "### FY2026 Employee Count Comparison\n\n"
        "| Company | Permanent | Other | Total | Source |\n"
        "|---|---:|---:|---:|---|\n"
        + "\n".join(rows)
        + "\n\nTotal includes permanent and "
          "other-than-permanent employees."
    )

    if permanent_only:
        answer += "\nUse the Permanent column for this query."

    if missing:
        answer += (
            "\n\nInformation could not be verified for: "
            + ", ".join(missing)
        )

    return {
        "status": "partial" if missing else "answered",
        "answer": answer,
        "citations": citations,
        "mode": "structured",
        "retrieval_mode": "deterministic",
        "retrieved_chunks": citations
    }

