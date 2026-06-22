"""Corpus loading + the single definition of a doc's 'searchable text'.

Both the dense index builder and the BM25 keyword index must index the SAME
text, or dense/keyword/hybrid would disagree about what a doc contains. Keeping
that definition here (one place) is the whole point of this module.
"""

from __future__ import annotations

import json
from functools import lru_cache

import config

_HEADER_MARK = "NỘI DUNG VỤ ÁN:"


@lru_cache(maxsize=1)
def load_docs() -> list[dict]:
    """All corpus docs, in file order (the order the dense index is built in)."""
    return json.loads(config.CORPUS_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def docs_by_id() -> dict[str, dict]:
    return {d["id"]: d for d in load_docs()}


def get(doc_id: str) -> dict | None:
    return docs_by_id().get(doc_id)


def body(doc: dict) -> str:
    """The judgment text without the court/case-no/date header noise."""
    text = doc["full_text"]
    i = text.find(_HEADER_MARK)
    return text[i:] if i != -1 else text


def searchable_text(doc: dict) -> str:
    """What we embed / tokenize for retrieval: charge + summary + body."""
    return f"{doc['charge']}. {doc['summary']} {body(doc)}"
