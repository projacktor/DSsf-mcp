import httpx2 as httpx
import pytest


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("search", {"query": ""}),
        ("search", {"query": " \u3000\t"}),
        ("search", {"query": "🪶" * 129}),
        ("search", {"query": "q", "count": 0}),
        ("search", {"query": "q", "count": 51}),
        ("search", {"query": "q", "ori_question": ""}),
        ("search", {"query": "q", "ori_question": "雪" * 129}),
        ("search", {"query": "q", "localization": "not an IP"}),
        ("fetch", {"url": "file:///article"}),
        ("fetch", {"url": "https:///article"}),
        ("fetch", {"url": "https://name:private@example.org"}),
        ("fetch", {"url": "https://@example.org/"}),
        ("fetch", {"url": "https://exa\nmple.org/"}),
        ("fetch", {"url": "https://example.org:99999/"}),
        ("fetch", {"url": "https://example.org/" + "x" * 8192}),
    ],
)
def test_invalid_input_never_reaches_deepseek(call, tool, args):
    result, requests = call(tool, args, httpx.Response(200, json={}))
    assert requests == []
    assert result.is_error


@pytest.mark.parametrize("count", [1, 50])
def test_search_accepts_unicode_and_count_boundaries(call, count):
    result, requests = call(
        "search", {"query": "🪶" * 128, "count": count}, httpx.Response(200, json={"results": []})
    )
    assert len(requests) == 1
    assert not result.is_error
    assert result.structured_content == {"results": []}
