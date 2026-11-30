
import re


def normalize_text(text):

    text = str(text).lower()

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def exact_match(expected, generated):

    if expected is None or generated is None:
        return False

    return (
        normalize_text(expected)
        == normalize_text(generated)
    )


def citation_matches(expected, generated):

    fields = [
        "company",
        "fiscal_year",
        "report",
        "page"
    ]

    for field in fields:

        if field not in expected or field not in generated:
            return False

        if expected[field] is None or generated[field] is None:
            return False

        if normalize_text(expected[field]) != normalize_text(
            generated[field]
        ):
            return False

    return True


def citation_page_precision(
    expected_citations,
    generated_citations
):

    if not generated_citations:
        return None

    correct = 0

    for generated in generated_citations:

        if any(
            citation_matches(expected, generated)
            for expected in expected_citations
        ):
            correct += 1

    return round(
        correct / len(generated_citations) * 100,
        2
    )


def evidence_recall(
    expected_citations,
    retrieved_chunks
):

    if not expected_citations:
        return None

    found = 0

    for expected in expected_citations:

        if any(
            citation_matches(expected, chunk)
            for chunk in retrieved_chunks
        ):
            found += 1

    return round(
        found / len(expected_citations) * 100,
        2
    )


def correct_refusal(answerable, status):

    if answerable:
        return None

    return status == "not_found"


def average_latency(results):

    values = [
        result["latency_ms"]
        for result in results
        if result.get("latency_ms") is not None
    ]

    if not values:
        return None

    return round(sum(values) / len(values), 2)


def percentage(correct, total):

    if total == 0:
        return None

    return round(correct / total * 100, 2)


if __name__ == "__main__":

    print("Testing evaluation functions...")

    assert exact_match("TCS", "tcs")

    assert not exact_match("TCS", "Infosys")

    assert correct_refusal(False, "not_found")

    assert not correct_refusal(False, "error")

    assert percentage(3, 4) == 75.0

    assert percentage(0, 0) is None

    print("All basic evaluation tests passed.")
