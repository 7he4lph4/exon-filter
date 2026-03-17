FROM python:3.10-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml .
COPY src/ src/

RUN uv pip install --system --no-cache . \
    && useradd --create-home appuser

USER appuser

ENTRYPOINT ["exon-filter"]
