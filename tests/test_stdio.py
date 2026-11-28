import asyncio
import shutil

from mcp import Client, StdioServerParameters
from mcp.types import TextContent


def test_packaged_entrypoint_over_stdio_without_credentials(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    command = shutil.which("ds-search-mcp")
    assert command is not None

    async def check():
        params = StdioServerParameters(command=command, env={"DEEPSEEK_API_KEY": ""})
        async with Client(params, read_timeout_seconds=10) as client:
            assert client.server_info and client.server_info.name == "ds-search-mcp"
            listing = await client.list_tools()
            assert {tool.name for tool in listing.tools} == {"search", "fetch"}
            assert all(tool.output_schema for tool in listing.tools)
            assert all(
                tool.annotations and tool.annotations.read_only_hint for tool in listing.tools
            )
            for name, args in [
                ("search", {"query": "MCP"}),
                ("fetch", {"url": "https://example.org"}),
            ]:
                result = await client.call_tool(name, args)
                assert result.is_error
                assert isinstance(result.content[0], TextContent)
                assert "DEEPSEEK_API_KEY" in result.content[0].text

    asyncio.run(check())
