"""Authenticated, single-attempt HTTP calls to DeepSeek's two standalone endpoints."""

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal, TypeVar

import httpx2 as httpx
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ValidationError

Result = TypeVar("Result", bound=BaseModel)
_TIMEOUT = 60
MAX_RESPONSE_BYTES = 4 * 1024 * 1024


@asynccontextmanager
async def open_client(
    transport: httpx.AsyncBaseTransport | None = None,
) -> AsyncIterator[httpx.AsyncClient]:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    async with httpx.AsyncClient(
        base_url="https://api.deepseek.com/v1/tools/",
        headers={"Authorization": f"Bearer {key}"} if key else {},
        timeout=httpx.Timeout(45, connect=5, pool=5),
        follow_redirects=False,
        transport=transport,
    ) as client:
        yield client


_STATUS_HINTS = {
    400: "invalid request; check the tool arguments.",
    401: "invalid API key; check DEEPSEEK_API_KEY.",
    402: "insufficient balance; top up the DeepSeek account.",
    403: "request rejected by access policy.",
    404: "no usable page content; try another URL.",
    408: "request timed out; wait before retrying.",
    413: "request too large; shorten the input.",
    429: "rate limit; wait before retrying.",
}


def status_error(response: httpx.Response) -> ToolError:
    status = response.status_code
    hint = _STATUS_HINTS.get(status, "unexpected provider status.")
    if 300 <= status < 400:
        hint = "redirect refused."
    elif 500 <= status < 600:
        hint = "service unavailable; wait before retrying."
    wait = response.headers.get("Retry-After", "")
    if status in (429, 503) and wait.isascii() and wait.isdecimal() and len(wait) <= 9:
        hint += f" Retry-After: {wait} seconds."
    return ToolError(f"DeepSeek HTTP {status}: {hint}")


async def request(
    client: httpx.AsyncClient,
    tool: Literal["search", "fetch"],
    body: dict[str, object],
    model: type[Result],
) -> Result:
    if "Authorization" not in client.headers:
        raise ToolError("Set DEEPSEEK_API_KEY in the MCP server environment and restart it.")
    try:
        async with asyncio.timeout(_TIMEOUT):
            async with client.stream("POST", tool, json=body) as response:
                if response.status_code != 200:
                    raise status_error(response)
                data = bytearray()
                async for chunk in response.aiter_bytes(chunk_size=64 * 1024):
                    if len(data) + len(chunk) > MAX_RESPONSE_BYTES:
                        raise ToolError(
                            "DeepSeek response exceeds the 4 MiB size limit. "
                            "For search, lower count or disable need_content."
                        )
                    data.extend(chunk)
            return model.model_validate_json(data)
    except (TimeoutError, httpx.TimeoutException):
        raise ToolError("DeepSeek timeout. Wait before retrying.") from None
    except httpx.RequestError:
        raise ToolError("DeepSeek network error; check connectivity before retrying.") from None
    except ValidationError:
        raise ToolError(
            "DeepSeek returned invalid JSON or an unexpected response schema."
        ) from None
