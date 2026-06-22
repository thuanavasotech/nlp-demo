# Tìm kiếm văn bản pháp luật — bản demo

A self-contained demo of Vietnamese legal-document search. Python (FastAPI)
backend, SvelteKit + Tailwind frontend, themed in the Omavo green design system.
**Retrieval** runs on local, open-weight models (downloaded once from Hugging Face,
then run offline on CPU). The optional **text-correction** feature calls a hosted
language model server-side (configure via `backend/.env`; see below).

> **Bản demo trên dữ liệu mô phỏng.** The corpus is synthetic, generated text — not
> real judgments. See [DEMO_NOTES.md](DEMO_NOTES.md).

## Two features (one tab each)

1. **Tìm kiếm** — semantic search: describe a situation in plain Vietnamese, get
   ranked judgments with the matched passage highlighted. Under the hood it fuses
   keyword (BM25) and semantic (vector) retrieval, so it surfaces the right
   judgment even when the query and the text share few words. Click any result to
   open a right-side drawer with the full judgment text.
2. **Sửa chính tả** — clean up messy Vietnamese (missing diacritics, OCR, typos).
   Vietnamese spelling/grammar correction via a hosted language model (configured
   server-side; the client never sees the provider). Falls back to returning the
   input unchanged if no key is set or the service is unavailable.

## Access gate

The SPA is behind a lightweight, **frontend-only** access gate: a 7-character code
(case-insensitive; default `XDOTCOM`), with a 7-day session stored in
`localStorage`. This is a soft door for a shared demo URL, **not** real security —
the code ships in the bundle. Change it in `frontend/src/lib/auth.ts` (`ACCESS_CODE`).

## Text-correction config

The **Sửa chính tả** feature calls a hosted, OpenAI-compatible chat-completions API
server-side. Put the key in `backend/.env` (gitignored):

```bash
CORRECTION_API_KEY=sk-...            # required to enable correction
# CORRECTION_API_BASE=https://api.openai.com/v1   # optional override
# CORRECTION_MODEL=gpt-4o-mini                     # optional override
```

Without a key, correction degrades to returning the input unchanged. The provider
is never exposed to the browser — the SPA only ever calls same-origin `/api/spell`.

## Stack

- **Backend**: FastAPI + uvicorn. Embeddings via `sentence-transformers`
  (`bkai-foundation-models/vietnamese-bi-encoder`, CPU). Brute-force cosine over
  NumPy (~600 docs, no vector DB). Keyword via `rank_bm25` + `pyvi` segmentation.
  Optional CrossEncoder reranker (`BAAI/bge-reranker-v2-m3`), **off by default**.
- **Frontend**: SvelteKit (`adapter-static` SPA) + Tailwind + shadcn-style
  components, Omavo green theme. Served as static files by the backend in prod.

## Quickstart — development (two processes)

Backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python data/generate.py     # writes data/corpus.json + demo_queries.json (committed)
python build_index.py       # downloads bi-encoder, writes data/index.npz
uvicorn app:app --reload --port 8000
```

Frontend (separate terminal; vite proxies `/api` → `:8000`):
```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

## Production — one artifact, one URL

```bash
cd frontend && npm run build      # outputs frontend/build (the SPA)
cd ../backend && uvicorn app:app --port 8000   # serves API + the built SPA at /
```

Open http://localhost:8000.

## Docker (one container, on-prem friendly)

```bash
docker build -t legal-search-demo .
docker run -p 8000:8000 legal-search-demo
```

The image bakes in the embedding model and the dense index, so **search** runs with
no network. Two features do reach out: the reranker model downloads on first use if
toggled on (~2.2 GB), and **text correction** calls its hosted API when a key is set.

## Tests

```bash
cd backend && pytest        # curated queries land in semantic top-10; snippets highlight
```

## API

| Method | Path           | Body                              | Returns |
|--------|----------------|-----------------------------------|---------|
| GET    | `/api/health`  | —                                 | status + model name |
| POST   | `/api/spell`   | `{ text }`                        | `{ corrected }` |
| POST   | `/api/search`  | `{ query, mode, rerank }`         | `{ results: [Result] }` |
| GET    | `/api/doc/{id}`| —                                 | full judgment `{ id, court, level, date, charge, summary, full_text }` (404 if unknown) |

`Result = { id, score, court, charge, snippet_html }`, where `snippet_html` is the
most relevant passage with the matched part wrapped in `<mark>`.

## Layout

```
backend/   FastAPI app, search pipeline, data generator, tests
frontend/  SvelteKit SPA (Omavo green theme)
Dockerfile node build stage → python runtime stage
```
