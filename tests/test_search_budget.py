import httpx2 as httpx


def test_search_bounds_optional_full_text_without_dropping_sources(call):
    item = {
        "title": "T",
        "url": "https://example.org/a",
        "snippet": "s",
        "summary": "summary",
        "site_icon": None,
        "site_name": None,
        "date": None,
        "content": "雪" * 24001,
        "rerank_score": 1.5,
        "authority": 3,
    }
    result, _ = call(
        "search",
        {"query": "q", "need_content": True},
        httpx.Response(200, json={"results": [item, {**item, "url": "https://example.org/b"}]}),
    )
    assert not result.is_error
    rows = result.structured_content["results"]
    assert [row["url"] for row in rows] == ["https://example.org/a", "https://example.org/b"]
    assert all(row["summary"] == item["summary"] and row["content_truncated"] for row in rows)
    assert all(0 < len(row["content"]) < len(item["content"]) for row in rows)
    assert sum(len(row["content"]) for row in rows) <= 24000
