# Built from the repo root (K39): docker build -f apps/api/Dockerfile .
# One image for api and worker (01 §5a). Spec files are copied to /app/spec, never into apps/api.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH

# WeasyPrint (monthly report PDF, A09): pango for text layout, DejaVu Sans as the report font (Debian package,
# no font download at runtime). Only these packages, no recommends; apt lists are removed in the same layer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY apps/api/pyproject.toml apps/api/uv.lock /app/
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project

COPY apps/api/ /app/
COPY fixtures/  /app/spec/fixtures/
COPY whatsapp/  /app/spec/whatsapp/
COPY contracts/ /app/spec/contracts/
ENV SPEC_DIR=/app/spec

RUN useradd --system --uid 10001 --home-dir /app app \
    && mkdir -p /data/reports \
    && chown app:app /data/reports
USER app

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
