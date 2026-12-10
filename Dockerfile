# Match the Flutter SDK used in the successful V11 verification.
FROM debian:bookworm-slim AS frontend-build
ARG FLUTTER_VERSION=3.50.2
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git unzip xz-utils zip libglu1-mesa \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch "${FLUTTER_VERSION}" https://github.com/flutter/flutter.git /opt/flutter
ENV PATH="/opt/flutter/bin:${PATH}"
ENV CI=true
WORKDIR /src
RUN flutter config --no-analytics && flutter precache --web
COPY Clinexa_Functional_v2/frontend/pubspec.yaml Clinexa_Functional_v2/frontend/pubspec.lock ./
RUN flutter pub get --enforce-lockfile
COPY Clinexa_Functional_v2/frontend/lib ./lib
COPY Clinexa_Functional_v2/frontend/web ./web
RUN flutter build web --release --no-pub

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    STORAGE_PATH=/app/storage \
    PORT=8080

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY Clinexa_Functional_v2/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Runtime configuration and secrets are supplied by Google Cloud.
# Local databases, environment files and demo account seeders are excluded.
COPY Clinexa_Functional_v2/backend/app ./app
COPY Clinexa_Functional_v2/backend/alembic ./alembic
COPY Clinexa_Functional_v2/backend/alembic.ini ./alembic.ini
COPY --from=frontend-build /src/build/web ./frontend

RUN useradd --uid 10001 --create-home clinexa \
    && mkdir -p /app/storage \
    && ln -s /run/secrets/clinexa/env /app/.env \
    && chown -R clinexa:clinexa /app
USER clinexa

EXPOSE 8080

# Stop on migration errors rather than launching against an invalid schema.
CMD ["sh", "-c", "python -m app.cli.migrate && python -m app.cli.bootstrap_cloud && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --workers 1"]
