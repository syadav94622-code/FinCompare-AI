
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from evaluation.evaluate import (
    run_evaluation,
    load_ground_truth
)

from ui.chatbot import run_pipeline


BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS_FILE = BASE_DIR / "storage" / "evaluation_results.json"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def format_latency(value):

    if value is None:
        return "N/A"

    return f"{value:.2f} ms"


def render_evaluation_dashboard():

    st.title("AI Evaluation Dashboard")

    st.caption(
        "Measure the correctness, traceability and "
        "reliability of the annual report AI system."
    )

    try:

        dataset = load_ground_truth()

    except Exception as error:

        st.error(
            f"Unable to load ground truth: {error}"
        )

        return

    verified = sum(
        item.get("verified") is True
        for item in dataset
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Questions",
        len(dataset)
    )

    col2.metric(
        "Verified Questions",
        verified
    )

    col3.metric(
        "Pending Verification",
        len(dataset) - verified
    )

    st.divider()

    st.subheader("Evaluation Dataset")

    dataset_df = pd.DataFrame(dataset)

    st.dataframe(
        dataset_df[
            [
                "id",
                "category",
                "question",
                "answerable",
                "verified"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    if verified == 0:

        st.warning(
            "Verify the ground-truth questions before "
            "running evaluation."
        )

    if st.button(
        "Run Evaluation",
        type="primary",
        disabled=(verified == 0)
    ):

        progress = st.progress(0)

        progress_text = st.empty()

        def update_progress(completed, total):

            progress.progress(completed / total)

            progress_text.write(
                f"Evaluating question {completed}/{total}"
            )

        with st.spinner(
            "Running end-to-end evaluation..."
        ):

            output = run_evaluation(
                run_pipeline,
                progress_callback=update_progress
            )

        st.session_state["evaluation_output"] = output

        progress.empty()
        progress_text.empty()

        if not output["results"]:

            st.warning(
                "No eligible verified questions were found."
            )

        elif output["summary"]["system_errors"]:

            st.warning(
                "Evaluation completed with system errors. "
                "Check retrieval and generation integration."
            )

        else:

            st.success("Evaluation completed.")

    output = st.session_state.get(
        "evaluation_output"
    )

    if output is None:

        st.info(
            "Run evaluation to generate current performance results."
        )

        return

    summary = output["summary"]

    results = output["results"]

    if not results:
        return

    st.divider()

    st.subheader("Performance Metrics")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Answer Exact Match",
        format_percentage(
            summary["answer_exact_match"]
        )
    )

    col2.metric(
        "Citation Page Precision",
        format_percentage(
            summary["citation_page_precision"]
        )
    )

    col3.metric(
        "Refusal Accuracy",
        format_percentage(
            summary["refusal_accuracy"]
        )
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Evidence Recall",
        format_percentage(
            summary["retrieval_recall"]
        )
    )

    col5.metric(
        "Average Latency",
        format_latency(
            summary["average_latency_ms"]
        )
    )

    col6.metric(
        "Test Pass Rate",
        format_percentage(
            summary["test_pass_rate"]
        )
    )

    st.metric(
        "Citation Coverage",
        format_percentage(
            summary["citation_coverage"]
        )
    )

    if summary["system_errors"]:

        st.error(
            f'System errors: {summary["system_errors"]}'
        )

    st.caption(
        "Exact match and citation page precision are "
        "automated baseline metrics, not complete measures "
        "of semantic correctness or claim support."
    )

    st.divider()

    st.subheader("Evaluation Results")

    result_df = pd.DataFrame(results)

    passed = int(result_df["passed"].sum())

    failed = len(result_df) - passed

    chart_data = pd.DataFrame({
        "Result": ["Passed", "Failed"],
        "Count": [passed, failed]
    })

    col1, col2 = st.columns(2)

    with col1:

        fig = px.pie(
            chart_data,
            names="Result",
            values="Count",
            color="Result",
            color_discrete_map={
                "Passed": "#16A34A",
                "Failed": "#DC2626"
            },
            hole=0.5,
            title="Test Results"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = px.bar(
            result_df,
            x="id",
            y="latency_ms",
            title="Response Latency by Question",
            labels={
                "id": "Question",
                "latency_ms": "Latency (ms)"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.dataframe(
        result_df[
            [
                "id",
                "question",
                "status",
                "answer_match",
                "citation_page_precision",
                "refusal_correct",
                "latency_ms",
                "passed"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Detailed Answer Analysis")

    for result in results:

        label = (
            "PASS" if result["passed"] else "FAIL"
        )

        with st.expander(
            f'{result["id"]} | {label} | '
            f'{result["question"]}'
        ):

            st.markdown("**Expected Answer**")

            st.write(result["expected_answer"])

            st.markdown("**Generated Answer**")

            st.write(result["generated_answer"])

            st.markdown("**Citations**")

            st.json(result["citations"])

            st.write(
                "Status:", result["status"]
            )

            st.write(
                "Latency:",
                result["latency_ms"],
                "ms"
            )

    st.download_button(
        "Download Evaluation Report",
        data=json.dumps(
            output,
            indent=4,
            ensure_ascii=False
        ),
        file_name="evaluation_results.json",
        mime="application/json"
    )
