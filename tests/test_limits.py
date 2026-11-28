import json

import httpx2 as httpx


def test_unset_original_question_and_localization_are_not_forwarded(call):
    result, requests = call(
        "search", {"query": " q ", "ori_question": None}, httpx.Response(200, json={"results": []})
    )
    assert not result.is_error
    assert json.loads(requests[0].content) == {"query": " q ", "count": 10, "need_content": False}


def test_fetch_window_is_local_marks_continuation_and_counts_unicode(call):
    body = {"title": "Page", "content": "12🦊аб3"}
    url = "https://example.org/a"
    for start, size, expected, following in [
        (0, 3, "12🦊", 3),
        (3, 8, "аб3", None),
        (6, 2, "", None),
    ]:
        result, requests = call(
            "fetch",
            {"url": url, "offset": start, "max_chars": size},
            httpx.Response(200, json=body),
        )
        assert not result.is_error
        assert json.loads(requests[0].content) == {"url": url}
        assert result.structured_content == {
            "title": "Page",
            "url": url,
            "content": expected,
            "total_chars": 6,
            "offset": start,
            "next_offset": following,
        }


def test_oversized_wire_body_is_an_explicit_error(call):
    result, requests = call(
        "fetch",
        {"url": "https://example.org/a"},
        httpx.Response(200, json={"title": "T", "content": "x" * (4 << 20)}),
    )
    assert len(requests) == 1
    assert result.is_error
    assert "size limit" in result.content[0].text
