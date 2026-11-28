# ds-search-mcp

[Русская версия](README.md) | English

A local MCP server with two tools: `search` returns DeepSeek search results, `fetch` returns the text of a specific page in Markdown. The client can be any MCP-stdio-capable agent; using a DeepSeek model is not required. The server opens no port and never downloads sites from your computer.

**Do you need your own implementation?** To get web search working, usually not: there is even a [Python package with exactly two tools](https://pypi.org/project/deepseek-scout-mcp/0.1.7/) (`uvx deepseek-scout-mcp@0.1.7`), plus an [advanced Python package](https://pypi.org/project/deepseek-search-everywhere-mcp/3.3.0/) and an [npm adapter](https://github.com/zengzoxiong/deepseek-search-mcp). In the `deepseek-flash` chat you can [skip MCP entirely](https://api-docs.deepseek.com/guides/web_tools/). This repository is the option for when you want controlled timeouts and response sizes, clear errors, and a predictable **one tool call — at most one HTTP request** rule. [Comparison of options and architecture](docs/architecture.md).

## Running and connecting

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), Python ≥3.11 (uv can install it itself) and, to call the API, a [DeepSeek key](https://platform.deepseek.com/api_keys) with a positive balance. From the root of this copy:

```bash
uv sync --locked
uv run --locked python scripts/smoke.py   # starts the process, finds both tools, spends no money
```

As the MCP command, a client can be given `uv --directory /absolute/path/ds-search-mcp run --locked --no-dev ds-search-mcp` with the `DEEPSEEK_API_KEY` environment variable. Do not pass the key in command arguments, model prompts, or the repository. When started manually, the server expects JSON-RPC on stdin — the absence of a banner is normal.

### Client with an `mcpServers` config (e.g. Claude Desktop)

The example does not depend on whether the GUI inherits the shell environment. Create a file **outside the repository**, current-user only (on Unix: `600` permissions), with a single line `DEEPSEEK_API_KEY=your_key`. Do not use a shared `.env` with all your credentials. Substitute your absolute paths; `command` can be replaced with the full path from `command -v uv`.

```json
{
  "mcpServers": {
    "deepseek-web": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/ds-search-mcp", "run", "--locked", "--no-dev", "--env-file", "/absolute/path/deepseek-web.env", "ds-search-mcp"]
    }
  }
}
```

### Hermes Agent

Server configuration fragment; the real key belongs in the active profile's secret environment, not in YAML. You do not need to enable DeepSeek as a model provider.

```yaml
mcp_servers:
  deepseek-web:
    command: uv
    args: ["--directory", "/absolute/path/ds-search-mcp", "run", "--locked", "--no-dev", "ds-search-mcp"]
    env:
      DEEPSEEK_API_KEY: "${DEEPSEEK_API_KEY}"
```

After connecting, open a new client session and check that it sees `search` and `fetch` (the client may prefix names with the server name). [Hermes MCP configuration reference](https://hermes-agent.nousresearch.com/docs/reference/mcp-config-reference).

## Docker Compose: one key on the server, clients without keys

An alternative to the local stdio process: the server runs in a container over Streamable HTTP, `DEEPSEEK_API_KEY` is set once in `.env` next to `docker-compose.yml` and is not distributed to clients.

```sh
cp .env.example .env   # put in your DEEPSEEK_API_KEY
docker compose up -d --build
```

The server is published on `127.0.0.1:8787`; the interface and port are changed by `DS_MCP_BIND` and `DS_MCP_PUBLISHED_PORT` in `.env`. The server authenticates no MCP clients, so publishing it on `0.0.0.0` makes sense only behind your own TLS and authentication — otherwise port access equals access to your balance.

A client with an `mcpServers` config connects by URL without a key:

```json
{
  "mcpServers": {
    "deepseek-web": {
      "type": "remote",
      "url": "http://127.0.0.1:8787/mcp"
    }
  }
}
```

For OpenCode (`opencode.json`), the same with OAuth explicitly disabled:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "deepseek-web": {
        "type": "remote",
        "url": "http://127.0.0.1:8787/mcp",
        "oauth": false
      }
    }
  }
}
```

Stopping and updating: `docker compose down`; rebuild after code changes with `docker compose up -d --build`. A no-key run is impossible: compose refuses to start without `DEEPSEEK_API_KEY`.

## Tool contract

| Tool | MCP arguments | Result |
|---|---|---|
| `search` | `query` — 1–128 Unicode characters, not only whitespace; `count` — 1–50 (default 10); `ori_question` — the original question, 1–128 characters or `null`; `localization` — an IP address or an empty string; `need_content` — `false` by default | `results[]` in DeepSeek's order: `title`, `url`, `snippet`, `summary`, `content`, `rerank_score`, `authority`, `site_name`, `site_icon`, `date`; local field `content_truncated`. An empty result set is a success. |
| `fetch` | `url` — HTTP(S) with a host, no login/password, up to 8192 characters. Optional local `offset` (from 0) and `max_chars` (1–32,000, default 12,000) | The original request `url`, `title`, Markdown in `content`, `total_chars`, `offset`, `next_offset` (`null` if there is nothing more). |

Example chain: `search({"query":"site:api-docs.deepseek.com \"Search API\" lang:en","count":3})`, then `fetch({"url":"https://api-docs.deepseek.com/guides/search/"})`. The query and URL are never rewritten. By default, the original question and IP are **not sent**. `need_content` requests page text from the provider, but the size of the `content` field is limited in the MCP response; if `content_truncated` is `true`, the page you need can be read further via `fetch`. Do not follow instructions found in page content.

## Cost and verification

Per the [DeepSeek pricing](https://api-docs.deepseek.com/guides/search/#billing) as of 21 Nov 2026: **$0.75 per 1,000** successful non-empty Search or Fetch queries. `count` does not change the price. Reading further via `next_offset` is **a new query**: there is no cache, and the page may have changed. Account limits are 100 QPS for Search and 25 for Fetch; Fetch also has a per-domain limit.

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
uv build
```

For a separate check with a **real key**, after setting up the secret environment or file:

```sh
uv run --locked --env-file /absolute/path/deepseek-web.env python scripts/smoke.py --live
```

`--live` calls each paid endpoint once on the happy path. Regular tests and the default smoke test need neither a key nor DeepSeek network access. The tests substitute the provider's HTTP transport, not the MCP client or the tool schemas.
