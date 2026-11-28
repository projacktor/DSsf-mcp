import asyncio
import os
import sys
from pathlib import Path

import httpx2 as httpx
from mcp import Client, StdioServerParameters

from ds_search_mcp.server import make_server


# Used only by the subprocess test. No configurable provider URL in the shipped server.
def provider(req):
    if req.url.path == "/v1/tools/search":
        return httpx.Response(200, json={"results": []})
    if req.url.path == "/v1/tools/fetch":
        return httpx.Response(200, json={"title": "Fixture", "content": "# Fixture"})
    return httpx.Response(404)


def test_successful_calls_over_stdio_with_a_fixture_provider():
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).resolve())],
        env={"DEEPSEEK_API_KEY": "test-only"},
    )

    async def check():
        async with Client(params, read_timeout_seconds=10, mode="legacy") as client:
            names = {t.name for t in (await client.list_tools()).tools}
            assert names == {"search", "fetch"}
            search = await client.call_tool("search", {"query": "test"})
            fetch = await client.call_tool("fetch", {"url": "https://example.org"})
            assert not search.is_error and search.structured_content == {"results": []}
            assert not fetch.is_error and fetch.structured_content is not None
            assert fetch.structured_content["content"] == "# Fixture"

    asyncio.run(check())


if __name__ == "__main__":
    assert os.environ.get("DEEPSEEK_API_KEY") == "test-only"
    make_server(transport=httpx.MockTransport(provider)).run(transport="stdio")
