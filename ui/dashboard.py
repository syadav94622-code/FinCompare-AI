
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent.parent

METRICS_FILE = BASE_DIR / "Storage" / "financial_metrics.csv"

REQUIRED_COLUMNS = [
    "company",
    "fiscal_year",
    "metric",
    "value",
    "unit",
    "page",
    "report",
    "basis"
]

COMPANIES = ["TCS", "Infosys", "HCLTech"]

COMPANY_COLORS = {
    "TCS": "#2563EB",
    "Infosys": "#10B981",
    "HCLTech": "#8B5CF6"
}


def load_original_financial_data():
    path = BASE_DIR / "Storage" / "financial_metrics.csv"

    if not path.exists():
        return None

    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()

    mapping = {
        "financial_year": "fiscal_year",
        "normalized_value": "value",
        "normalized_unit": "unit",
        "pdf_page": "page"
    }

    df = df.rename(columns={
        k: v for k, v in mapping.items()
        if k in df.columns and v not in df.columns
    })

    if "report" not in df.columns:
        df["report"] = "Not specified"

    if "basis" not in df.columns:
        df["basis"] = "Not specified"

    if "verified" in df.columns:
        df = df[
            df["verified"].astype(str).str.strip()
            .str.lower().isin(["yes", "true", "1"])
        ].copy()

    return df


def render_dashboard():

    st.title("Financial Comparison Dashboard")

    st.caption(
        "Compare financial and operational performance "
        "using original annual report data."
    )

    try:
        df = load_financial_data()

    except Exception as error:
        st.error(f"Unable to load financial data: {error}")
        return

    if df is None:

        st.warning(
            "Financial data is not available yet. "
            "Awaiting verified metrics from the analytics module."
        )

        st.code(str(METRICS_FILE))

        return

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:

        st.error(
            f"Missing required columns: {missing_columns}"
        )

        return

    if df.empty:

        st.info("No financial metrics are available yet.")

        return

    df["value"] = pd.to_numeric(
        df["value"],
        errors="coerce"
    )

    df = df.dropna(subset=["value"])

    df = df[df["company"].isin(COMPANIES)]

    if df.empty:
        st.warning("No usable financial data is available.")
        return

    # Dashboard filters
    col1, col2 = st.columns(2)

    with col1:

        fiscal_year = st.selectbox(
            "Fiscal Year",
            sorted(df["fiscal_year"].unique()),
            key="financial_year"
        )

    year_data = df[
        df["fiscal_year"] == fiscal_year
    ]

    with col2:

        metric = st.selectbox(
            "Select Metric",
            sorted(year_data["metric"].unique()),
            key="financial_metric", index=sorted(year_data["metric"].unique()).index("revenue") if "revenue" in year_data["metric"].values else 0
        )

    filtered = year_data[
        year_data["metric"] == metric
    ].copy()

    basis = st.selectbox(
        "Reporting Basis",
        sorted(filtered["basis"].unique()),
        key="financial_basis"
    )

    filtered = filtered[
        filtered["basis"] == basis
    ]

    selected_companies = st.multiselect(
        "Select Companies",
        COMPANIES,
        default=COMPANIES
    )

    filtered = filtered[
        filtered["company"].isin(selected_companies)
    ]

    if filtered.empty:

        st.warning("No matching financial data found.")

        return

    # Prevent invalid unit comparisons
    units = filtered["unit"].unique()

    if len(units) != 1:

        st.error(
            "The selected values have inconsistent units. "
            "Normalize them before comparison."
        )

        return

    # Prevent duplicate company values
    if filtered["company"].duplicated().any():

        st.error(
            "Multiple values exist for the same company "
            "and metric. Verify the analytics data."
        )

        return

    unit = units[0]

    missing_companies = [
        company for company in selected_companies
        if company not in filtered["company"].values
    ]

    if missing_companies:

        st.warning(
            "Data unavailable for: "
            + ", ".join(missing_companies)
        )

    st.divider()

    # Company KPI cards
    st.subheader(f"{metric} Comparison")

    columns = st.columns(len(filtered))

    for col, (_, row) in zip(
        columns,
        filtered.iterrows()
    ):

        col.metric(
            row["company"],
            f'{row["value"]:,.2f} {unit}'
        )

        col.caption(
            f'PDF Page: {row["page"]}'
        )

    # Interactive bar chart
    fig = px.bar(
        filtered,
        x="company",
        y="value",
        color="company",
        color_discrete_map=COMPANY_COLORS,
        text_auto=",.2f",
        hover_data=[
            "unit",
            "fiscal_year",
            "page",
            "report",
            "basis"
        ],
        title=f"{metric} — FY {fiscal_year}"
    )

    fig.update_layout(
        showlegend=True,
        xaxis_title="Company",
        yaxis_title=f"{metric} ({unit})",
        height=450
    )

    fig.update_traces(
        textposition="outside", width=0.45, cliponaxis=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        f"Reporting basis: {basis} | Unit: {unit}"
    )

    st.divider()

    # Source traceability table
    st.subheader("Financial Data and Sources")

    st.dataframe(
        filtered[REQUIRED_COLUMNS],
        use_container_width=True,
        hide_index=True
    )

    # Open original evidence
    st.subheader("Verify Original Evidence")

    for _, row in filtered.iterrows():

        company = row["company"]

        try:
            page_value = float(row["page"])

            if page_value < 1 or not page_value.is_integer():
                raise ValueError("Invalid PDF page")

            page = int(page_value)

        except (ValueError, TypeError, OverflowError):

            st.warning(
                f"Invalid source page for {company}"
            )

            continue

        def open_source(c=company, p=page):

            st.session_state["evidence_company"] = c

            st.session_state[f"page_{c}"] = p

            st.session_state["navigation"] = "Evidence Viewer"

        st.button(
            f"View {company} — PDF Page {page}",
            key=f"financial_source_{company}_{page}",
            on_click=open_source
        )

    # Download selected financial data
    st.download_button(
        label="Download Comparison Data",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="financial_comparison.csv",
        mime="text/csv"
    )


def load_financial_data():
    from src.document_manager import uploaded_reports

    df = load_original_financial_data()

    if df is None:
        return None

    for company, year in uploaded_reports():
        df = df[
            ~(
                (df["company"] == company)
                & (df["fiscal_year"] == year)
            )
        ]

    return df
