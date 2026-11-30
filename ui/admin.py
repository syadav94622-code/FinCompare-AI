from src.document_manager import upload_report, uploaded_reports
import streamlit as st
import os
import hmac
from dotenv import load_dotenv

load_dotenv()

def render_admin():

    st.title("Administrator Portal")
    st.caption("Private document management interface")

    password = os.getenv("ADMIN_PASSWORD")

    if not password:
        st.error("Administrator password is not configured.")
        return

    if not st.session_state.get("admin_authenticated", False):

        with st.form("admin_login"):

            entered = st.text_input(
                "Administrator Password",
                type="password"
            )

            login = st.form_submit_button("Login")

        if login:

            if hmac.compare_digest(
                entered.encode("utf-8"),
                password.encode("utf-8")
            ):
                st.session_state["admin_authenticated"] = True
                st.rerun()

            else:
                st.error("Invalid administrator password.")

        return

    st.success("Administrator authenticated")

    if st.button("Logout"):
        st.session_state["admin_authenticated"] = False
        st.rerun()

    st.divider()
    st.subheader("Upload Annual Report")

    company = st.selectbox(
        "Company",
        ["TCS", "Infosys", "HCLTech"]
    )

    fiscal_year = st.selectbox(
        "Fiscal Year",
        ["FY2026"]
    )

    uploaded = st.file_uploader(
        "Select annual report PDF",
        type=["pdf"]
    )

    if uploaded:

        st.write("File:", uploaded.name)

        if st.button("Process and Publish", type="primary"):

            if not st.session_state.get("admin_authenticated"):
                st.error("Authentication required.")
                return

            try:
                with st.spinner("Processing annual report..."):

                    report = upload_report(
                        company,
                        fiscal_year,
                        uploaded.getvalue()
                    )

                st.success("Report published successfully.")

                col1, col2 = st.columns(2)

                col1.metric("PDF Pages", report["total_pages"])
                col2.metric("Searchable Chunks", report["total_chunks"])

            except Exception as exc:
                st.error(f"Unable to process report: {exc}")

    st.divider()
    st.subheader("Reports Uploaded in This Server Session")

    for report in uploaded_reports().values():

        st.write(
            report["company"],
            report["fiscal_year"],
            "| Pages:", report["total_pages"],
            "| Chunks:", report["total_chunks"]
        )

    st.warning(
        "Uploaded documents are stored in server memory "
        "and will be lost when the server restarts."
    )
