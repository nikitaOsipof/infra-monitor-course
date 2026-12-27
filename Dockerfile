FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy
# TODO 1: Скопируйте pyproject.toml и uv.lock и выполните uv sync --frozen --no-install-project --no-dev
# TODO 2: Скопируйте src/ и configs/ и выполните uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
WORKDIR /app
# TODO 3: Создайте пользователя appuser
COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1
CMD ["python", "-m", "infra_monitor.main"]
