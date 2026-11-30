
import time
import streamlit as st

def open_evidence(company, page):
    st.session_state["evidence_company"] = company
    st.session_state[f"page_{company}"] = int(page)
    st.session_state["navigation"] = "Evidence Viewer"


def run_pipeline(question):
    import re
    from time import perf_counter
    from src.retrieval import load_chunks
    from generation.refusal_handler import refusal

    started = perf_counter()

    from datetime import date

    q = question.lower()

    future_years = [
        int(y) for y in re.findall(r"\b(20\d{2})\b", q)
        if int(y) > date.today().year
    ]

    stock_query = re.search(
        r"\b(share price|stock price|stock value|price target)\b",
        q
    )

    prediction_query = re.search(
        r"\b(will|predict|forecast|prediction|future|expected)\b",
        q
    )

    if stock_query and (
        future_years or prediction_query
    ):
        result = refusal()
        result["answer"] = (
            "Information not available in the uploaded reports. "
            "Future share prices cannot be determined "
            "from historical annual reports."
        )
        result["retrieved_chunks"] = []
        result["retrieval_mode"] = "scope_check"
        result["latency_ms"] = round(
            (perf_counter() - started) * 1000, 2
        )
        return result


    years = re.findall(
        r"\bFY\s*(20\d{2})\b",
        question,
        re.I
    )

    if years:
        available = {
            c["fiscal_year"] for c in load_chunks()
        }

        requested = {"FY" + year for year in years}

        if requested.isdisjoint(available):
            result = refusal()
            result["retrieved_chunks"] = []
            result["latency_ms"] = round(
                (perf_counter() - started) * 1000, 2
            )
            return result

    return run_checked_pipeline(question)


def run_checked_pipeline(question):
    from time import perf_counter
    from src.employee_lookup import employee_lookup

    start = perf_counter()
    result = employee_lookup(question)

    if result is not None:
        result["latency_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )
        return result

    return run_rag_pipeline(question)


def run_rag_pipeline(question):

    start = time.perf_counter()

    try:

        from src.retrieval import search
        from generation.answer_generator import generate_answer

        companies = [
            "TCS",
            "Infosys",
            "HCLTech"
        ]

        # Identify explicitly mentioned companies
        selected_companies = [
            company for company in companies
            if company.lower() in question.lower()
        ]

        if not selected_companies:
            selected_companies = companies

        # Retrieve actual annual report evidence
        grouped_results = search(
            question=question,
            companies=selected_companies,
            fiscal_year="FY2026",
            mode="hybrid",
            top_k=3
        )

        retrieved_chunks = []

        # Convert retrieval output into generation format
        for company, chunks in grouped_results.items():

            for chunk in chunks:

                record = dict(chunk)

                record["company"] = company

                record["page"] = int(
                    chunk["pdf_page"]
                )

                record["report"] = chunk["report_id"]

                retrieved_chunks.append(record)

        # Generate report-grounded answer
        result = generate_answer(
            question,
            retrieved_chunks
        )

        # Preserve evidence for evaluation
        result["retrieved_chunks"] = retrieved_chunks

        result["retrieval_mode"] = "hybrid"

    except Exception as error:

        result = {
            "status": "error",
            "answer": f"Pipeline execution failed: {error}",
            "citations": [],
            "retrieved_chunks": [],
            "mode": "none"
        }

    # Measure complete end-to-end execution time
    result["latency_ms"] = round(
        (time.perf_counter() - start) * 1000,
        2
    )

    return result



def display_response(result,message_id):

    status = result.get("status", "error")
    answer = result.get("answer", "")
    citations = result.get("citations", [])
    mode = result.get("mode", "none")
    latency = result.get("latency_ms", 0)

    # Handle all generation statuses
    if status == "answered":
        st.success("Report-grounded answer")
        st.markdown(answer)

    elif status == "partial":
        st.warning("Only partial evidence is available.")
        st.markdown(answer)

    elif status == "not_found":
        st.warning(answer or "Not found in the reports.")

    elif status == "fallback":
        st.info("Extractive fallback response")
        st.markdown(answer)

    else:
        st.error(answer or "Unable to generate an answer.")

    # Display response metadata
    col1, col2, col3 = st.columns(3)

    col1.metric("Status", status)
    col2.metric("Mode", mode)
    col3.metric("Latency", f"{latency} ms")

    # Display citations
    if citations:

        st.markdown("### Supporting Evidence")

        for index, citation in enumerate(citations, 1):

            company = citation.get("company", "Unknown")
            report = citation.get("report", "Annual Report")
            year = citation.get("fiscal_year", "")
            page = citation.get("page", "Unknown")
            quote = citation.get("quote", "")
            chunk_id = citation.get("chunk_id", "")
            source_url = citation.get("source_url")

            with st.expander(
                f"Source {index}: {company} | PDF Page {page}"
            ):

                st.write("**Company:**", company)
                st.write("**Report:**", report)
                st.write("**Fiscal Year:**", year)
                st.write("**PDF Page:**", page)
                st.write("**Chunk ID:**", chunk_id)

                if quote:
                    st.markdown("**Supporting Quotation:**")
                    st.code(quote, language=None)

                if source_url:
                    st.markdown(
                        f"[Original Source]({source_url})"
                    )
                if company in ["TCS", "Infosys", "HCLTech"]:
                    if isinstance(page, int) and page >= 1:
                        st.button(
                            "View Original PDF Page",
                            key=f"citation_{message_id}_{index}",
                            on_click=open_evidence,
                            args=(company, page)
                        )

def render_chatbot():

    st.title("Annual Report AI Assistant")

    st.button(
        "TEST: Open TCS PDF Page 5",
        on_click=open_evidence,
        args=("TCS", 5)
    )
    
    st.caption(
        "Ask questions about TCS, Infosys and HCLTech "
        "annual reports."
    )

    st.info(
        "Answers must be grounded in the provided "
        "annual reports."
    )

    # Initialize conversation history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if st.button("Clear Conversation"):
        st.session_state.chat_history = []
        st.rerun()

    # Suggested questions
    with st.expander("Example Questions"):

        st.write("What is the consolidated revenue of TCS?")
        st.write("Compare the employee count of all three companies.")
        st.write("What is the operating margin of Infosys?")
        st.write("What will HCLTech's share price be in 2030?")

    # Display previous messages
    for message_id, message in enumerate(st.session_state.chat_history):

        with st.chat_message(message["role"]):

            if message["role"] == "user":
                st.write(message["content"])

            else:
                display_response(message["result"],message_id)

    # Receive user question
    question = st.chat_input(
        "Ask about annual reports..."
    )

    if question and question.strip():

        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):

            with st.spinner("Processing your question..."):

                result = run_pipeline(question)

            display_response(result,len(st.session_state.chat_history))

        st.session_state.chat_history.append({
            "role": "assistant",
            "result": result
        })

