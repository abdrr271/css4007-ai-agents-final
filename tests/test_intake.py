import json

import httpx
import pytest

from api_sentinel.client import SentinelError, request_intake


def valid_content():
    return {"summary": "Review the local Bookstore API.",
            "suggested_checks": ["Compare private order access between synthetic users."],
            "required_information": ["Provide the owner-approved access policy."],
            "limitations": ["No target API requests have been performed."],
            "assessment_status": "not_performed"}


def envelope(content=None, finish="stop"):
    return {"choices": [{"finish_reason": finish, "message": {
        "content": json.dumps(valid_content() if content is None else content)}}]}


def call(handler, goal="Review my Bookstore API"):
    return request_intake(goal, api_key="test-key", transport=httpx.MockTransport(handler))


def test_success_uses_real_adapter_with_mock_http():
    def handler(request):
        assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        payload = json.loads(request.content)
        assert payload["response_format"]["json_schema"]["strict"] is True
        assert payload["messages"][1]["content"] == "Review my Bookstore API"
        assert "tools" not in payload
        return httpx.Response(200, json=envelope())
    assert call(handler).assessment_status == "not_performed"


@pytest.mark.parametrize("goal", [" ", "x" * 4001])
def test_invalid_goal_never_sends_request(goal):
    def forbidden(request):
        pytest.fail("Invalid goal reached transport")
    with pytest.raises(SentinelError, match="Goal must"):
        call(forbidden, goal)


def test_missing_credentials(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(SentinelError, match="Set OPENROUTER_API_KEY"):
        request_intake("Review my API")


@pytest.mark.parametrize("status", [400, 401, 402, 403, 404, 429, 500, 302])
def test_http_errors_do_not_leak_payload_or_retry(status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status, text="PRIVATE_PROVIDER_PAYLOAD", headers={"Location": "https://example.com"})
    with pytest.raises(SentinelError) as caught:
        call(handler)
    assert "PRIVATE_PROVIDER_PAYLOAD" not in str(caught.value)
    assert "test-key" not in str(caught.value)
    assert len(calls) == 1


@pytest.mark.parametrize("error", [httpx.ReadTimeout, httpx.ConnectError])
def test_network_failure_is_sanitized(error):
    def handler(request):
        raise error("secret test-key", request=request)
    with pytest.raises(SentinelError) as caught:
        call(handler)
    assert "test-key" not in str(caught.value)


@pytest.mark.parametrize("body", [[], {}, {"choices": []}, envelope(finish="length"),
    envelope({**valid_content(), "assessment_status": "completed"}),
    envelope({**valid_content(), "suggested_checks": []}),
    envelope({**valid_content(), "summary": 123}),
    envelope({**valid_content(), "confirmed_vulnerability": "invented"}),
    {"error": {"message": "secret"}},
    {"choices": [{"finish_reason": "stop", "message": {"content": "not JSON"}}]}])
def test_malformed_or_false_completion_rejected(body):
    with pytest.raises(SentinelError, match="invalid structured"):
        call(lambda request: httpx.Response(200, json=body))


def test_non_json_provider_response():
    with pytest.raises(SentinelError, match="invalid structured"):
        call(lambda request: httpx.Response(200, text="<html>error</html>"))


def test_bad_model_rejected():
    with pytest.raises(SentinelError, match="provider/model"):
        request_intake("Review API", api_key="test-key", model="https://example.com")
