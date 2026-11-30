
from pathlib import Path

import pymupdf
import streamlit as st


# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Annual report locations
PDF_FILES = {
    "TCS": BASE_DIR / "data" / "TCS_2025_26.pdf",
    "Infosys": BASE_DIR / "data" / "Infosys_2025_26.pdf",
    "HCLTech": BASE_DIR / "data" / "HCLTech_2025_26.pdf"
}


def render_evidence_viewer():

    st.title("Original PDF Evidence Viewer")

    st.caption(
        "Verify information directly from the original annual reports."
    )

    # Initialize selected company
    if st.session_state.get("evidence_company") not in PDF_FILES:
        st.session_state["evidence_company"] = "TCS"

    company = st.selectbox(
        "Select Company",
        list(PDF_FILES.keys()),
        key="evidence_company"
    )

    pdf_path = PDF_FILES[company]

    # Check whether PDF exists
    if not pdf_path.exists():

        st.warning(f"Annual report for {company} is not available.")

        st.code(str(pdf_path))

        return

    try:

        with pymupdf.open(pdf_path) as document:

            total_pages = len(document)

            if total_pages == 0:
                st.warning("The PDF contains no pages.")
                return

            col1, col2, col3 = st.columns(3)

            col1.metric("Company", company)
            col2.metric("Fiscal Year", "2025-26")
            col3.metric("Total Pages", total_pages)

            st.divider()

            # Automatic citation page selection
            page_key = f"page_{company}"

            if page_key not in st.session_state:
                st.session_state[page_key] = 1

            # Ensure selected page is within valid range
            selected_page = int(st.session_state[page_key])

            if selected_page < 1 or selected_page > total_pages:
                st.warning(
                    "Requested page is outside the PDF page range."
                )
                st.session_state[page_key] = 1

            page_number = st.number_input(
                "Enter PDF Page Number",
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

            # Convert 1-based page number to 0-based index
            page = document.load_page(int(page_number) - 1)

            matrix = pymupdf.Matrix(zoom, zoom)

            pixmap = page.get_pixmap(matrix=matrix)

            image_bytes = pixmap.tobytes("png")

            st.subheader(f"{company} | PDF Page {page_number}")

            image_tab, text_tab = st.tabs([
                "Original PDF Page",
                "Extracted Text"
            ])

            with image_tab:

                st.image(
                    image_bytes,
                    use_container_width=True
                )

            with text_tab:

                extracted_text = page.get_text()

                if extracted_text.strip():
                    st.text(extracted_text)
                else:
                    st.info("No extractable text on this page.")

            st.divider()

            st.download_button(
                label="Download Original Annual Report",
                data=pdf_path.read_bytes(),
                file_name=pdf_path.name,
                mime="application/pdf"
            )

    except Exception as error:

        st.error(f"Unable to open PDF: {error}")
