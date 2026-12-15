FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.21 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
WORKDIR /app

# dependencies layer first, for caching
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-dev

EXPOSE 8000
# An empty host listens on IPv4 and IPv6 (`::` alone would be IPv6-only and `0.0.0.0` IPv4-only):
# Railway's private network is IPv6-only in environments made before October 2025.
CMD ["uvicorn", "app.main:app", "--host", "", "--port", "8000"]
