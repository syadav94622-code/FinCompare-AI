from pathlib import Path
import re
import json
import csv
import pymupdf

# ---------------- PATHS ----------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_ROOT / "data" / "reports"
CHUNKS_FILE = PROJECT_ROOT / "data" / "chunks.jsonl"
SOURCES_FILE = PROJECT_ROOT / "data" / "sources.csv"

# ---------------- CONFIGURATION ----------------
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150

reports = {
    "TCS": "TCS_FY26.pdf",
    "Infosys": "Infosys_FY26.pdf",
    "HCLTech": "HCLTech_FY26.pdf",
}


# ---------------- TEXT CLEANING ----------------
def clean_text(text):
    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Normalize excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# ---------------- CHUNKING ----------------
def create_chunks(text, chunk_size=CHUNK_SIZE,
                 overlap=CHUNK_OVERLAP):

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


# ---------------- MAIN INGESTION ----------------
def main():

    all_chunks = []
    source_records = []

    print("Starting Annual Report Ingestion...\n")

    for company, filename in reports.items():

        pdf_path = REPORT_DIR / filename

        print("=" * 60)
        print(f"Company: {company}")

        if not pdf_path.exists():
            print(f"PDF NOT FOUND: {filename}")
            continue

        doc = pymupdf.open(pdf_path)

        total_pages = len(doc)
        extracted_pages = 0
        total_characters = 0
        company_chunks = 0

        # Process every page
        for page_index in range(total_pages):

            page = doc[page_index]

            # Extract text
            raw_text = page.get_text("text")

            # Clean text
            text = clean_text(raw_text)

            # Skip empty pages
            if not text:
                continue

            extracted_pages += 1
            total_characters += len(text)

            # Create chunks page by page
            page_chunks = create_chunks(text)

            for chunk_index, chunk_text in enumerate(page_chunks):

                chunk_record = {
                    "chunk_id": f"{company}_p{page_index + 1}_c{chunk_index + 1}",
                    "company": company,
                    "fiscal_year": "FY2026",
                    "report_id": f"{company}_FY26",
                    "source_file": filename,
                    "pdf_page": page_index + 1,
                    "chunk_index": chunk_index,
                    "text": chunk_text
                }

                all_chunks.append(chunk_record)
                company_chunks += 1

        doc.close()

        # Source registry record
        source_records.append({
            "company": company,
            "fiscal_year": "FY2026",
            "report_id": f"{company}_FY26",
            "source_file": filename,
            "total_pages": total_pages,
            "extracted_pages": extracted_pages,
            "empty_pages": total_pages - extracted_pages,
            "total_characters": total_characters,
            "total_chunks": company_chunks
        })

        print(f"Total pages       : {total_pages}")
        print(f"Pages extracted  : {extracted_pages}")
        print(f"Empty pages      : {total_pages - extracted_pages}")
        print(f"Characters       : {total_characters:,}")
        print(f"Chunks created   : {company_chunks:,}")

    # ---------------- SAVE CHUNKS JSONL ----------------
    with open(CHUNKS_FILE, "w", encoding="utf-8") as f:

        for record in all_chunks:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    # ---------------- SAVE SOURCES CSV ----------------
    source_fields = [
        "company",
        "fiscal_year",
        "report_id",
        "source_file",
        "total_pages",
        "extracted_pages",
        "empty_pages",
        "total_characters",
        "total_chunks"
    ]

    with open(SOURCES_FILE, "w", newline="", encoding="utf-8") as f:

        writer = csv.DictWriter(f, fieldnames=source_fields)
        writer.writeheader()
        writer.writerows(source_records)

    # ---------------- FINAL SUMMARY ----------------
    print("\n" + "=" * 60)
    print("INGESTION COMPLETED")
    print(f"Companies processed : {len(source_records)}")
    print(f"Total chunks      : {len(all_chunks):,}")
    print(f"Chunks saved to  : {CHUNKS_FILE}")
    print(f"Sources saved to  : {SOURCES_FILE}")


if __name__ == "__main__":
    main()