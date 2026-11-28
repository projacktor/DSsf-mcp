import asyncio
import json

import httpx2 as httpx
from mcp import Client

from ds_search_mcp.server import make_server


def test_fetch_returns_markdown_and_posts_only_to_deepseek(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-only")
    url = "https://example.org:443/wiki/Тест?a=1%2F3#часть-2"
    page = {"title": "", "content": "# Страница\n\nСодержимое."}
    requests = []

    def handle(req):
        requests.append(req)
        return httpx.Response(200, json=page)

    async def check():
        async with Client(make_server(transport=httpx.MockTransport(handle))) as client:
            result = await client.call_tool("fetch", {"url": url})
            assert not result.is_error, result.content
            assert result.structured_content.items() >= page.items()
        assert len(requests) == 1
        assert requests[0].method == "POST"
        assert str(requests[0].url) == "https://api.deepseek.com/v1/tools/fetch"
        assert requests[0].headers["Authorization"] == "Bearer test-only"
        assert json.loads(requests[0].content) == {"url": url}

    asyncio.run(check())
