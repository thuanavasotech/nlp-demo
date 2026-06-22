"""Embed the corpus and persist the dense index to data/index.npz.

Run once after generating/changing the corpus:
    python build_index.py
"""

from __future__ import annotations

import config
from search import docs, embedder, index


def main() -> None:
    corpus = docs.load_docs()
    doc_ids = [d["id"] for d in corpus]
    texts = [docs.searchable_text(d) for d in corpus]

    print(f"Embedding {len(texts)} docs with {config.EMBED_MODEL} ...")
    vectors = embedder.encode(texts)
    index.build(doc_ids, vectors)
    print(f"Wrote index ({vectors.shape[0]} x {vectors.shape[1]}) -> {config.INDEX_PATH}")


if __name__ == "__main__":
    main()
