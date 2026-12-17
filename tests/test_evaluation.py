"""Proposal acceptance cases for the bundled Bookstore and report exports."""

import json

import httpx
import pytest

from api_sentinel.agent import run_agent
from api_sentinel.client import SentinelError
from api_sentinel.reporting import export_report
from api_sentinel.tools import ToolSession


def send(session, tool, **args):
    result = session.dispatch(tool, json.dumps(args))
    assert result["ok"], result
    return result["result"]


@pytest.mark.parametrize("mode", ["corrected", "vulnerable"])
def test_labeled_fixture_matrix(mode):
    session = ToolSession(mode)
    send(session, "parse_openapi", spec_id="bookstore")
    for sample in ("public_book", "owner_order", "other_user_order", "anonymous_order",
                   "admin_stats", "user_stats", "user_profile"):
        send(session, "test_endpoint", sample_id=sample)
    labels = {"cross_user_order": "API1:2023", "anonymous_order": "API2:2023",
              "admin_role": "API5:2023", "profile_fields": "API3:2023"}
    for key in ["public_book", *labels]:
        send(session, "check_security_rules", check_id=key)
    report = send(session, "generate_report", format="json")
    expected = labels if mode == "vulnerable" else {}
    assert {f["check_id"]: f["category"] for f in report["findings"]} == expected
    assert len(report["checks"]) == 5 and not report["untested_checks"]
    for check in report["checks"]:
        assert check["outcome"] == ("fail" if check["check_id"] in expected else "pass")
    ids = {o["observation_id"] for o in report["observations"]}
    for finding in report["findings"]:
        assert finding["method"] == "GET" and finding["path"].startswith("/api/")
        assert finding["severity"] and finding["confidence"] and finding["recommendation"]
        assert finding["evidence_ids"] and set(finding["evidence_ids"]) <= ids
    assert "Synthetic internal-only field" not in json.dumps(report)


@pytest.mark.parametrize("corruption", ["unrelated", "duplicate", "identity", "verdict"])
def test_report_rejects_inconsistent_evidence(corruption):
    session = ToolSession()
    send(session, "parse_openapi", spec_id="bookstore")
    for sample in ("public_book", "user_profile"):
        send(session, "test_endpoint", sample_id=sample)
    send(session, "check_security_rules", check_id="public_book")
    send(session, "generate_report", format="json")
    book = session.observations["public_book"]
    profile = session.observations["user_profile"]
    if corruption == "unrelated":
        session.checks["public_book"].evidence_ids = [profile.observation_id]
    elif corruption == "duplicate":
        profile.observation_id = book.observation_id
    elif corruption == "identity":
        book.identity = "admin"
    else:
        session.checks["public_book"].outcome = "fail"
    output = session.dispatch("generate_report", '{"format":"json"}')
    assert not output["ok"] and session.report is None


def message(name, **args):
    return {"role": "assistant", "tool_calls": [{"id": name, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}]}


def test_export_preserves_partial_status_and_redaction(tmp_path):
    responses = iter([message("parse_openapi", spec_id="bookstore"),
                      message("update_plan", check_ids=["profile_fields", "public_book"],
                              reason="Check profile and public access", evidence_ids=[]),
                      message("test_endpoint", sample_id="user_profile"),
                      message("check_security_rules", check_id="profile_fields"),
                      message("generate_report", format="json"),
                      {"role": "assistant", "content": "unsupported model claim"}])
    run = run_agent("Check", "vulnerable", planning=True, state_dir=tmp_path,
                    complete=lambda *_: next(responses))
    folder = export_report(run, tmp_path)
    assert export_report(run, tmp_path) != folder
    data = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    md = (folder / "report.md").read_text(encoding="utf-8")
    assert data["execution_status"] == "partial" and "partial" in md
    assert data["findings"][0]["recommendation"] in md
    assert "public_book" in data["untested_checks"] and "public_book" in md
    assert data["checks"][0]["evidence_ids"][0] in md
    for text in (md, json.dumps(data)):
        assert "unsupported model claim" not in text and "Synthetic internal-only field" not in text
    with pytest.raises(SentinelError, match="export"):
        export_report(run, folder / "report.md")


def test_redirect_cannot_leave_the_fixture(monkeypatch):
    session = ToolSession()
    send(session, "parse_openapi", spec_id="bookstore")
    calls = []

    def redirect(client, path, **kwargs):
        calls.append((path, client.follow_redirects))
        return httpx.Response(302, headers={"Location": "https://example.invalid"}, json={})

    monkeypatch.setattr("api_sentinel.tools.TestClient.get", redirect)
    output = session.dispatch("test_endpoint", '{"sample_id":"public_book"}')
    assert calls == [("/api/books/15", False)] and not session.observations
    assert not output["ok"] and "redirect" in output["error"]
    assert "example.invalid" not in json.dumps(session.events)


def test_failed_baseline_changes_next_step(monkeypatch, tmp_path):
    replies = iter([httpx.Response(404, json={}), httpx.Response(403, json={}),
                    httpx.Response(200, json={"id": 101, "owner_id": "user_a"})])
    monkeypatch.setattr("api_sentinel.tools.TestClient.get", lambda *_a, **_kw: next(replies))
    responses = iter([message("parse_openapi", spec_id="bookstore"),
                      message("update_plan", check_ids=["cross_user_order"], reason="Order", evidence_ids=[]),
                      message("test_endpoint", sample_id="owner_order"),
                      message("test_endpoint", sample_id="other_user_order"),
                      message("check_security_rules", check_id="cross_user_order")])

    def complete(messages, tools):
        initial = next(responses, None)
        if initial:
            return initial
        result = json.loads(messages[-1]["content"])["result"]
        if result.get("outcome") == "inconclusive":
            return message("test_endpoint", sample_id="owner_order")
        if "observation_id" in result:
            return message("check_security_rules", check_id="cross_user_order")
        if result.get("outcome") == "pass":
            return message("generate_report", format="json")
        return {"role": "assistant", "content": "Done."}

    run = run_agent("Check", planning=True, state_dir=tmp_path, complete=complete)
    assert run.trace[4]["output"]["result"]["outcome"] == "inconclusive"
    assert run.trace[5]["arguments"]["sample_id"] == "owner_order"
    assert run.execution_status == "completed" and not run.report["findings"]
    assert run.report["checks"][0]["evidence_ids"] == ["obs-006", "obs-004"]
