import httpx2 as httpx
import pytest


@pytest.mark.parametrize("missing", ["", "  "])
def test_missing_key_lists_tools_but_never_calls_upstream(call, monkeypatch, missing):
    monkeypatch.setenv("DEEPSEEK_API_KEY", missing)
    result, requests = call("search", {"query": "q"}, httpx.Response(200, json={"results": []}))
    assert not requests
    assert result.is_error
    assert "DEEPSEEK_API_KEY" in result.content[0].text


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (400, "invalid"),
        (401, "key"),
        (402, "balance"),
        (403, "policy"),
        (404, "content"),
        (408, "retry"),
        (413, "large"),
        (429, "retry"),
        (500, "retry"),
        (504, "retry"),
        (302, "redirect"),
    ],
)
def test_http_errors_are_actionable_without_replays_or_upstream_text(call, status, message):
    response = httpx.Response(
        status,
        headers={"Retry-After": "7", "Location": "https://example.net"},
        json={"error": {"message": "PRIVATE-DIAGNOSTIC", "type": "error"}},
    )
    result, requests = call("fetch", {"url": "https://example.com"}, response)
    assert len(requests) == 1
    assert result.is_error and result.structured_content is None
    text = result.content[0].text
    assert f"HTTP {status}" in text and message in text.lower()
    assert "PRIVATE-DIAGNOSTIC" not in text and "test-only" not in text
    if status == 429:
        assert "7" in text


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.ReadTimeout("PRIVATE-DIAGNOSTIC"), "timeout"),
        (httpx.ConnectError("PRIVATE-DIAGNOSTIC"), "network"),
        (httpx.Response(200, content=b"PRIVATE-DIAGNOSTIC"), "invalid"),
        (httpx.Response(200, json={"results": [{}]}), "invalid"),
    ],
)
def test_transport_and_contract_errors_do_not_leak_values(call, response, message):
    result, requests = call("search", {"query": "q"}, response)
    assert len(requests) == 1
    assert result.is_error
    assert message in result.content[0].text.lower()
    assert "PRIVATE-DIAGNOSTIC" not in result.content[0].text
