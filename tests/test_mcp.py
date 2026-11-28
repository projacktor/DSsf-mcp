import asyncio

from mcp import Client


def test_discovery_exposes_just_search_and_fetch():
    from ds_search_mcp.server import make_server

    async def check():
        async with Client(make_server()) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
            assert set(tools) == {"search", "fetch"}
            assert tools["search"].input_schema["required"] == ["query"]
            assert tools["fetch"].input_schema["required"] == ["url"]

    asyncio.run(check())
