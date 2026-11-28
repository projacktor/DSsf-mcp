import json

import httpx2 as httpx
import pytest


@pytest.mark.parametrize("question", ["null", "[]", '{"q":1}', "  null  "])
def test_original_question_that_looks_like_json_is_still_text(call, question):
    result, requests = call(
        "search",
        {"query": "q", "ori_question": question},
        httpx.Response(200, json={"results": []}),
    )
    assert not result.is_error, result.content
    assert json.loads(requests[0].content)["ori_question"] == question


@pytest.mark.parametrize("invalid", [[], {}, 7, True])
def test_original_question_rejects_non_strings_except_null(call, invalid):
    result, requests = call(
        "search",
        {"query": "q", "ori_question": invalid},
        httpx.Response(200, json={"results": []}),
    )
    assert result.is_error
    assert requests == []
