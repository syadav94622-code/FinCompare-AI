from src.document_manager import uploaded_reports

from pathlib import Path

import pandas as pd
import pymupdf
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent.parent

REPORTS_DIR = BASE_DIR / "data" / "reports"

SOURCES_FILE = BASE_DIR / "data" / "sources.csv"


def render_evidence_viewer():

    st.title("Original PDF Evidence Viewer")

    st.caption(
        "Verify information directly from original annual reports."
    )

    if not SOURCES_FILE.exists():
        st.error("Source register is unavailable.")
        return

    sources = pd.read_csv(SOURCES_FILE)

    companies = sources["company"].unique().tolist()

    if not companies:
        st.warning("No registered reports found.")
        return

    if st.session_state.get("evidence_company") not in companies:

        st.session_state["evidence_company"] = companies[0]

    company = st.selectbox(
        "Select Company",
        companies,
        key="evidence_company"
    )

    source = sources[
        sources["company"] == company
    ].iloc[0]

    memory_report = uploaded_reports().get(
        (company, source["fiscal_year"])
    )

    if memory_report:
        source = memory_report

    pdf_path = REPORTS_DIR / source["source_file"]

    if not memory_report and not pdf_path.exists():

        st.error(f"PDF not found: {pdf_path.name}")

        st.code(str(pdf_path))

        return

    try:

        pdf_data = (
            memory_report["pdf_bytes"]
            if memory_report
            else pdf_path.read_bytes()
        )

        with pymupdf.open(
            stream=pdf_data,
            filetype="pdf"
        ) as document:

            total_pages = len(document)

            if total_pages == 0:
                st.warning("The PDF contains no pages.")
                return

            col1, col2, col3 = st.columns(3)

            col1.metric("Company", company)

            col2.metric(
                "Fiscal Year",
                source["fiscal_year"]
            )

            col3.metric("PDF Pages", total_pages)

            st.caption(
                f'Report ID: {source["report_id"]}'
            )

            if total_pages != int(source["total_pages"]):

                st.warning(
                    "PDF page count differs from the source "
                    "register. Verify that the correct report "
                    "version is being used."
                )

            st.divider()

            page_key = f"page_{company}"

            if page_key not in st.session_state:

                st.session_state[page_key] = 1

            selected_page = int(
                st.session_state[page_key]
            )

            if not 1 <= selected_page <= total_pages:

                st.warning("Invalid requested PDF page.")

                st.session_state[page_key] = 1

            page_number = st.number_input(
                "PDF Page Number",
                min_value=1,
                max_value=total_pages,
                step=1,
                key=page_key
            )

            zoom = st.slider(
                "Page Zoom",
                min_value=1.0,
                max_value=3.0,
                value=1.5,
                step=0.5
            )

            page = document.load_page(
                int(page_number) - 1
            )

            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(zoom, zoom)
            )

            st.subheader(
                f"{company} | PDF Page {page_number}"
            )

            image_tab, text_tab = st.tabs([
                "Original PDF Page",
                "Extracted Text"
            ])

            with image_tab:

                st.image(
                    pixmap.tobytes("png"),
                    use_container_width=True
                )

            with text_tab:

                text = page.get_text()

                if text.strip():
                    st.text(text)
                else:
                    st.info("No extractable text.")

            st.download_button(
                "Download Original Annual Report",
                data=pdf_data,
                file_name=pdf_path.name,
                mime="application/pdf"
            )

    except Exception as error:

        st.error(f"Unable to open PDF: {error}")
