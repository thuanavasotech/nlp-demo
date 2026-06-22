"""FastAPI app: JSON API under /api/* + serves the built Svelte SPA.

Step 1 skeleton: routes return stubs so the service runs under uvicorn before
the retrieval pipeline exists. Real wiring lands in steps 5-7.

Run (dev):  uvicorn app:app --reload --port 8000
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from fastapi import HTTPException

import config
from search import docs, pipeline, spelling

app = FastAPI(title="Vietnamese Legal Search Demo", version="0.1.0")

# Dev convenience: vite dev server on another port talks to this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- request / response models -------------------------------------------------

class SpellRequest(BaseModel):
    text: str


class SpellResponse(BaseModel):
    corrected: str


class SearchRequest(BaseModel):
    query: str
    mode: Literal["dense", "keyword", "hybrid"] = "hybrid"
    rerank: bool = config.RERANK_DEFAULT


class Result(BaseModel):
    id: str
    score: float
    court: str
    charge: str
    snippet_html: str


class SearchResponse(BaseModel):
    results: list[Result]


class DocResponse(BaseModel):
    id: str
    court: str
    level: str
    date: str
    charge: str
    summary: str
    full_text: str


# --- routes --------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "embed_model": config.EMBED_MODEL}


@app.post("/api/spell", response_model=SpellResponse)
def spell(req: SpellRequest) -> SpellResponse:
    # spelling.correct is the identity stub until the real model is wired.
    return SpellResponse(corrected=spelling.correct(req.text))


@app.post("/api/search", response_model=SearchResponse)
def search(req: SearchRequest) -> SearchResponse:
    results = pipeline.search(req.query, mode=req.mode, rerank=req.rerank, k=config.TOP_K)
    return SearchResponse(results=results)


@app.get("/api/doc/{doc_id}", response_model=DocResponse)
def get_doc(doc_id: str) -> DocResponse:
    doc = docs.get(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy bản án {doc_id}")
    return DocResponse(**{k: doc[k] for k in DocResponse.model_fields})


# --- static SPA (mounted last so it never shadows /api) ------------------------

def _mount_frontend() -> None:
    """Serve the adapter-static SPA: real files when present, else index.html.

    Registered last so the /api routes (declared above) take precedence. The
    catch-all is GET-only, so it never shadows the POST /api endpoints.
    """
    build = config.FRONTEND_BUILD_DIR
    if not build.is_dir():
        return  # frontend not built yet; the JSON API still works.

    from fastapi.responses import FileResponse

    index = build / "index.html"

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        candidate = (build / full_path).resolve()
        # Serve an existing asset; otherwise fall back to the SPA shell.
        if full_path and candidate.is_file() and build.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)


_mount_frontend()
