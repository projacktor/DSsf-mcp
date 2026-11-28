import asyncio
import json

import httpx2 as httpx
from mcp import Client

from ds_search_mcp.server import make_server


def test_search_forwards_query_and_returns_ranked_metadata(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-only")
    query = '  "точная фраза" site:example.org -site:example.net lang:ru  '
    arguments = {
        "query": query,
        "count": 2,
        "ori_question": "Какие есть источники?",
        "localization": "2001:db8::a",
        "need_content": True,
    }
    item = {
        "title": "A page",
        "url": "https://example.org/one",
        "snippet": "A snippet",
        "summary": "A longer summary",
        "content": "# Page",
        "rerank_score": 2.5,
        "authority": -1,
        "site_name": None,
        "site_icon": None,
        "date": None,
    }
    requests = []

    def handle(req):
        requests.append(req)
        return httpx.Response(200, json={"results": [item]})

    async def check():
        async with Client(make_server(transport=httpx.MockTransport(handle))) as client:
            result = await client.call_tool("search", arguments)
            assert not result.is_error, result.content
            assert result.structured_content["results"][0].items() >= item.items()
        assert len(requests) == 1
        request = requests[0]
        assert (request.method, str(request.url)) == (
            "POST",
            "https://api.deepseek.com/v1/tools/search",
        )
        assert request.headers["Authorization"] == "Bearer test-only"
        assert request.headers["Content-Type"] == "application/json"
        assert json.loads(request.content) == arguments

    asyncio.run(check())
