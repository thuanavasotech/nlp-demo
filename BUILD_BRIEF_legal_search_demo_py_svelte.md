# Build brief: self-contained Vietnamese legal-text search demo (Python + Svelte)

You are building a lean, fully self-contained demo of a Vietnamese legal-document
search system. Python backend, Svelte frontend with shadcn-svelte, themed in Omavo's
green design system (defined below). It runs entirely on local, open-weight models
with no third-party inference APIs at runtime. The goal is an accessible,
demonstrable web app a non-technical viewer can try, built by one person fast.
Assemble existing parts, do not invent. This brief supersedes any earlier brief.

## What the demo must show

Three features, each its own tab/route:

1. Spelling correction. Paste messy Vietnamese (missing diacritics, OCR garble,
   typos), see it cleaned. Wraps an EXISTING spelling-correction model (see below).
2. Semantic search. Type a situation in plain Vietnamese, get ranked results with the
   matched passage highlighted, the right judgment near the top.
3. Keyword vs semantic, side by side. Same query both ways in one view, so keyword
   failing and semantic winning are seen together. The most important screen.

## Hard constraints

- Self-contained. All models open-weight and local. No OpenAI, no hosted inference,
  no external API calls when serving. Models download once from Hugging Face, then run
  offline on CPU. The built frontend is served by the Python backend, so it is one
  deployable service.
- No fine-tuning. Base models as-is. Fine-tuning is a later paid phase.
- CPU-friendly for a few hundred documents. No GPU.
- Vietnamese UI throughout.
- Permanent honesty label, visible on every search screen:
  "Bản demo trên dữ liệu mô phỏng." Do not remove it.
- Docker deployable, one container, on-prem friendly.

## Stack

Backend (Python 3.11):
- `fastapi` + `uvicorn`. JSON API plus serving the built Svelte static files.
- Embeddings: `sentence-transformers`, default model
  `bkai-foundation-models/vietnamese-bi-encoder` (Vietnamese-tuned, CPU-light). Keep
  the model name in one config constant. Alt: `intfloat/multilingual-e5-base`.
- Vector index: brute-force cosine with NumPy (a few hundred docs, no vector DB).
- Keyword: `rank_bm25` (BM25Okapi) with Vietnamese segmentation via `pyvi`.
- Reranker (optional, toggleable): `sentence-transformers` CrossEncoder with
  `BAAI/bge-reranker-v2-m3`, on the top ~50 candidates. Default on for search.
- Spelling: adapter to the EXISTING model (see integration point).

Frontend (Svelte):
- SvelteKit with `adapter-static` (builds to a static SPA the backend can serve).
- `shadcn-svelte` components on Tailwind CSS. Add only what is used: Tabs, Card,
  Button, Input, Textarea, Switch (reranker toggle), Badge (the honesty label),
  Separator, Skeleton (loading).
- Theme: Omavo green design system, defined below. Follow the current shadcn-svelte
  setup docs for init, since the CLI and Tailwind token format change across versions;
  map the tokens below into whatever format the installed version uses.

## Omavo design system (green)

Source palette (hex):

- Primary green:        #1D9E75   (brand, buttons, links, focus ring)
- Primary green deep:   #157A5A   (hover, active, accent text)
- Green wash:           #EAF6F1   (subtle accent backgrounds)
- Background:           #F7F6F2   (warm off-white app background)
- Card / surface:       #FFFFFF   (white)
- Muted surface:        #F0EEE8   (secondary surfaces)
- Border / input:       #E4E2DA
- Foreground (ink):     #1A1B18
- Muted foreground:     #54564E
- Destructive:          #C9483A

Radius: 0.75rem. Corners are soft, cards rounded.

Typography:
- UI and body: Plus Jakarta Sans.
- Display and headings: Syne.
- Editorial accents (optional): Instrument Serif italic.
- Labels, data, the honesty badge, metrics: DM Mono.
Load from Google Fonts. Set `--font-sans` to Plus Jakarta Sans; use Syne for h1/h2 via
a heading utility, DM Mono for the honesty badge and any code or metric text.

shadcn CSS variables (light mode), HSL, paste into the theme and adapt to the
installed shadcn-svelte token format:

```css
:root {
  --background: 48 24% 97%;          /* #F7F6F2 */
  --foreground: 80 6% 10%;           /* #1A1B18 */
  --card: 0 0% 100%;                 /* #FFFFFF */
  --card-foreground: 80 6% 10%;
  --popover: 0 0% 100%;
  --popover-foreground: 80 6% 10%;
  --primary: 161 69% 37%;            /* #1D9E75 Omavo green */
  --primary-foreground: 0 0% 100%;
  --secondary: 45 21% 93%;           /* #F0EEE8 */
  --secondary-foreground: 80 6% 14%;
  --muted: 45 21% 93%;
  --muted-foreground: 75 5% 32%;     /* #54564E */
  --accent: 156 40% 94%;             /* #EAF6F1 green wash */
  --accent-foreground: 160 71% 22%;  /* deep green text */
  --destructive: 6 57% 51%;          /* #C9483A */
  --destructive-foreground: 0 0% 100%;
  --border: 48 16% 88%;              /* #E4E2DA */
  --input: 48 16% 88%;
  --ring: 161 69% 37%;               /* green focus ring */
  --radius: 0.75rem;
}

/* optional dark mode, keep the same green primary on warm-dark neutrals */
.dark {
  --background: 80 6% 9%;
  --foreground: 48 12% 92%;
  --card: 80 6% 12%;
  --card-foreground: 48 12% 92%;
  --popover: 80 6% 12%;
  --popover-foreground: 48 12% 92%;
  --primary: 161 64% 45%;
  --primary-foreground: 80 10% 8%;
  --secondary: 80 5% 18%;
  --secondary-foreground: 48 12% 92%;
  --muted: 80 5% 18%;
  --muted-foreground: 48 8% 65%;
  --accent: 160 30% 20%;
  --accent-foreground: 156 50% 85%;
  --destructive: 6 55% 52%;
  --destructive-foreground: 0 0% 100%;
  --border: 80 5% 22%;
  --input: 80 5% 22%;
  --ring: 161 64% 45%;
}
```

The honesty label should render as a DM Mono Badge in the green wash accent, for
example a small pill reading "Bản demo trên dữ liệu mô phỏng" pinned on the search and
compare screens.

## Repo structure

```
legal-search-demo/
  backend/
    app.py             # FastAPI: /api/* + serves ../frontend/build static files
    config.py          # model names, paths, top_k, toggles
    search/
      embedder.py      # load model, encode(texts) -> np.ndarray
      index.py         # build/load, dense_search(query, k)
      keyword.py       # pyvi tokenize + BM25, keyword_search(query, k)
      reranker.py      # CrossEncoder rerank (optional)
      pipeline.py      # dense / keyword / hybrid + snippet + highlight
      spelling.py      # adapter to existing spelling model (stub for now)
    data/
      generate.py      # synthetic VN judgment generator (one-time, offline)
      corpus.json      # committed
      demo_queries.json# committed
    build_index.py     # embed corpus -> data/index.npz
    tests/test_smoke.py
    requirements.txt
  frontend/            # SvelteKit + shadcn-svelte + Tailwind
    src/
      routes/
        +layout.svelte         # app shell, theme, tab nav, honesty badge
        +page.svelte           # search (default)
        spelling/+page.svelte
        compare/+page.svelte
      lib/
        components/ui/...       # shadcn-svelte components
        api.ts                  # typed fetch helpers to /api
      app.css                   # Omavo green tokens (above)
    svelte.config.js            # adapter-static
    package.json
  Dockerfile           # node build stage -> python runtime stage
  README.md
  DEMO_NOTES.md        # honesty label, talking points, real vs not
```

## API (FastAPI)

- `GET  /`            serves the built Svelte app (StaticFiles, SPA fallback)
- `POST /api/spell`   `{ text }`                  -> `{ corrected }`
- `POST /api/search`  `{ query, mode, rerank }`   -> `{ results: [Result] }`
- `POST /api/compare` `{ query }`                 -> `{ keyword: [...], semantic: [...] }`

`Result = { id, score, court, charge, snippet_html }`, where `snippet_html` is the
most relevant passage with the matched part wrapped for highlight.

## Backend interface contracts (keep stable)

```python
# embedder.py
def encode(texts: list[str]) -> "np.ndarray": ...          # L2-normalized

# index.py
def build(doc_ids: list[str], vectors: "np.ndarray") -> None: ...
def load() -> None: ...
def dense_search(query: str, k: int = 10) -> list[tuple[str, float]]: ...

# keyword.py
def keyword_search(query: str, k: int = 10) -> list[tuple[str, float]]: ...

# reranker.py
def rerank(query: str, candidates: list[str]) -> list[tuple[str, float]]: ...

# spelling.py
def correct(text: str) -> str: ...

# pipeline.py  (mode in {"dense","keyword","hybrid"})
def search(query: str, mode: str = "hybrid", rerank: bool = True, k: int = 10) -> list[dict]: ...
```

## Integration point: the existing spelling model

A Vietnamese spelling-correction model already exists and is the live, real piece.
`spelling.py` exposes `correct(text) -> text` and calls that model locally (local
import or a local HTTP endpoint on the same host). Implement against the real model if
its interface is provided; otherwise stub as identity with `# TODO: wire real model`
and a log line, so the app runs end to end. No external spelling API.

## Data spec (the part that needs care)

Synthetic, believable, small. The demo proves behavior, not scale.

`backend/data/generate.py` builds the corpus from parameterized Vietnamese templates,
no external model needed. Each judgment varies: court and level, a plausible case
number, date, charge or dispute type, a short fact pattern, reasoning, outcome. Vary
wording deliberately so the same concept appears in different phrasings across docs.
Target about 300 docs to `corpus.json` as
`{ id, court, level, date, charge, summary, full_text }`.

`demo_queries.json`: about 8 to 10 hand-curated killer pairs, each
`{ query, relevant_ids, note }`, where the query is a plain-language situation, the
relevant judgment uses different words than the query (query "giao hàng trễ, viện dẫn
bất khả kháng" vs document "sự kiện bất khả kháng"), keyword misses it, semantic puts
it near the top. These pairs are the emotional payload. Spend the most care here.

## Build plan (in order)

1. Backend skeleton: FastAPI with the three routes returning stubs, `config.py`,
   `requirements.txt`, runs under uvicorn.
2. `generate.py`, produce and commit `corpus.json` (~300) and `demo_queries.json`
   (~8 to 10).
3. `embedder.py`, `index.py`, `build_index.py`.
4. `keyword.py` (pyvi + BM25).
5. `pipeline.py` dense/keyword/hybrid + snippet + highlight; wire into routes.
6. `reranker.py` + toggle.
7. `spelling.py` adapter (stub) + `/api/spell`.
8. Frontend: scaffold SvelteKit, install Tailwind and shadcn-svelte, paste the Omavo
   theme tokens, build the app shell with tab nav and the honesty badge, then the
   three routes calling `lib/api.ts`. Search results show highlighted snippets; the
   compare route shows keyword vs semantic side by side.
9. Wire FastAPI to serve the built frontend (`adapter-static` output) with SPA
   fallback. During dev, run vite and uvicorn together with a `/api` proxy.
10. `tests/test_smoke.py` (curated queries in top-10 for semantic), `Dockerfile`
    (node build stage then python runtime), `README.md`, `DEMO_NOTES.md`.

## Acceptance criteria

- One command in dev runs backend + frontend; one built artifact in prod (FastAPI
  serving the static build) at a single URL.
- Spelling tab cleans messy Vietnamese (stub now, real model once wired).
- Search tab returns ranked results with highlighted matched passages; curated queries
  put the right judgment in the top results.
- Compare tab shows keyword vs semantic side by side; on curated cases the contrast is
  visible (keyword weak, semantic strong).
- The "Bản demo trên dữ liệu mô phỏng" badge shows on search screens.
- Theme matches the Omavo green tokens (green primary, warm off-white background,
  rounded cards).
- `pytest` smoke test passes. `docker build` then `docker run -p 8000:8000 ...` serves
  the app.

## Out of scope (do not build)

- Fine-tuning. The real corpus. GPU serving, auth, audit logging. Corpus scale or
  recall numbers. No 95% claim anywhere. Heavy UI polish beyond clean and clear.

## First message to send the agent after pasting this

"Start with steps 1 and 2: scaffold the FastAPI backend with stubbed routes, then
write `backend/data/generate.py` and generate the synthetic corpus and curated query
pairs. Show me `generate.py`, a sample of 3 generated judgments, and the 8 curated
query pairs before moving on. Do not start the frontend yet."
