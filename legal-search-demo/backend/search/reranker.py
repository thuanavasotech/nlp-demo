"""Optional CrossEncoder reranker over the top candidates.

Interface contract (keep stable):
    def rerank(query: str, candidates: list[str]) -> list[tuple[str, float]]
    # returns [(index_into_candidates, score)] sorted descending

bge-reranker-v2-m3 is large; the model is loaded lazily only when rerank is
actually requested, so the dense/keyword paths never pay for it.
"""

from __future__ import annotations

import config

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import CrossEncoder  # heavy import, deferred

        _model = CrossEncoder(config.RERANK_MODEL)
    return _model


def rerank(query: str, candidates: list[str]) -> list[tuple[str, float]]:
    """Score each candidate against the query, return indices sorted by score."""
    if not candidates:
        return []
    model = _get_model()
    scores = model.predict([(query, c) for c in candidates])
    order = sorted(range(len(candidates)), key=lambda i: scores[i], reverse=True)
    return [(i, float(scores[i])) for i in order]
