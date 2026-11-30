from ui.admin import render_admin

import streamlit as st
from src.source_viewer import render_evidence_viewer
from ui.chatbot import render_chatbot
from ui.dashboard import render_dashboard
from evaluation.evaluation_dashboard import render_evaluation_dashboard

# Application configuration
st.set_page_config(
    page_title="FinCompare AI",
    page_icon="Financial",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar
with st.sidebar:
    st.title("FinCompare AI")
    st.caption("Annual Report Intelligence")

    st.divider()

    st.subheader("Navigation")

    page = st.radio(
        "Go to",
        [
            "Home",
            "Financial Dashboard",
            "AI Assistant",
            "Evidence Viewer", "Admin Portal",
            "AI Evaluation"
        ],
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.subheader("Companies")
    st.write("- TCS")
    st.write("- Infosys")
    st.write("- HCLTech")

    st.caption("Fiscal Year: 2025-26")

# Home Page
if page == "Home":

    st.title("FinCompare AI")

    st.subheader(
        "Intelligent Annual Report Analysis Platform"
    )

    st.write(
        "Compare and analyze Indian IT companies using "
        "financial analytics and report-grounded AI."
    )

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Companies", "3")
    col2.metric("Financial Metrics Planned", "4")
    col3.metric("Fiscal Year", "2025-26")

    st.divider()

    st.subheader("Platform Features")

    col1, col2 = st.columns(2)

    with col1:
        st.info(
            "Financial Financial Dashboard\n\n"
            "Compare financial performance across companies."
        )

        st.info(
            "Document Evidence Viewer\n\n"
            "Verify information using original annual reports."
        )

    with col2:
        st.info(
            "Chat AI Assistant\n\n"
            "Ask questions grounded in annual reports."
        )

        st.info(
            "Evaluation AI Evaluation\n\n"
            "Measure accuracy, citations and reliability."
        )

# Financial Dashboard
elif page == "Financial Dashboard":

    render_dashboard()

# AI Assistant
elif page == "AI Assistant":

    render_chatbot()

# Evidence Viewer
elif page == "Evidence Viewer":

    render_evidence_viewer()

# AI Evaluation
elif page == "AI Evaluation":

    render_evaluation_dashboard()


elif page == "Admin Portal":
    render_admin()

