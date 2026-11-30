import json
import re
from pathlib import Path
from functools import lru_cache


# Find data/chunks.jsonl relative to this file.
PROJECT_FOLDER = Path(__file__).resolve().parents[1]
CHUNKS_FILE = PROJECT_FOLDER / "data" / "chunks.jsonl"


def load_chunks():
    """Read all chunks from the JSONL file."""
    chunks = []

    with CHUNKS_FILE.open("r", encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def get_words(text):
    """Turn text into lowercase words."""
    return re.findall(r"\w+", text.lower())


@lru_cache(maxsize=8)
def make_bm25_index(chunk_texts):
    """Prepare BM25Plus so it can score the chunks."""
    from rank_bm25 import BM25Plus

    chunk_words = [get_words(text) for text in chunk_texts]
    return chunk_words, BM25Plus(chunk_words)


def search_by_keywords(question, chunk_texts):
    """Return chunk positions, best BM25Plus score first."""
    question_words = get_words(question)

    if not question_words or not chunk_texts:
        return []

    chunk_words, bm25_index = make_bm25_index(chunk_texts)
    scores = bm25_index.get_scores(question_words)

    # Sort every chunk by its BM25Plus score.
    positions = list(range(len(chunk_texts)))
    positions.sort(key=lambda position: scores[position], reverse=True)

    return positions


@lru_cache(maxsize=1)
def load_embedding_model():
    """Load MiniLM once while the program is running."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


@lru_cache(maxsize=8)
def make_chunk_vectors(chunk_texts):
    """Turn each chunk into a meaning vector and reuse the vectors."""
    model = load_embedding_model()
    return model.encode(list(chunk_texts), normalize_embeddings=True)


def search_by_meaning(question, chunk_texts):
    """Return chunk positions, closest meaning first."""
    if not chunk_texts:
        return []

    model = load_embedding_model()
    question_vector = model.encode(question, normalize_embeddings=True)
    chunk_vectors = make_chunk_vectors(chunk_texts)

    scores = chunk_vectors.dot(question_vector)
    positions = list(range(len(chunk_texts)))
    positions.sort(key=lambda position: scores[position], reverse=True)

    return positions


def combine_search_results(keyword_positions, meaning_positions):
    """Combine rankings with reciprocal rank fusion."""
    points = {}

    for ranking in [keyword_positions, meaning_positions]:
        for rank, chunk_position in enumerate(ranking, start=1):
            if chunk_position not in points:
                points[chunk_position] = 0

            points[chunk_position] += 1 / (60 + rank)

    return sorted(points, key=points.get, reverse=True)


def search(question, companies, fiscal_year, mode="hybrid", top_k=2):
    """
    Search chunks for each company.

    mode can be "keyword", "semantic", or "hybrid".
    Returns a dictionary containing the original chunk records.
    """
    if mode not in ["keyword", "semantic", "hybrid"]:
        raise ValueError("Choose keyword, semantic, or hybrid.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if isinstance(companies, str):
        companies = [companies]

    all_chunks = load_chunks()
    results = {}

    for company in companies:
        company = company.strip()
        results[company] = []

        # Keep only this company's chunks for the selected year.
        selected_chunks = []

        for chunk in all_chunks:
            same_company = chunk["company"].strip().lower() == company.lower()
            same_year = chunk["fiscal_year"].strip().lower() == fiscal_year.strip().lower()

            if same_company and same_year and chunk["text"].strip():
                selected_chunks.append(chunk)

        if not selected_chunks:
            continue

        chunk_texts = tuple(chunk["text"] for chunk in selected_chunks)

        if mode == "keyword":
            ranked_positions = search_by_keywords(question, chunk_texts)

        elif mode == "semantic":
            ranked_positions = search_by_meaning(question, chunk_texts)

        else:
            keyword_positions = search_by_keywords(question, chunk_texts)
            meaning_positions = search_by_meaning(question, chunk_texts)

            ranked_positions = combine_search_results(
                keyword_positions,
                meaning_positions
            )

        # Add the best chunks, keeping their page and report details.
        for position in ranked_positions:
            results[company].append(selected_chunks[position])

            if len(results[company]) == top_k:
                break

    return results


# Run this file directly to try a search.
if __name__ == "__main__":
    companies = input("Companies, separated by commas: ").split(",")
    fiscal_year = input("Fiscal year as written in chunks.jsonl: ").strip()
    question = input("Question: ").strip()
    mode = input("Mode: keyword, semantic, or hybrid [keyword]: ").strip().lower()

    if not mode:
        mode = "keyword"

    results = search(question, companies, fiscal_year, mode, top_k=5)

    for company, chunks in results.items():
        print(f"\nCompany: {company}")

        if not chunks:
            print("No matching chunks found.")

        for rank, chunk in enumerate(chunks, start=1):
            print(f"\nRank {rank} | PDF page {chunk['pdf_page']}")
            print(chunk["text"][:300])