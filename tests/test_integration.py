
from evaluation.evaluate import (
    evaluate_question,
    calculate_summary
)


def test_correct_refusal():

    item = {
        "id": "TEST01",
        "category": "unanswerable",
        "question": "Synthetic test question",
        "answerable": False,
        "expected_answer": "Not found in the reports.",
        "expected_citations": [],
        "verified": True
    }

    def mock_pipeline(question):

        return {
            "status": "not_found",
            "answer": "Not found in the reports.",
            "citations": [],
            "mode": "none"
        }

    result = evaluate_question(
        item,
        mock_pipeline
    )

    assert result["passed"] is True


def test_error_is_not_refusal():

    item = {
        "id": "TEST02",
        "category": "unanswerable",
        "question": "Synthetic test question",
        "answerable": False,
        "expected_answer": "Not found in the reports.",
        "expected_citations": [],
        "verified": True
    }

    def mock_pipeline(question):

        return {
            "status": "error",
            "answer": "API failed",
            "citations": [],
            "mode": "none"
        }

    result = evaluate_question(
        item,
        mock_pipeline
    )

    assert result["passed"] is False


def test_correct_answer_and_citation():

    # Synthetic evidence for software testing only
    citation = {
        "company": "TestCompany",
        "fiscal_year": "2025-26",
        "report": "Test Report",
        "page": 1
    }

    item = {
        "id": "TEST03",
        "category": "financial",
        "question": "Synthetic revenue question",
        "answerable": True,
        "expected_answer": "100 crore",
        "expected_citations": [citation],
        "verified": True
    }

    def mock_pipeline(question):

        return {
            "status": "answered",
            "answer": "100 crore",
            "citations": [citation],
            "retrieved_chunks": [citation],
            "mode": "llm"
        }

    result = evaluate_question(
        item,
        mock_pipeline
    )

    assert result["passed"] is True

    assert result["citation_page_precision"] == 100

    assert result["retrieval_recall"] == 100


def test_empty_evaluation():

    summary = calculate_summary([])

    assert summary["total_questions"] == 0

    assert summary["answer_exact_match"] is None
