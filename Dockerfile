# ==============================================================================
# Multi-stage Production Dockerfile for AuthLineage
# ==============================================================================

# Stage 1: Build React/TypeScript Frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /build

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# Stage 2: Production Python Runtime
FROM python:3.12-slim AS runner

# Create non-privileged user and group
RUN groupadd -g 10001 authlineage && \
    useradd -u 10001 -g authlineage -s /bin/bash -m authlineage

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy backend requirements and install
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application source
COPY authlineage/ ./authlineage/
COPY --from=frontend-builder /build/dist ./frontend/dist

# Create storage directories with correct permissions
RUN mkdir -p /app/data /app/backups && \
    chown -R authlineage:authlineage /app

USER authlineage

ENV PORT=5000 \
    FLASK_ENV=production \
    PYTHONUNBUFFERED=1 \
    AUTHLINEAGE_LOG_JSON=true \
    AUTHLINEAGE_DB_PATH=/app/data/authlineage.db

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:5000/api/health/live || exit 1

ENTRYPOINT ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--threads", "2", "--timeout", "120", "authlineage.api.app:create_app()"]

