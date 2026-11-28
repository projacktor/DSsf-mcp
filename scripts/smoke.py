"""Exercise the installed server across stdio; network checks are explicitly opt-in."""

import argparse
import asyncio
import os
import shutil

from mcp import Client, StdioServerParameters
from mcp.types import CallToolResult, TextContent


def data(result: CallToolResult) -> dict:
    if result.is_error:
        text = next((part.text for part in result.content if isinstance(part, TextContent)), "")
        raise SystemExit(f"Tool failed: {text}")
    if result.structured_content is None:
        raise SystemExit("Expected a structured result")
    return result.structured_content


async def smoke(live: bool) -> None:
    command = shutil.which("ds-search-mcp")
    if not command:
        raise SystemExit("Run this script using uv run --locked.")
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip() if live else ""
    if live and not key:
        raise SystemExit("--live needs DEEPSEEK_API_KEY in the environment.")
    params = StdioServerParameters(command=command, env={"DEEPSEEK_API_KEY": key})
    async with Client(params, read_timeout_seconds=75) as client:
        names = sorted(t.name for t in (await client.list_tools()).tools)
        if names != ["fetch", "search"]:
            raise SystemExit(f"Unexpected tool list: {names}")
        print(f"MCP {client.protocol_version}; tools: {', '.join(names)}")
        if live:
            found = data(
                await client.call_tool("search", {"query": "DeepSeek API docs", "count": 1})
            )
            page = data(await client.call_tool("fetch", {"url": "https://api-docs.deepseek.com/"}))
            print(
                f"search: {len(found['results'])} result(s); "
                f"fetch: {page['total_chars']} characters"
            )
        else:
            result = await client.call_tool("search", {"query": "test"})
            if not result.is_error or not any(
                isinstance(p, TextContent) and "DEEPSEEK_API_KEY" in p.text for p in result.content
            ):
                raise SystemExit("Expected a missing-key error without an upstream call")
            print("Missing-key error: OK (no upstream requests)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="call each paid DeepSeek endpoint once")
    asyncio.run(smoke(parser.parse_args().live))
