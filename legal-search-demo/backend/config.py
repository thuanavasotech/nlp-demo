"""Central config: model names, paths, top_k, toggles. Keep model names here only."""

import os
from pathlib import Path

# --- paths ---
BACKEND_DIR = Path(__file__).resolve().parent

# Load secrets from backend/.env if present (gitignored). Never hardcode keys.
try:
    from dotenv import load_dotenv

    load_dotenv(BACKEND_DIR / ".env")
except Exception:  # python-dotenv optional; env vars still work without it
    pass
DATA_DIR = BACKEND_DIR / "data"
CORPUS_PATH = DATA_DIR / "corpus.json"
DEMO_QUERIES_PATH = DATA_DIR / "demo_queries.json"
INDEX_PATH = DATA_DIR / "index.npz"

# Built Svelte SPA (adapter-static output). Served by FastAPI in prod.
FRONTEND_BUILD_DIR = BACKEND_DIR.parent / "frontend" / "build"

# --- models (open-weight, local, CPU) ---
# Vietnamese-tuned bi-encoder, CPU-light. Alt: "intfloat/multilingual-e5-base".
EMBED_MODEL = "bkai-foundation-models/vietnamese-bi-encoder"
# Cross-encoder reranker over top candidates. Toggleable.
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"

# --- retrieval knobs ---
TOP_K = 10                # results returned to the UI
RERANK_CANDIDATES = 50    # how many to rerank before truncating to TOP_K
RERANK_DEFAULT = False    # reranker off by default (toggle on in UI); avoids the
                          # 2.2GB cross-encoder download on first search.

# --- spelling / text-correction service ---
# The correction step calls a hosted language model. Kept generic on purpose:
# the provider is an implementation detail and is never surfaced to the client
# (the browser only ever talks to /api/spell on this origin). Configure via env
# (backend/.env): CORRECTION_API_KEY, optionally CORRECTION_API_BASE / _MODEL.
CORRECTION_API_BASE = os.environ.get("CORRECTION_API_BASE", "https://api.openai.com/v1")
CORRECTION_API_KEY = os.environ.get("CORRECTION_API_KEY") or os.environ.get("OPENAI_API_KEY")
CORRECTION_MODEL = os.environ.get("CORRECTION_MODEL", "gpt-4o-mini")
CORRECTION_TIMEOUT = float(os.environ.get("CORRECTION_TIMEOUT", "30"))
