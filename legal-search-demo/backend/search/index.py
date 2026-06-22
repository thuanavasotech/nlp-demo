"""Brute-force cosine index over a few hundred docs (NumPy, no vector DB).

Vectors are L2-normalized, so cosine similarity == dot product == matrix @ q.

Interface contract (keep stable):
    def build(doc_ids: list[str], vectors: np.ndarray) -> None
    def load() -> None
    def dense_search(query: str, k: int = 10) -> list[tuple[str, float]]
"""

from __future__ import annotations

import numpy as np

import config
from search import embedder

_doc_ids: list[str] = []
_matrix: "np.ndarray | None" = None  # (n, d), L2-normalized float32


def build(doc_ids: list[str], vectors: "np.ndarray") -> None:
    """Persist doc_ids + vectors to config.INDEX_PATH (.npz)."""
    np.savez(
        config.INDEX_PATH,
        doc_ids=np.asarray(doc_ids, dtype=object),
        vectors=np.asarray(vectors, dtype="float32"),
    )


def load() -> None:
    """Load the saved index into memory (idempotent)."""
    global _doc_ids, _matrix
    if _matrix is not None:
        return
    if not config.INDEX_PATH.exists():
        raise FileNotFoundError(
            f"Index not found at {config.INDEX_PATH}. Run build_index.py first."
        )
    data = np.load(config.INDEX_PATH, allow_pickle=True)
    _doc_ids = list(data["doc_ids"])
    _matrix = data["vectors"].astype("float32")


def dense_search(query: str, k: int = 10) -> list[tuple[str, float]]:
    """Return [(doc_id, cosine_score)] top-k, descending."""
    load()
    q = embedder.encode([query])[0]  # (d,), normalized
    scores = _matrix @ q             # (n,), cosine since both normalized
    k = min(k, len(scores))
    top = np.argpartition(-scores, k - 1)[:k]
    top = top[np.argsort(-scores[top])]
    return [(_doc_ids[i], float(scores[i])) for i in top]
