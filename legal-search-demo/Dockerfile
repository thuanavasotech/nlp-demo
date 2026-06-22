# Two-stage build: node builds the Svelte SPA, python runs the API and serves it.
# The embedding model + dense index are baked in at build time, so the running
# container needs no network (offline, on-prem friendly).

# ---- stage 1: build the frontend ----
FROM node:20-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- stage 2: python runtime ----
FROM python:3.11-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HUB_DISABLE_PROGRESS_BARS=1

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
# app.py serves ../frontend/build; place the built SPA there.
COPY --from=frontend /app/frontend/build /app/frontend/build

# Download the bi-encoder and build data/index.npz now, so runtime is offline.
RUN python build_index.py

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
