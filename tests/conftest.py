"""Drive a real MCP client and server; substitute only the provider transport."""

import asyncio

import httpx2 as httpx
import pytest
from mcp import Client

from ds_search_mcp.server import make_server


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-only")

    def perform(tool, arguments, response):
        requests = []

        def handle(request):
            requests.append(request)
            if isinstance(response, Exception):
                raise response
            return response

        async def check():
            async with Client(make_server(transport=httpx.MockTransport(handle))) as client:
                return await client.call_tool(tool, arguments)

        return asyncio.run(check()), requests

    return perform
