import json

import pytest
from fastapi.testclient import TestClient

from api_sentinel.web import HOST, create_dashboard

URL = "http://" + HOST
HEADERS = {"Origin": URL, "X-Sentinel": "1"}
GOAL = {"goal": "Check the public book", "mode": "corrected"}


@pytest.fixture
def browser():
    with TestClient(create_dashboard(), base_url=URL) as client:
        yield client


def test_recordings_and_dashboard_are_local(browser, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "private-test-value")
    response = browser.get("/config")
    assert "private-test-value" not in response.text
    assert response.json()["live"]
    examples = response.json()["examples"]
    assert len(examples["vulnerable"]["report"]["findings"]) == 2
    assert examples["corrected"]["report"]["findings"] == []
    assert browser.get("/").status_code == 200
    assert browser.get("/.env").status_code == 404
    assert browser.get("/", headers={"Host": "example.invalid"}).status_code == 403


def test_cross_origin_and_unapproved_inputs(browser):
    assert browser.post("/run", json=GOAL).status_code == 403
    assert browser.post("/run", json=GOAL, headers={**HEADERS, "Origin": "https://example.invalid"}).status_code == 403
    for extra in [{"mode": "other"}, {"goal": "  "}, {"state_dir": "external"}]:
        assert browser.post("/run", json={**GOAL, **extra}, headers=HEADERS).status_code == 422


def test_streaming_run_uses_real_dispatcher_and_redacted_report(browser, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    turns = iter([("parse_openapi", {"spec_id": "bookstore"}),
                  ("update_plan", {"check_ids": ["public_book"], "reason": "omit-me", "evidence_ids": []}),
                  ("test_endpoint", {"sample_id": "public_book"}),
                  ("check_security_rules", {"check_id": "public_book"}),
                  ("generate_report", {"format": "json"})])

    def scripted(*args, **kwargs):
        item = next(turns, None)
        if not item:
            return {"role": "assistant", "content": "Done"}
        name, params = item
        return {"role": "assistant", "tool_calls": [{"id": name, "function": {
            "name": name, "arguments": json.dumps(params)}}]}

    monkeypatch.setattr("api_sentinel.agent.request_tool_turn", scripted)
    response = browser.post("/run", json=GOAL, headers=HEADERS)
    assert "omit-me" not in response.text and "checkpoint_path" not in response.text
    *events, last = [json.loads(line) for line in response.iter_lines()]
    assert len(events) == 5
    assert events[2]["step"]["observation"]["status_code"] == 200
    assert last["end"]["execution_status"] == "completed"
    assert last["end"]["report"]["findings"] == []
    assert "obs-003" in last["end"]["markdown"]
