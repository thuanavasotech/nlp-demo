# Demo notes — talking points, real vs. not

## The honesty label

Every screen shows a permanent DM Mono pill: **"Bản demo trên dữ liệu mô phỏng."**
Do not remove it. The data is synthetic. This demo proves *behavior*, not scale or
accuracy on real judgments.

## What is real vs. synthetic

| Piece | Real? | Notes |
|---|---|---|
| Embedding model | **Real** | `bkai-foundation-models/vietnamese-bi-encoder`, open-weight, local, CPU. |
| Keyword search | **Real** | BM25Okapi over `pyvi` word-segmented text. |
| Reranker | **Real** (optional) | `BAAI/bge-reranker-v2-m3` cross-encoder. Off by default. |
| Spelling correction | **Live** | Calls a hosted language model server-side (`backend/search/spelling.py`); provider configured via `backend/.env`, never exposed to the client. Falls back to the input text if no key is set or the call fails. |
| Corpus (~600 docs) | **Synthetic** | Generated from Vietnamese templates in `backend/data/generate.py`. Anonymized initials, plausible courts/dates. Not real cases. |

## The core message (semantic vs. keyword)

Real users type plain language; legal text uses formal terms. Keyword search needs
shared words; semantic search matches *meaning*. The 18 curated query pairs in
`backend/data/demo_queries.json` are built so the query and its target judgment use
**different words for the same idea**:

| Plain-language query | Formal wording in the judgment |
|---|---|
| "nói tại thiên tai nên không chịu phạt" | "sự kiện bất khả kháng / miễn trừ trách nhiệm" |
| "phóng đi mất không dừng lại" | "rời khỏi hiện trường / không cứu giúp người bị nạn" |
| "đang thuê nhà thì chủ đòi lại sớm" | "chấm dứt hợp đồng trước thời hạn / bàn giao lại nhà" |
| "cho nghỉ việc lúc đang mang bầu" | "đơn phương chấm dứt hợp đồng / lao động nữ thời kỳ thai sản" |
| "chó hàng xóm thả rông cắn người" | "vật nuôi / trách nhiệm bồi thường của chủ sở hữu" |
| "hàng xóm bịt mất lối đi ra đường" | "bất động sản bị vây bọc / quyền về lối đi qua" |

The single **Tìm kiếm** screen fuses both methods (RRF), so a live demo just types a
plain-language query and the right judgment rises to the top even with little word
overlap. Measured on the curated set, **semantic ranks the right judgment in the
top-10 on all 18 pairs** and beats keyword on average rank.

### Good live demo queries

- `người bán giao hàng muộn rồi nói tại thiên tai nên không chịu phạt`
- `lái xe gây tai nạn xong phóng đi mất không dừng lại`
- `đang thuê nhà thì chủ đòi lại sớm hơn trong hợp đồng`
- `vợ bị chồng đánh đập nhiều lần muốn chia tay`

These show the keyword column surfacing a wrong-but-related doc while the semantic
column puts the right judgment first.

## Honest caveats

- A few curated pairs share a surface word with their target (e.g. "lương",
  "đặt cọc"), so keyword also does okay there. The contrast is sharpest on the four
  queries above.
- "Score" shown in the UI is a presentation rank, not a calibrated probability.
- The reranker is off by default to avoid a ~2.2 GB download on first search; toggle
  **Rerank** on the search screen to enable it (first use downloads the model).

## Out of scope (deliberately)

No fine-tuning, no real corpus, no GPU, no recall/accuracy claims. The access gate is
frontend-only (a soft door for a shared URL, not real auth — see README). This is a
behavior demo built to be tried, not a production system.
