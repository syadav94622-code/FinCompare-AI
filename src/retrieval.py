import json
import re
from functools import lru_cache
from pathlib import Path


PROJECT_FOLDER = Path(__file__).resolve().parents[1]
CHUNKS_FILE = PROJECT_FOLDER / "data" / "chunks.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


# 1. Read the chunks created from the annual reports.
def load_chunks():
    chunks = []

    with CHUNKS_FILE.open("r", encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def get_words(text):
    # Example: "Revenue Growth!" becomes ["revenue", "growth"].
    return re.findall(r"\w+", text.lower())


# 2. Keyword search using BM25+.
@lru_cache(maxsize=8)
def make_bm25_index(chunk_texts):
    from rank_bm25 import BM25Plus

    chunk_words = []
    for text in chunk_texts:
        chunk_words.append(get_words(text))

    if not any(chunk_words):
        return chunk_words, None

    return chunk_words, BM25Plus(chunk_words)


def search_by_keywords(question, chunk_texts, limit):
    question_words = get_words(question)
    if not question_words:
        return []

    chunk_words, index = make_bm25_index(chunk_texts)
    if index is None:
        return []

    scores = index.get_scores(question_words)
    query_words = set(question_words)
    matching_positions = []

    # Only keep chunks containing at least one word from the question.
    for position, words in enumerate(chunk_words):
        if query_words.intersection(words):
            matching_positions.append(position)

    matching_positions.sort(key=lambda pos: scores[pos], reverse=True)
    return matching_positions[:limit]


# 3. Meaning search using MiniLM and FAISS.
@lru_cache(maxsize=1)
def load_embedding_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=8)
def make_faiss_index(chunk_texts):
    import faiss

    model = load_embedding_model()
    chunk_vectors = model.encode(
        list(chunk_texts),
        normalize_embeddings=True
    )

    # Each row is one chunk. Each column is one number in its vector.
    vector_size = chunk_vectors.shape[1]
    index = faiss.IndexFlatIP(vector_size)
    index.add(chunk_vectors.astype("float32"))

    # The cache keeps this index ready for the next question.
    return index


def search_by_meaning(question_vector, chunk_texts, limit):
    index = make_faiss_index(chunk_texts)
    count = min(limit, len(chunk_texts))

    # Normalized vectors make the inner product equal cosine similarity.
    scores, positions = index.search(question_vector, count)

    # We searched for one question, so its results are in row 0.
    return positions[0].tolist()


# 4. Combine the keyword and meaning rankings.
def combine_search_results(keyword_positions, meaning_positions):
    points = {}

    for ranking in [keyword_positions, meaning_positions]:
        for rank, position in enumerate(ranking, start=1):
            if position not in points:
                points[position] = 0

            # Reciprocal rank fusion: higher ranks earn more points.
            points[position] += 1 / (60 + rank)

    return sorted(points, key=points.get, reverse=True)


# 5. Main function that Jayveer or Sahil can import.
def search(question, companies, fiscal_year, mode="hybrid", top_k=5):
    mode = mode.strip().lower()

    if mode not in ["keyword", "semantic", "hybrid"]:
        raise ValueError("Choose keyword, semantic, or hybrid.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if isinstance(companies, str):
        companies = [companies]

    results = {}
    for company in companies:
        name = company.strip()
        if name:
            results[name] = []

    if not results or not get_words(question):
        return results

    all_chunks = load_chunks()
    selected_year = fiscal_year.strip().lower()
    question_vector = None

    for company in results:
        # Filter first so each company gets its own top results.
        selected_chunks = []
        for chunk in all_chunks:
            same_company = chunk["company"].strip().lower() == company.lower()
            same_year = chunk["fiscal_year"].strip().lower() == selected_year

            if same_company and same_year and chunk["text"].strip():
                selected_chunks.append(chunk)

        if not selected_chunks:
            continue

        # Position 0 in chunk_texts refers to position 0 in selected_chunks.
        # A tuple lets Python reuse the cached index for these exact texts.
        chunk_texts = tuple(chunk["text"] for chunk in selected_chunks)

        limit = top_k
        if mode == "hybrid":
            limit = max(20, top_k)

        if mode in ["keyword", "hybrid"]:
            keyword_positions = search_by_keywords(question, chunk_texts, limit)

        if mode in ["semantic", "hybrid"]:
            # A multi-company search only needs one vector for the question.
            if question_vector is None:
                model = load_embedding_model()
                question_vector = model.encode(
                    [question],
                    normalize_embeddings=True
                ).astype("float32")

            meaning_positions = search_by_meaning(
                question_vector, chunk_texts, limit
            )

        if mode == "keyword":
            ranked_positions = keyword_positions
        elif mode == "semantic":
            ranked_positions = meaning_positions
        else:
            ranked_positions = combine_search_results(
                keyword_positions, meaning_positions
            )

        # Return original records so page numbers and report details stay attached.
        for position in ranked_positions[:top_k]:
            results[company].append(selected_chunks[position])

    return results


# 6. Run from the terminal. This section is skipped when teammates import search.
if __name__ == "__main__":
    companies = input("Companies, separated by commas: ").split(",")
    fiscal_year = input("Report fiscal year [FY2026]: ").strip() or "FY2026"
    question = input("Question: ").strip()
    mode = input("Mode: keyword, semantic, or hybrid [hybrid]: ").strip() or "hybrid"

    results = search(question, companies, fiscal_year, mode, top_k=5)

    for company, chunks in results.items():
        print(f"\nCompany: {company}")

        if not chunks:
            print("No matching chunks found.")

        for rank, chunk in enumerate(chunks, start=1):
            print(f"\nRank {rank} | PDF page {chunk['pdf_page']}")
            print(chunk["text"][:300])