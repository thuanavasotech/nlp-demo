"""Smoke tests: the curated queries must surface their relevant judgment via
semantic search, and the keyword<->semantic contrast must be real.

Requires the dense index (run build_index.py first). These load the bi-encoder,
so they are not fast; that is acceptable for a smoke test.
"""

from __future__ import annotations

import json

import pytest

import config
from search import docs, pipeline

pytestmark = pytest.mark.skipif(
    not config.INDEX_PATH.exists(),
    reason="dense index missing; run `python build_index.py` first",
)


def _queries() -> list[dict]:
    return json.loads(config.DEMO_QUERIES_PATH.read_text(encoding="utf-8"))


def test_corpus_and_queries_loaded():
    assert len(docs.load_docs()) >= 250
    qs = _queries()
    assert 8 <= len(qs) <= 24
    ids = set(docs.docs_by_id())
    for q in qs:
        assert q["relevant_ids"], q
        assert all(rid in ids for rid in q["relevant_ids"]), q


def test_curated_queries_semantic_top10():
    """Every curated relevant judgment lands in the dense top-10."""
    misses = []
    for q in _queries():
        hits = {r["id"] for r in pipeline.search(q["query"], mode="dense", rerank=False, k=10)}
        if not set(q["relevant_ids"]) & hits:
            misses.append(q["query"])
    assert not misses, f"semantic search missed: {misses}"


def test_semantic_beats_keyword_on_curated():
    """On the curated pairs, semantic should outrank keyword overall: the relevant
    doc's best semantic rank should beat its best keyword rank on average."""
    sem_ranks, kw_ranks = [], []
    for q in _queries():
        rel = set(q["relevant_ids"])
        sem = [r["id"] for r in pipeline.search(q["query"], mode="dense", rerank=False, k=50)]
        kw = [r["id"] for r in pipeline.search(q["query"], mode="keyword", rerank=False, k=50)]
        sem_ranks.append(min((sem.index(i) for i in rel if i in sem), default=999))
        kw_ranks.append(min((kw.index(i) for i in rel if i in kw), default=999))
    avg_sem = sum(sem_ranks) / len(sem_ranks)
    avg_kw = sum(kw_ranks) / len(kw_ranks)
    assert avg_sem < avg_kw, f"semantic avg rank {avg_sem} not better than keyword {avg_kw}"


def test_snippet_has_highlight_marks():
    res = pipeline.search("tranh chấp hợp đồng vay tài sản", mode="keyword", rerank=False, k=5)
    assert res
    assert any("<mark>" in r["snippet_html"] for r in res)
