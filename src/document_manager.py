import streamlit as st
import pymupdf
import hashlib
from threading import RLock
from src.ingest import clean_text, create_chunks


@st.cache_resource
def document_store():
    return {"reports": {}, "lock": RLock()}


def upload_report(company, fiscal_year, pdf_bytes):

    digest = hashlib.sha256(pdf_bytes).hexdigest()[:12]
    report_id = f"{company}_{fiscal_year}_{digest}"
    chunks = []

    with pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    ) as doc:

        if doc.needs_pass:
            raise ValueError("Encrypted PDFs are not supported.")

        total_pages = len(doc)

        for index, page in enumerate(doc):

            text = clean_text(page.get_text("text"))

            for i, part in enumerate(create_chunks(text)):

                chunks.append({
                    "chunk_id": f"{report_id}_p{index+1}_c{i+1}",
                    "company": company,
                    "fiscal_year": fiscal_year,
                    "report_id": report_id,
                    "source_file": report_id + ".pdf",
                    "pdf_page": index + 1,
                    "chunk_index": i,
                    "text": part
                })

    if not chunks:
        raise ValueError("No extractable text found in PDF.")

    record = {
        "company": company,
        "fiscal_year": fiscal_year,
        "report_id": report_id,
        "source_file": report_id + ".pdf",
        "total_pages": total_pages,
        "total_chunks": len(chunks),
        "pdf_bytes": pdf_bytes,
        "chunks": chunks
    }

    store = document_store()

    with store["lock"]:
        store["reports"][(company, fiscal_year)] = record

    return record


def uploaded_reports():

    store = document_store()

    with store["lock"]:
        return dict(store["reports"])


def merge_uploaded_chunks(original_chunks):

    reports = uploaded_reports()

    result = [
        c for c in original_chunks
        if (c["company"], c["fiscal_year"]) not in reports
    ]

    for report in reports.values():
        result.extend(report["chunks"])

    return result
