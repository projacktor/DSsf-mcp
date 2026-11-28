FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

# Dependencies first: this layer survives source edits.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

RUN useradd --create-home --uid 10001 mcp && chown -R mcp:mcp /app
USER mcp

ENV PATH="/app/.venv/bin:$PATH" \
    DS_MCP_HOST=0.0.0.0 \
    DS_MCP_PORT=8000

EXPOSE 8000
CMD ["ds-search-mcp-http"]
