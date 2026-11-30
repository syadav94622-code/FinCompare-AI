
import json
import time
from pathlib import Path

from evaluation.evaluation_metrics import (
    exact_match,
    citation_page_precision,
    evidence_recall,
    correct_refusal,
    percentage,
    average_latency
)


BASE_DIR = Path(__file__).resolve().parent.parent

GROUND_TRUTH_FILE = BASE_DIR / "evaluation" / "ground_truth.json"

RESULTS_FILE = BASE_DIR / "storage" / "evaluation_results.json"


def load_ground_truth():

    with open(
        GROUND_TRUTH_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def evaluate_question(item, pipeline):

    start = time.perf_counter()

    try:

        response = pipeline(item["question"])

    except Exception as error:

        response = {
            "status": "error",
            "answer": str(error),
            "citations": [],
            "retrieved_chunks": [],
            "mode": "none"
        }

    latency = round(
        (time.perf_counter() - start) * 1000,
        2
    )

    status = response.get("status", "error")

    generated_answer = response.get("answer", "")

    citations = response.get("citations", [])

    expected_citations = item.get(
        "expected_citations", []
    )

    answer_match = None
    citation_score = None
    refusal_score = None
    retrieval_score = None

    if item["answerable"]:

        answer_match = (
            status in ["answered", "fallback"]
            and exact_match(
                item["expected_answer"],
                generated_answer
            )
        )

        citation_score = citation_page_precision(
            expected_citations,
            citations
        )

        if "retrieved_chunks" in response:

            retrieval_score = evidence_recall(
                expected_citations,
                response["retrieved_chunks"]
            )

        passed = (
            answer_match is True
            and citation_score == 100
            and all(
                any(
                    str(e.get("page")) == str(c.get("page"))
                    and e.get("company") == c.get("company")
                    and e.get("report") == c.get("report")
                    and e.get("fiscal_year") == c.get("fiscal_year")
                    for c in citations
                )
                for e in expected_citations
            )
        )

    else:

        refusal_score = (
            correct_refusal(False, status)
            and not citations
        )

        passed = refusal_score

    return {
        "id": item["id"],
        "category": item["category"],
        "question": item["question"],
        "answerable": item["answerable"],
        "expected_answer": item["expected_answer"],
        "generated_answer": generated_answer,
        "status": status,
        "mode": response.get("mode", "none"),
        "answer_match": answer_match,
        "citation_page_precision": citation_score,
        "refusal_correct": refusal_score,
        "retrieval_recall": retrieval_score,
        "latency_ms": latency,
        "passed": passed,
        "citations": citations
    }


def calculate_summary(results):

    answerable = [
        r for r in results
        if r["answerable"]
    ]

    unanswerable = [
        r for r in results
        if not r["answerable"]
    ]

    citation_scores = [
        r["citation_page_precision"]
        for r in answerable
        if r["citation_page_precision"] is not None
    ]

    retrieval_scores = [
        r["retrieval_recall"]
        for r in answerable
        if r["retrieval_recall"] is not None
    ]

    summary = {
        "total_questions": len(results),

        "answerable_questions": len(answerable),

        "unanswerable_questions": len(unanswerable),

        "answer_exact_match": percentage(
            sum(r["answer_match"] is True for r in answerable),
            len(answerable)
        ),

        "citation_page_precision": round(
            sum(citation_scores) / len(citation_scores), 2
        ) if citation_scores else None,

        "citation_coverage": percentage(
            sum(bool(r["citations"]) for r in answerable),
            len(answerable)
        ),

        "refusal_accuracy": percentage(
            sum(r["refusal_correct"] is True for r in unanswerable),
            len(unanswerable)
        ),

        "retrieval_recall": round(
            sum(retrieval_scores) / len(retrieval_scores), 2
        ) if retrieval_scores else None,

        "average_latency_ms": average_latency(results),

        "test_pass_rate": percentage(
            sum(r["passed"] is True for r in results),
            len(results)
        ),

        "system_errors": sum(
            r["status"] == "error"
            for r in results
        )
    }

    return summary


def run_evaluation(pipeline, progress_callback=None, save=True):

    dataset = load_ground_truth()

    # Use only manually verified questions
    verified_questions = [
        item for item in dataset
        if item.get("verified") is True
        and (
            not item["answerable"]
            or (
                item.get("expected_answer") is not None
                and bool(item.get("expected_citations"))
            )
        )
    ]

    results = []

    total = len(verified_questions)

    for index, item in enumerate(verified_questions):

        result = evaluate_question(item, pipeline)

        results.append(result)

        if progress_callback:

            progress_callback(
                index + 1,
                total
            )

    output = {
        "summary": calculate_summary(results),
        "results": results,
        "skipped_unverified": len(dataset) - total
    }

    if save and results:

        RESULTS_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            RESULTS_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                output,
                file,
                indent=4,
                ensure_ascii=False
            )

    return output
