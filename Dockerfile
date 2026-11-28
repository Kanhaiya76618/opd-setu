# OPD Setu: single image, single port (8000). Works on amd64 and arm64 (no platform pins).
# Stages: 1) build the React frontend, 2) fetch offline Piper voices (best effort),
# 3) slim Python runtime serving the API and the built frontend.

# ---------- Stage 1: frontend ----------
FROM node:22-alpine AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---------- Stage 2: offline Piper voices (ARCHITECTURE section 3) ----------
# Public, ungated files from huggingface.co/rhasspy/piper-voices (~140 MB).
# This step must never fail the build: without voices, /api/tts returns 503 and the
# browser falls back to speechSynthesis. Build with --build-arg PIPER_VOICES="" to skip.
FROM python:3.12-slim AS voices
ARG PIPER_VOICES="ta_IN-google-medium hi_IN-priyamvada-medium"
COPY backend/scripts/fetch_piper_voices.py /tmp/fetch_piper_voices.py
RUN mkdir -p /voices && (python /tmp/fetch_piper_voices.py /voices $PIPER_VOICES || true)

# ---------- Stage 3: runtime ----------
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DATA_DIR=/data \
    PORT=8000

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin app \
    && mkdir -p /data \
    && chown app:app /data

WORKDIR /app/backend
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend /build/frontend/dist /app/frontend/dist
COPY --from=voices /voices /app/voices

USER app
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
