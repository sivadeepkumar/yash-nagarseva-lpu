# --- landing page (React + Three.js), built into /web/dist ---
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web ./
RUN npx vite build --outDir /web/dist --emptyOutDir

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY frontend /app/frontend
COPY --from=web /web/dist /app/frontend/landing
COPY scripts /app/scripts

ENV IMAGES_DIR=/app/images FRONTEND_DIR=/app/frontend
RUN mkdir -p /app/images && useradd -m -u 1000 appuser && chown -R appuser /app/images
WORKDIR /app/backend

# --- test image: same code + pytest (used by docker-compose.test.yml) ---
FROM base AS test
COPY backend/requirements-dev.txt /app/backend/requirements-dev.txt
RUN pip install --no-cache-dir -r /app/backend/requirements-dev.txt
USER appuser
CMD ["pytest", "-q", "-p", "no:cacheprovider"]

# --- app image (default) ---
FROM base AS app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
