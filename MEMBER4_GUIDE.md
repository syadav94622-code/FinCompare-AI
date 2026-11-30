# Member 4 — Generation and Citation Engineering

Copy `generation/`, `tests/test_generation.py`, `demo_generation.py` and `requirements-generation.txt` into the team repository. Merge the variables from `generation.env.example` into the team's `.env.example` and local `.env`. Never commit the real `.env`.

Install: `python -m pip install -r requirements-generation.txt`

Offline tests: `python -m pytest tests/test_generation.py -q`

Live smoke test: `python demo_generation.py` (set a valid Gemini API key and a model accessible to your account first). The included fixture is synthetic, not annual-report evidence. The script exercises one answerable and one unanswerable question. A fallback is not evidence that the API worked.

Interface: `from generation.answer_generator import generate_answer`; call `generate_answer(question, retrieved_chunks)`.

Required chunk fields: `chunk_id` (or `id`), `company`, `fiscal_year` (or `year`), `report` (or `report_title`), `page` (positive integer, one-based PDF page), `text`. Optional: `source_url` (or `url`), retrieval `score`. All identifiers must be unique and stable. Use a bounded set of retrieved chunks. Output fields: `status`, `answer`, `citations`, `mode`, `latency_ms`. Status values: `answered`, `partial`, `not_found`, `fallback`, `error`. Citation list order matches [1], [2] etc. Each citation contains original metadata and a quote. Treat output as text, not executable HTML.

`not_found` means the question was not supported by retrieved evidence, not proof of absence from every page. `fallback` provides related excerpts rather than an asserted answer. `error` represents invalid inputs or failure with no usable fallback. Distinguish them in the UI and evaluation.

Validation checks IDs, normalized verbatim quotations, presence of citations, and numeric literal consistency. This does NOT establish semantic entailment, correct company attribution, unit consistency, or citation coverage for every requested company. Manually test against original PDF pages, especially tables and multi-company comparisons. The strict number check can reject valid reformatted or calculated numbers; use Member 2's verified analytics for calculations. No arbitrary similarity threshold is assumed. Do not report fabricated accuracy or live test results.

AI assistant disclosure: ChatGPT supplied initial module and synthetic unit tests; team members should review the code, test the actual API and report evidence, and record real changes and failed attempts. SDK reference: https://googleapis.github.io/python-genai/ .
