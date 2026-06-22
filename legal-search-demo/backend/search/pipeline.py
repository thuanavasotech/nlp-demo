"""Retrieval pipeline: dense / keyword / hybrid + snippet + highlight.

Interface contract (keep stable):
    def search(query, mode="hybrid", rerank=True, k=10) -> list[dict]
    # each dict: { id, score, court, charge, snippet_html }

Hybrid fuses dense + keyword rankings with Reciprocal Rank Fusion (RRF), which
needs no score normalization across the two very different scales.
"""

from __future__ import annotations

import html
import re

import config
from search import docs, index, keyword, reranker

_RRF_K = 60          # standard RRF damping constant
_STOPWORDS = {
    "và", "là", "của", "có", "không", "được", "cho", "với", "khi", "thì",
    "rồi", "nên", "đã", "bị", "các", "một", "những", "này", "đó", "ở",
    "ra", "vào", "lại", "còn", "mà", "do", "tại", "trong", "trên", "đang",
}


# --- retrieval ----------------------------------------------------------------

def _rrf(*ranked_lists: list[tuple[str, float]]) -> list[str]:
    """Fuse ranked id-lists into one id ordering via Reciprocal Rank Fusion."""
    fused: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, (doc_id, _score) in enumerate(ranked):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (_RRF_K + rank + 1)
    return [doc_id for doc_id, _ in sorted(fused.items(), key=lambda x: x[1], reverse=True)]


def _candidate_ids(query: str, mode: str, n: int) -> list[str]:
    if mode == "dense":
        return [doc_id for doc_id, _ in index.dense_search(query, k=n)]
    if mode == "keyword":
        return [doc_id for doc_id, _ in keyword.keyword_search(query, k=n)]
    if mode == "hybrid":
        dense = index.dense_search(query, k=n)
        kw = keyword.keyword_search(query, k=n)
        return _rrf(dense, kw)[:n]
    raise ValueError(f"unknown mode: {mode!r}")


# --- snippet + highlight ------------------------------------------------------

def _query_terms(query: str) -> list[str]:
    """Content words from the query (segmented, stopwords dropped)."""
    toks = keyword._tokenize(query)
    terms = []
    for t in toks:
        word = t.replace("_", " ").strip()
        if len(word) >= 2 and word not in _STOPWORDS and any(c.isalnum() for c in word):
            terms.append(word)
    return terms


def _split_passages(doc: dict) -> list[str]:
    raw = f"{doc['summary']} {docs.body(doc)}"
    raw = raw.replace("NỘI DUNG VỤ ÁN:", " ").replace("NHẬN ĐỊNH CỦA TÒA ÁN:", " ")
    raw = raw.replace("QUYẾT ĐỊNH:", " ")
    parts = re.split(r"(?<=[.\n])\s+", raw)
    return [p.strip() for p in parts if len(p.strip()) >= 12]


def _best_passage(doc: dict, terms: list[str]) -> str:
    passages = _split_passages(doc)
    if not passages:
        return doc["summary"]
    if not terms:
        return passages[0]
    lowered = [p.lower() for p in passages]
    scores = [sum(t in lp for t in terms) for lp in lowered]
    best = max(range(len(passages)), key=lambda i: scores[i])
    # No lexical overlap (typical for a pure semantic hit) -> lead with the summary.
    return passages[best] if scores[best] > 0 else doc["summary"]


def _highlight(passage: str, terms: list[str]) -> str:
    safe = html.escape(passage)
    uniq = sorted({t for t in terms if t}, key=len, reverse=True)
    if not uniq:
        return safe
    pattern = re.compile("|".join(re.escape(html.escape(t)) for t in uniq), re.IGNORECASE)
    return pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", safe)


def _snippet_html(doc: dict, terms: list[str]) -> str:
    return _highlight(_best_passage(doc, terms), terms)


# --- public API ---------------------------------------------------------------

def search(query: str, mode: str = "hybrid", rerank: bool = True, k: int = 10) -> list[dict]:
    """mode in {"dense","keyword","hybrid"}; rerank applies a CrossEncoder on top
    candidates before truncating to k."""
    pool = config.RERANK_CANDIDATES if rerank else k
    ids = _candidate_ids(query, mode, pool)

    if rerank and ids:
        texts = [docs.searchable_text(docs.get(i)) for i in ids]
        order = reranker.rerank(query, texts)
        ids = [ids[i] for i, _ in order]

    ids = ids[:k]
    terms = _query_terms(query)
    results = []
    for rank, doc_id in enumerate(ids):
        doc = docs.get(doc_id)
        if doc is None:
            continue
        results.append({
            "id": doc_id,
            "score": round(1.0 - rank / max(k, 1), 4),  # presentation rank score
            "court": doc["court"],
            "charge": doc["charge"],
            "snippet_html": _snippet_html(doc, terms),
        })
    return results
