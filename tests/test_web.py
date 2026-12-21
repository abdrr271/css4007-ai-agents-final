import json
from pathlib import Path
from shutil import copyfile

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


@pytest.mark.parametrize("mode, expected", [
    ("vulnerable", {"cross_user_order": "fail", "admin_role": "fail"}),
    ("corrected", {"cross_user_order": "pass"}),
])
def test_offline_replay_preserves_branch_and_evidence(browser, monkeypatch, mode, expected):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    config = browser.get("/config").json()
    assert config["live"] is False
    run = config["examples"][mode]
    assert run["mode"] == mode and run["execution_status"] == "completed"
    seen = set()
    plans = []
    outcomes = {}
    for step in run["actions"]:
        if step["tool"] == "test_endpoint":
            seen.add(step["observation"]["observation_id"])
        elif step["tool"] == "check_security_rules":
            check = step["check"]
            assert check["evidence_ids"] and set(check["evidence_ids"]) <= seen
            outcomes[check["check_id"]] = check["outcome"]
        elif step["tool"] == "update_plan":
            if plans:
                assert outcomes.get("cross_user_order") == "fail"
                refs = step["arguments"]["evidence_ids"]
                assert refs and set(refs) <= seen
            plans.append(step["arguments"]["check_ids"])
    assert plans == ([["cross_user_order"], list(expected)] if mode == "vulnerable"
                     else [["cross_user_order"]])
    assert outcomes == expected
    assert {c["check_id"]: c["outcome"] for c in run["report"]["checks"]} == expected
    assert all(ref in run["markdown"] for ref in seen)


def test_unconfigured_live_run_never_returns_recorded_findings(browser, monkeypatch, tmp_path):
    recording = Path("reports/evidence/final/rehearsal.json")
    (tmp_path / recording).parent.mkdir(parents=True)
    copyfile(recording, tmp_path / recording)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert browser.get("/config").json()["examples"]["corrected"]["report"]
    response = browser.post("/run", json=GOAL, headers=HEADERS)
    events = [json.loads(line) for line in response.iter_lines()]
    assert len(events) == 1
    end = events[0]["end"]
    assert end["stop_reason"] == "model_error" and end["execution_status"] == "failed"
    assert "report" not in end and "markdown" not in end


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
