"""Tool argument types; validation must not rewrite operators, URLs, or Unicode."""

from ipaddress import ip_address
from typing import TYPE_CHECKING, Annotated
from urllib.parse import urlsplit

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field, ValidateAs

Query = Annotated[
    str,
    Field(
        min_length=1,
        max_length=128,
        pattern=r"\S",
        description="1–128 Unicode characters. Supports site:, -site:, "
        'lang:, after:, before:, exclusions and "quoted phrases".',
    ),
]
Count = Annotated[int, Field(strict=True, ge=1, le=50, description="Number of results.")]
_NullableQuestion = Annotated[str, Field(strict=True, min_length=1, max_length=128)] | None
if TYPE_CHECKING:
    Question = _NullableQuestion
else:
    # MCP JSON-decodes strings for non-str fields, turning e.g. "null" into None.
    # Expose str to MCP and let Pydantic use the nullable type for validation and schema.
    Question = Annotated[str, ValidateAs(_NullableQuestion, lambda value: value)]

PageURL = Annotated[
    str,
    Field(
        min_length=1,
        max_length=8192,
        description="HTTP(S) page URL with a host and no credentials.",
    ),
]


def check_localization(value: str) -> None:
    if value:
        try:
            ip_address(value)
        except ValueError:
            raise ToolError("localization must be empty or a valid IP address.") from None


def check_url(url: str) -> None:
    try:
        parts = urlsplit(url)
        if (
            parts.scheme in {"http", "https"}
            and parts.hostname
            and parts.username is None
            and "\\" not in url
            and not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url)
        ):
            # Accessing .port validates its syntax and range without normalizing the URL.
            _ = parts.port
            return
    except ValueError:
        pass
    raise ToolError("Expected an absolute HTTP(S) URL with a host and no credentials.")
