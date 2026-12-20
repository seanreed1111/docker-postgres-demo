# syntax=docker/dockerfile:1

# Stage "uv": only supplies the pinned uv binary.
FROM ghcr.io/astral-sh/uv:0.11.32 AS uv

# Stage "base": Python, dependencies and the app code, run as a non-root user.
FROM python:3.12.16-slim-trixie AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
# Dependencies first, so this layer is cached until uv.lock changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev
RUN useradd --system --uid 10001 --no-create-home app
USER 10001
ENV PATH="/app/.venv/bin:$PATH"

# Target "api": the FastAPI app.
FROM base AS api
EXPOSE 8000
CMD ["uvicorn", "todo_api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
