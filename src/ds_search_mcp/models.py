"""Shapes returned by the standalone DeepSeek web APIs."""

from pydantic import BaseModel, ConfigDict, Field


class WebResult(BaseModel):
    model_config = ConfigDict(strict=True)

    title: str
    url: str
    snippet: str
    summary: str
    content: str
    rerank_score: float = Field(ge=0, le=3)
    authority: int = Field(ge=-1, le=4)
    site_name: str | None
    site_icon: str | None
    date: str | None
    content_truncated: bool = False


class SearchResults(BaseModel):
    results: list[WebResult]

    def limit_page_text(self) -> None:
        """Budget optional full text, not citations or summaries, across the returned sources."""
        cap = min(6000, 24000 // max(1, len(self.results)))
        for row in self.results:
            row.content_truncated = len(row.content) > cap
            row.content = row.content[:cap]


class Page(BaseModel):
    title: str
    content: str


class PageWindow(Page):
    url: str
    total_chars: int
    offset: int
    next_offset: int | None

    @classmethod
    def from_page(cls, page: Page, url: str, offset: int, max_chars: int) -> "PageWindow":
        total = len(page.content)
        end = offset + max_chars
        return cls(
            title=page.title,
            url=url,
            total_chars=total,
            offset=offset,
            content=page.content[offset:end],
            next_offset=end if end < total else None,
        )
