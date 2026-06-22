"""Load the bi-encoder once, encode texts to L2-normalized vectors.

Interface contract (keep stable):
    def encode(texts: list[str]) -> np.ndarray   # L2-normalized, shape (n, d)

The bkai vietnamese-bi-encoder is PhoBERT-based and expects WORD-SEGMENTED input
(pyvi ViTokenizer), so we segment before encoding. The same segmentation is applied
to queries and documents — consistency matters more than which segmenter.
"""

from __future__ import annotations

import numpy as np

import config

# Lazy singletons so importing this module never loads the model (CPU/RAM).
_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # heavy import, deferred

        _model = SentenceTransformer(config.EMBED_MODEL)
    return _model


def _segment(text: str) -> str:
    from pyvi import ViTokenizer

    return ViTokenizer.tokenize(text)


def encode(texts: list[str]) -> "np.ndarray":
    """Encode texts -> np.ndarray (n, d), float32, L2-normalized."""
    model = _get_model()
    segmented = [_segment(t) for t in texts]
    emb = model.encode(
        segmented,
        batch_size=32,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(emb, dtype="float32")
