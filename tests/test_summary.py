"""Presentation mode exercises the same workflow, status and checkpoints as JSON."""

import json
import sys
from pathlib import Path

from api_sentinel.__main__ import main


def action(name, **args):
    return {"role": "assistant", "tool_calls": [{"type": "function", "id": name,
            "function": {"name": name, "arguments": json.dumps(args)}}], "_total_tokens": 12}


def execute(monkeypatch, tmp_path, turns, *options):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["api-sentinel", "workflow", "Review Bookstore", *options])
    responses = iter(turns)
    monkeypatch.setattr("api_sentinel.agent.request_tool_turn", lambda *_a, **_kw: next(responses))
    return main()


def planned():
    return [action("parse_openapi", spec_id="bookstore"),
            action("update_plan", check_ids=["public_book"], reason="private comment", evidence_ids=[]),
            action("test_endpoint", sample_id="public_book"),
            action("check_security_rules", check_id="public_book")]


FINISH = {"role": "assistant", "content": "Unverified claim"}


def test_revision_links_to_evidence_and_matches_export(monkeypatch, tmp_path, capsys):
    turns = planned() + [
        action("update_plan", check_ids=["public_book", "profile_fields"],
               reason="Review the second check", evidence_ids=["obs-003"]),
        action("test_endpoint", sample_id="user_profile"),
        action("check_security_rules", check_id="profile_fields"),
        action("generate_report", format="json"), FINISH]
    assert execute(monkeypatch, tmp_path, turns, "--summary", "--mode", "vulnerable",
                   "--report-dir", "reports") == 0
    output = capsys.readouterr().out
    assert "v2 public_book, profile_fields using obs-003" in output
    assert "API3:2023 Medium | profile_fields | GET /api/profile" in output
    assert "completed | model_finished" in output and "Untested |" in output
    assert "private comment" not in output and "Unverified claim" not in output
    saved = json.loads(next(Path("reports").glob("*/report.json")).read_text())
    assert saved["findings"][0]["evidence_ids"] == ["obs-006"]
    state = json.loads(next(Path(".private/runs").glob("*.json")).read_text())
    assert state["report"]["checks"] == saved["checks"]


def test_summary_reports_interruption_after_report(monkeypatch, tmp_path, capsys):
    turns = planned() + [action("generate_report", format="json")]
    assert execute(monkeypatch, tmp_path, turns, "--summary", "--max-tool-calls", "5") == 1
    output = capsys.readouterr().out
    assert "partial | tool_limit" in output and "Current report" in output


def test_stale_report_not_summarized(monkeypatch, tmp_path, capsys):
    turns = planned() + [action("generate_report", format="json"),
                         action("test_endpoint", sample_id="public_book"), FINISH]
    assert execute(monkeypatch, tmp_path, turns, "--summary") == 1
    output = capsys.readouterr().out
    assert "No current report" in output and "Current report |" not in output


def test_summary_denial_hides_invalid_payload(monkeypatch, tmp_path, capsys):
    denied = action("unregistered_action", value="hidden content")
    assert execute(monkeypatch, tmp_path, [denied] * 3, "--summary") == 1
    output = capsys.readouterr().out
    assert "hidden content" not in output and output.count("ERROR") == 3
    assert "failed | repeated_tool_error" in output


def test_full_json_stays_default(monkeypatch, tmp_path, capsys):
    assert execute(monkeypatch, tmp_path, [FINISH]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["execution_status"] == "answered" and data["trace"] == []
