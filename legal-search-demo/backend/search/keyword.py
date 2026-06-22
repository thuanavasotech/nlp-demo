"""Vietnamese keyword search: pyvi word segmentation + BM25Okapi.

Interface contract (keep stable):
    def keyword_search(query: str, k: int = 10) -> list[tuple[str, float]]

The corpus is small (~300 docs), so we tokenize and build BM25 once, lazily, and
cache it in memory.
"""

from __future__ import annotations

from search import docs

_bm25 = None
_doc_ids: list[str] = []


def _tokenize(text: str) -> list[str]:
    from pyvi import ViTokenizer

    # ViTokenizer joins multi-syllable words with '_'; lowercasing keeps BM25
    # case-insensitive. Punctuation-only tokens are harmless for BM25.
    return ViTokenizer.tokenize(text.lower()).split()


def _ensure() -> None:
    global _bm25, _doc_ids
    if _bm25 is not None:
        return
    from rank_bm25 import BM25Okapi

    corpus = docs.load_docs()
    _doc_ids = [d["id"] for d in corpus]
    tokenized = [_tokenize(docs.searchable_text(d)) for d in corpus]
    _bm25 = BM25Okapi(tokenized)


def keyword_search(query: str, k: int = 10) -> list[tuple[str, float]]:
    """Return [(doc_id, bm25_score)] top-k, descending."""
    _ensure()
    scores = _bm25.get_scores(_tokenize(query))
    ranked = sorted(zip(_doc_ids, scores), key=lambda x: x[1], reverse=True)
    return [(doc_id, float(s)) for doc_id, s in ranked[:k]]
