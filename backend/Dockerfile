# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.11-python3.13-trixie-slim AS base
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
# Dependencies first, so changing our code does not reinstall them.
COPY pyproject.toml uv.lock ./

FROM base AS test
RUN uv sync --frozen
COPY . .
CMD ["pytest", "--cov"]

FROM base AS production
RUN uv sync --frozen --no-dev
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
RUN useradd --system appuser
USER appuser
EXPOSE 8000
# WEB_CONCURRENCY sets the number of worker processes (vertical scaling).
CMD ["uvicorn", "--factory", "app.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
