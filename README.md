# FinCompare-AI
AI-powered annual report comparison and evaluation platform.
FinCompare-AI
Report-grounded financial intelligence for Indian IT companies
HCLTech AI Hackathon | NIT Kurukshetra | 30 November 2026
Use Case 2 — IT Companies in India
1. Problem and objective
Comparing annual reports manually is slow and can lead to inconsistent conclusions. FinCompare-AI compares TCS, Infosys and HCLTech using their FY2025–26 annual reports, providing comparable financial metrics, natural-language question answering and traceable evidence. It is intended for researchers, job seekers and business analysts, not for investment advice or stock-price prediction.
2. Challenge requirements
Requirement	Implementation
R1: At least one comparison chart	Streamlit/Plotly dashboard with revenue, owner-attributable net profit, revenue growth and calculated net profit margin; fiscal year, units and source pages are retained.
R2: Report-only question answering	BM25+ and semantic retrieval, Gemini generation with citation validation, deterministic employee-table extraction, and explicit refusal for unsupported requests.
Evidence traceability	Company, report ID, PDF page, chunk ID and supporting quotation; original PDF viewer.
Demo	Three answerable and two unanswerable example questions are listed below.


The implementation is designed to satisfy R1 and R2; not all end-to-end scenarios have been verified.
3. Features and architecture
- Financial dashboard: like-for-like comparisons in INR crore or percentages.
- AI assistant: report-grounded answers, partial answers and explicit unavailable-information responses.
- Evidence viewer: original PDF page image and extracted text.
- Administrator portal: password-protected PDF upload and processing; published uploads are held in shared server memory.
- Evaluation dashboard: exact match, citation page precision, evidence recall, refusal accuracy, latency and pass rate.
```mermaid
flowchart TD
    A[Annual report PDFs] --> B[PyMuPDF extraction]
    B --> C[Page-aware chunks and metadata]
    B --> D[Curated financial metrics CSV]
    D --> E[Comparison dashboard]
    Q[User question] --> F[Scope and intent checks]
    F -->|Unsupported request| G[Not available response]
    F -->|Supported employee comparison| H[Deterministic table extraction]
    F -->|Other report questions| I[BM25+ and MiniLM retrieval]
    C --> H
    C --> I
    I --> J[FAISS or NumPy similarity and rank fusion]
    J --> K[Gemini generation and citation validation]
    K --> L[Answer, partial result or labelled fallback]
    H --> L
    L --> M[Original PDF evidence viewer]
    N[Authenticated admin upload] --> B
    N --> O[Shared in-memory report store]
    O --> C
```
4. Technology stack
Python, Streamlit, Pandas, Plotly, PyMuPDF, rank-bm25 (BM25Plus), Sentence Transformers (sentence-transformers/all-MiniLM-L6-v2), NumPy, optional FAISS (faiss-cpu), Google Gemini, python-dotenv and pytest. Semantic search uses normalized vectors and inner-product similarity; hybrid retrieval combines keyword and semantic rankings using reciprocal rank fusion.
5. Source register
All three reports cover the fiscal year ended 31 March 2026. The expected source is the company's official investor-relations annual report (or an exchange-filed copy). The original direct download URLs and download dates were not retained in the available source register; complete those fields from the actual download history before final assessment. The local filenames and page counts below are recorded by the ingestion pipeline, not proof of the original download origin.
Company	Report title	Fiscal year	Local PDF	Original download URL	Download date
TCS	Integrated Annual Report 2025–26	FY2026	TCS_FY26.pdf	Pending confirmation	Pending confirmation
Infosys	Integrated Annual Report 2025–26	FY2026	Infosys_FY26.pdf	Pending confirmation	Pending confirmation
HCLTech	Integrated Annual Report 2025–26	FY2026	HCLTech_FY26.pdf	Pending confirmation	Pending confirmation


The machine-readable register is data/sources.csv. PDF page numbers are one-based physical PDF pages, which can differ from printed report page numbers.
Company	PDF pages	Extracted pages	Chunks
TCS	360	360	1,190
Infosys	383	382	1,373
HCLTech	462	462	1,482
Total	1,205	1,204	4,045


Baseline ingestion uses 1,200-character chunks with 150-character overlap. One page had no extracted text.
6. Financial comparison (R1)
Metric	TCS	Infosys	HCLTech
Revenue (INR crore)	267,021	178,650	130,144
Net profit attributable to owners (INR crore)	52,820	29,440	16,642
Revenue growth (INR, YoY)	4.6%	9.6%	11.2%
Net profit margin (calculated)	19.78%	16.48%	12.79%


Revenue evidence: TCS PDF p.58, Infosys p.287, HCLTech p.115. Net profit evidence: TCS p.58, Infosys p.16, HCLTech p.115. Growth evidence: TCS p.58, Infosys p.81, HCLTech p.115. Margins use owner-attributable profit divided by revenue; these are not operating margins. Figures were checked against extracted report text; original page image verification remains a recommended final check. Adjusted and unadjusted operating margins are not treated as interchangeable.
7. Setup and run steps
Clone the repository and open its root directory:
git clone https://github.com/syadav94622-code/FinCompare-AI.git
cd FinCompare-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
Use a Python version compatible with the dependencies. FAISS is optional; install faiss-cpu only if supported by the environment. NumPy provides the fallback. On Linux/macOS activate using source .venv/bin/activate.

Edit .env locally to configure GEMINI_API_KEY, GEMINI_MODEL and ADMIN_PASSWORD using valid credentials and the model supported by your account. Never commit .env or real credentials. If the original PDFs are not included in the clone, obtain the official reports and place them in data/reports/ using the filenames above. To regenerate baseline chunks and metadata, run:
python -m src.ingest
Launch the app:
python -m streamlit run app.py
Open http://localhost:8501. Use the sidebar to navigate between the financial dashboard, AI assistant, evidence viewer, admin portal and AI evaluation. To publish a report, authenticate in Admin Portal, select its company and FY2026, upload the PDF and choose Process and Publish. New uploads replace the active company/year report in memory; they are not permanent. Do not reuse citations from a replaced report.
8. Demonstration questions (R2)
Question	Expected behaviour / evidence
Compare the employee count of all three companies.	Total employees: TCS 617,437 (p.108), Infosys 352,095 (p.143), HCLTech 237,098 (p.216); includes non-permanent employees.
What is the consolidated revenue of TCS?	INR 267,021 crore, p.58.
What is the net profit attributable to owners of Infosys?	INR 29,440 crore, p.16.
What will HCLTech's share price be in 2030?	Explicit refusal; prediction is outside report scope.
What was the revenue of TCS in FY2035?	Explicit refusal; fiscal year unavailable.


These are demo targets, not a claim that every question passed the final chatbot. Revenue and profit are supported by the extracted data, but general RAG retrieval/generation can still fail to find the correct passage. The future-price refusal was reported working; unavailable-year tests were observed directly.
9. Testing and evaluation
python -m pytest tests/ -q
python -u -c "from evaluation.evaluate import run_evaluation; from ui.chatbot import run_pipeline; import json; print(json.dumps(run_evaluation(run_pipeline,save=False)['summary'],indent=2))"
The evaluator uses manually verified ground-truth items and reports exact-match and citation metrics. Exact match is a baseline, not a full semantic correctness measure. A fallback excerpt is not a verified answer, and system errors must not be counted as correct refusals.

Observed unavailable-year tests:
Question	Status	Citations	Latency
TCS revenue FY2035	not_found	0	144.74 ms
Infosys net profit FY2040	not_found	0	37.27 ms
HCLTech employee count FY2045	not_found	0	37.70 ms


Refusal accuracy on these three cases: 100% (3/3); mean latency 73.24 ms. This is not overall chatbot accuracy. Final regression tests and complete evaluation results are not confirmed.
10. Repository layout
FinCompare-AI/
├── app.py                     # Streamlit entry point
├── src/                       # Ingestion, retrieval, document manager, evidence viewer
├── ui/                        # Dashboard, chatbot, admin portal
├── generation/                # Gemini, citation validation, fallback and refusal
├── Analytics/                 # Financial analytics modules
├── Storage/financial_metrics.csv
├── data/                      # Reports, chunks and source register
├── evaluation/                # Ground truth, evaluator and dashboard
├── tests/                     # Automated tests
├── requirements.txt
├── .env.example
├── README.md
└── REPORT.md                  # Separate challenge report
11. Team contributions
The following role-based descriptions reflect the known team allocation and integration work. Replace role labels with the actual member names and have each member confirm their three sentences before submission.

Member 1 — Document Processing. Implemented the PDF text extraction and page-aware chunking pipeline. Produced structured JSONL chunks and a source register with report and page metadata. Provided the document corpus consumed by the retrieval and evidence components.

Member 2 — Financial Analytics. Developed the financial analytics modules and metric storage schema. Contributed the data normalization and validation structure for comparable financial measures. Coordinated integration of the financial dataset with the comparison dashboard, whose final values were populated during integration.

Member 3 — Information Retrieval. Developed keyword and semantic retrieval over the annual report corpus. Implemented BM25+, MiniLM embeddings, FAISS search and reciprocal rank fusion improvements. Preserved report and page metadata in retrieved records so downstream answers can cite their evidence.

Member 4 — Generative AI and Citations. Developed the Gemini-based answer-generation pipeline and evidence-oriented prompts. Implemented structured response validation, supporting quotations and citation handling. Contributed refusal and extractive fallback mechanisms for unavailable evidence or generation failures.

Member 5 — AI Evaluation and Application. Integrated the Streamlit application, financial dashboard, AI assistant, administrator portal and original PDF evidence viewer. Developed ground-truth evaluation, citation and refusal metrics, latency reporting and deterministic employee comparison integration. Coordinated repository integration, debugging, dependency compatibility fixes and the final merge and push.
12. Record of failed attempts and corrective actions
Failed attempt / issue	Corrective action	Outcome
Financial dashboard showed no data or a single bar	Populated the normalized CSV from report evidence with comparable metrics for all three companies	Three-company data prepared; final UI verification should be repeated
Employee queries retrieved accounting/benefit policies	Added deterministic employee-table extraction and normalized irregular number spacing	Infosys and HCLTech verified in CLI output; final TCS execution output not retained
Gemini API failures and invalid quotations	Retained citation validation and labelled extractive fallback	Prevents treating unvalidated text as a verified answer; API reliability remains a limitation
Unavailable fiscal years triggered slow model loading	Fixed double-escaped regular expression and added scope checks	Three refusal cases passed
Future share-price queries triggered unnecessary RAG	Added prediction-scope refusal	Reported working
Remote retrieval merge conflict	Combined team retrieval changes with dynamic document loading	Merge committed and pushed
FAISS unavailable for the local Python version	Made FAISS optional and added NumPy exact similarity fallback	Hybrid search completed; top results still need relevance improvement


13. AI-assistant disclosure, assumptions and limitations
ChatGPT assisted with architecture planning, code drafts, PowerShell integration commands, debugging, tests and documentation. Outputs were checked against extracted annual-report evidence, terminal results and Git status where available; not all proposed changes received end-to-end verification. The project uses open-source library interfaces and model documentation rather than claiming original implementations of BM25, MiniLM or vector indexing.

Assumptions: reports are machine-readable, cover the same fiscal period, and comparable headline figures use consistent units and reporting scope. No news, broker notes or live market data are used as answer evidence. Share-price prediction and investment advice are out of scope.

Known limitations: multi-column PDF extraction can distort tables; the first semantic search is slow; general retrieval can miss relevant pages; numeric quotation validation does not prove semantic entailment. Admin authentication is prototype-level, new uploads disappear at server restart, and replacement reports require fresh financial metric extraction. Public web deployment, complete regression testing, complete evaluation and admin upload end-to-end verification remain unconfirmed. Original report download URLs/dates and team member names must be completed from team records.
14. Submission
Repository: https://github.com/syadav94622-code/FinCompare-AI

Last confirmed integration commit: 1e3e445 (merge with optional FAISS and NumPy fallback). The repository also contains the separate REPORT.md challenge deliverable; its word count and content should be checked against the student brief. The commit is a recorded integration milestone, not proof of compliance with the original code-freeze deadline.

## 🚀 Live Demo

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-red?style=for-the-badge&logo=streamlit)](https://fincompare-ai.streamlit.app/)

**Access the live application:** https://fincompare-ai.streamlit.app/

No local installation is required to access the deployed application.