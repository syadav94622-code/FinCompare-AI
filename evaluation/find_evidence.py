
from pathlib import Path
import pymupdf


BASE_DIR = Path(__file__).resolve().parent.parent

PDF_FILES = {
    "TCS": BASE_DIR / "data" / "TCS_2025_26.pdf",
    "Infosys": BASE_DIR / "data" / "Infosys_2025_26.pdf",
    "HCLTech": BASE_DIR / "data" / "HCLTech_2025_26.pdf"
}


def find_evidence(company, keyword):

    pdf_path = PDF_FILES[company]

    if not pdf_path.exists():
        print("PDF not found:", pdf_path)
        return

    results = 0

    with pymupdf.open(pdf_path) as document:

        for index, page in enumerate(document):

            text = page.get_text()

            position = text.lower().find(keyword.lower())

            if position != -1:

                start = max(0, position - 150)

                end = min(
                    len(text),
                    position + len(keyword) + 400
                )

                print("\n" + "=" * 60)

                print("Company:", company)

                print("PDF Page:", index + 1)

                print("=" * 60)

                print(text[start:end])

                results += 1

    print("\nTotal matching pages:", results)


if __name__ == "__main__":

    print("Available companies: TCS, Infosys, HCLTech")

    company_input = input("Enter company: ").strip()

    company = next(
        (
            name for name in PDF_FILES
            if name.lower() == company_input.lower()
        ),
        None
    )

    if company is None:

        print("Invalid company name.")

    else:

        keyword = input("Enter search keyword: ").strip()

        if keyword:

            find_evidence(company, keyword)

        else:

            print("Keyword cannot be empty.")
