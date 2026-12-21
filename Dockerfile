# syntax=docker/dockerfile:1.7

# ---------- Stage 1: frontend build ----------
FROM node:24-alpine AS frontend
WORKDIR /fe
RUN npm i -g pnpm@12.21.0
COPY frontend/package.json frontend/pnpm-lock.yaml* ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# ---------- Stage 2: slim runtime ----------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    SOMA_BASE_DIR=/app \
    SOMA_DATA_DIR=/app/data

LABEL org.opencontainers.image.title="Soma — Body Lab" \
      org.opencontainers.image.description="Soma — local-first body lab for fitness, nutrition and strength analytics" \
      org.opencontainers.image.version="1.2.10" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/BlackPool25/Soma-Fitness"

WORKDIR /app

# Non-root runtime user with uid/gid 1000 (matches normal host user for ./backups volume)
RUN groupadd -g 1000 soma && useradd -u 1000 -g 1000 -M -d /app -s /usr/sbin/nologin soma

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --no-compile -r /app/requirements.txt \
    && rm -rf /root/.cache /tmp/pip-*

COPY --chown=soma:soma backend/app /app/app
COPY --from=frontend --chown=soma:soma /fe/dist /app/frontend/dist
COPY --chown=soma:soma scripts/backup.py /app/scripts/backup.py

RUN mkdir -p /app/data/uploads /backups \
    && chown -R soma:soma /app /backups \
    && chmod 755 /app/scripts/backup.py

USER soma
EXPOSE 8642

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os,urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:' + os.getenv('SOMA_PORT','8642') + '/api/health', timeout=3).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8642"]
