"""Week 2, step 2: find the chunks that answer a question.

Two ways to search:
  - BM25 (keyword search). Done for you. Works offline, no model download.
  - Dense (embedding search). TODO for you.
Then compare them with eval_retrieval.py and see which one actually works better
on a real annual report.
"""
import re
import sys
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

sys.path.append(str(Path(__file__).resolve().parent))
from ingest import DATA_DIR, load_chunks  # noqa: E402


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Retriever:
    """Keyword search. Good at exact terms like 'attrition', 'EBITDA', 'FY26'."""

    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("No chunks to search. Did ingest.py run properly?")
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])

    def search(self, query: str, k: int = 5) -> list[dict]:
        scores = self.bm25.get_scores(tokenize(query))
        top = np.argsort(scores)[::-1][:k]
        return [{**self.chunks[i], "score": float(scores[i])} for i in top]


class DenseRetriever:
    """Embedding search. Good at meaning: 'how many people left' finds 'attrition'.

    We use fastembed (small, runs on CPU, no torch needed). The model downloads
    once (~70 MB) the first time you run it.
    """

    MODEL_NAME = "BAAI/bge-small-en-v1.5"

    def __init__(self, chunks: list[dict], ticker: str | None = None):
        self.chunks = chunks
        self.cache = DATA_DIR / ticker.upper() / "embeddings.npy" if ticker else None
        self._model = None
        if self.cache and self.cache.exists():
            self.vectors = np.load(self.cache)
            if len(self.vectors) != len(chunks):  # chunks changed since we cached
                self.vectors = self._build()
        else:
            self.vectors = self._build()

    @property
    def model(self):
        if self._model is None:
            from fastembed import TextEmbedding
            self._model = TextEmbedding(self.MODEL_NAME)
        return self._model

    def _build(self) -> np.ndarray:
        vectors = self.embed([c["text"] for c in self.chunks])
        if self.cache:
            self.cache.parent.mkdir(parents=True, exist_ok=True)
            np.save(self.cache, vectors)
        return vectors

    def embed(self, texts: list[str]) -> np.ndarray:
        """Return unit-length vectors, shape (len(texts), dim)."""
        vectors = np.array(list(self.model.embed(texts)), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)  # avoid dividing by zero

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Return the k chunks most similar to the query, best first."""
        query_vector = self.embed([query])[0]
        scores = self.vectors @ query_vector  # cosine similarity, both are unit length
        top = np.argsort(scores)[::-1][:k]
        return [{**self.chunks[i], "score": float(scores[i])} for i in top]


def reciprocal_rank_fusion(result_lists: list[list[dict]], k: int = 5, c: int = 60) -> list[dict]:
    """Combine rankings: each chunk scores sum of 1 / (c + rank), rank starting at 1."""
    scores, found = {}, {}
    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):
            key = chunk["id"]
            scores[key] = scores.get(key, 0.0) + 1 / (c + rank)
            found[key] = chunk
    top = sorted(scores, key=scores.get, reverse=True)[:k]
    return [{**found[key], "score": scores[key]} for key in top]


def get_retriever(ticker: str, kind: str = "bm25"):
    """kind is 'bm25', 'dense' or 'hybrid'."""
    chunks = load_chunks(ticker)
    if kind == "bm25":
        return BM25Retriever(chunks)
    if kind == "dense":
        return DenseRetriever(chunks, ticker)
    if kind == "hybrid":
        bm25, dense = BM25Retriever(chunks), DenseRetriever(chunks, ticker)

        class Hybrid:
            def search(self, query, k=5):
                return reciprocal_rank_fusion([bm25.search(query, 20), dense.search(query, 20)], k=k)
        return Hybrid()
    raise ValueError("kind must be 'bm25', 'dense' or 'hybrid'")


if __name__ == "__main__":
    # quick manual test: python week2/retriever.py TCS "employee attrition rate"
    ticker = sys.argv[1] if len(sys.argv) > 1 else "TCS"
    query = sys.argv[2] if len(sys.argv) > 2 else "revenue growth"
    kind = sys.argv[3] if len(sys.argv) > 3 else "bm25"
    for r in get_retriever(ticker, kind).search(query, k=3):
        print(f"\n--- page {r['page']} (score {r['score']:.3f}) ---\n{r['text'][:400]}")
