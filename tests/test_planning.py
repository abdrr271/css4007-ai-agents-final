import json
from pathlib import Path

import pytest

from api_sentinel.agent import run_agent
from api_sentinel.client import SentinelError
from api_sentinel.planning import CheckpointStore, PlannedSession


def send(session, name, **args):
    return session.dispatch(name, json.dumps(args))


def prepared():
    session = PlannedSession("vulnerable")
    send(session, "parse_openapi", spec_id="bookstore")
    assert send(session, "update_plan", check_ids=["cross_user_order"], reason="Check object access", evidence_ids=[])["ok"]
    return session


def test_plan_required_before_execution():
    session = PlannedSession()
    send(session, "parse_openapi", spec_id="bookstore")
    assert not send(session, "test_endpoint", sample_id="public_book")["ok"]
    assert not session.observations


def test_plan_progress_replanning_and_preserved_independent_results():
    session = prepared()
    assert session.progress()["steps"][0]["status"] == "needs_samples"
    for sample in ("owner_order", "other_user_order"):
        send(session, "test_endpoint", sample_id=sample)
    assert session.progress()["steps"][0]["status"] == "needs_evaluation"
    send(session, "check_security_rules", check_id="cross_user_order")
    assert session.progress()["steps"][0]["status"] == "fail"
    evidence = session.observations["other_user_order"].observation_id
    assert send(session, "update_plan", check_ids=["cross_user_order", "admin_role"],
                reason="Cross-user exposure observed; check role access next", evidence_ids=[evidence])["ok"]
    for sample in ("admin_stats", "user_stats"):
        send(session, "test_endpoint", sample_id=sample)
    assert "cross_user_order" in session.checks
    send(session, "check_security_rules", check_id="admin_role")
    send(session, "generate_report", format="json")
    assert session.outcome("model_finished") == "completed"
    send(session, "test_endpoint", sample_id="owner_order")
    assert "cross_user_order" not in session.checks and "admin_role" in session.checks
    assert session.outcome("model_finished") == "partial"


@pytest.mark.parametrize("checks,ids", [(["admin_role"], []),
    (["cross_user_order", "admin_role"], ["invented"]),
    (["cross_user_order", "cross_user_order"], []),
    (["unknown"], []), ([], [])])
def test_invalid_revisions_rejected(checks, ids):
    session = prepared()
    assert not send(session, "update_plan", check_ids=checks, reason="Change", evidence_ids=ids)["ok"]
    assert len(session.plan_history) == 1


def test_out_of_plan_action_rejected():
    session = prepared()
    assert not send(session, "test_endpoint", sample_id="admin_stats")["ok"]
    assert not session.observations


def test_early_model_finish_does_not_claim_completion(tmp_path):
    calls = iter([
        message("parse_openapi", spec_id="bookstore"),
        message("update_plan", check_ids=["public_book"], reason="Check public access", evidence_ids=[]),
        {"role": "assistant", "content": "Everything is secure."}])
    run = run_agent("Check", planning=True, state_dir=tmp_path, complete=lambda *_: next(calls))
    assert run.execution_status == "partial" and run.report is None
    saved = json.loads(Path(run.checkpoint_path).read_text())
    assert saved["execution_status"] == "partial"
    assert saved["progress"]["steps"][0]["missing_samples"] == ["public_book"]


def message(name, **args):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": name,
        "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


def test_checkpoint_written_before_next_model_call_and_on_error(tmp_path):
    index = 0
    def complete(*_):
        nonlocal index
        state = json.loads(next(tmp_path.glob('run-*.json')).read_text())
        if index == 0:
            assert state["tool_calls"] == 0
            index += 1
            return message("parse_openapi", spec_id="bookstore")
        assert state["tool_calls"] == 1
        raise SentinelError("Provider unavailable")
    run = run_agent("Check", planning=True, state_dir=tmp_path, complete=complete)
    state = json.loads(Path(run.checkpoint_path).read_text())
    assert state["stop_reason"] == "model_error"
    assert state["execution_status"] == "failed"
    assert "messages" not in state and "reasoning_details" not in state


def test_atomic_state_and_unique_filenames(tmp_path):
    first, second = CheckpointStore(tmp_path), CheckpointStore(tmp_path)
    first.save({"version": 1})
    first.save({"version": 2})
    second.save({"version": 1})
    assert first.path != second.path
    assert json.loads(first.path.read_text())["version"] == 2
    assert not list(tmp_path.glob('*.tmp'))


def test_bad_checkpoint_directory_stops_before_model(tmp_path):
    target = tmp_path / "file"
    target.write_text("occupied")
    with pytest.raises(SentinelError, match="checkpoint"):
        run_agent("Check", planning=True, state_dir=target,
                  complete=lambda *_: pytest.fail("Model must not run if saving is unavailable"))


def test_limit_state_is_durable(tmp_path):
    run = run_agent("Check", planning=True, state_dir=tmp_path, max_turns=1,
                    complete=lambda *_: message("parse_openapi", spec_id="bookstore"))
    state = json.loads(Path(run.checkpoint_path).read_text())
    assert run.stop_reason == "turn_limit"
    assert state["stop_reason"] == "turn_limit" and state["model_turns"] == 1


def test_revision_cannot_drop_checks_even_with_valid_evidence():
    session = prepared()
    send(session, "test_endpoint", sample_id="owner_order")
    evidence = session.observations["owner_order"].observation_id
    assert not send(session, "update_plan", check_ids=["admin_role"],
                    reason="Drop order check", evidence_ids=[evidence])["ok"]
    assert session.selected == ["cross_user_order"]


def test_inconclusive_report_is_partial():
    session = prepared()
    for sample in ("owner_order", "other_user_order"):
        send(session, "test_endpoint", sample_id=sample)
    session.observations["owner_order"].status_code = 500
    send(session, "check_security_rules", check_id="cross_user_order")
    send(session, "generate_report", format="json")
    assert session.checks["cross_user_order"].outcome == "inconclusive"
    assert session.outcome("model_finished") == "partial"


def test_completed_workflow_checkpoint_and_report(tmp_path):
    responses = iter([
        message("parse_openapi", spec_id="bookstore"),
        message("update_plan", check_ids=["public_book"], reason="Public negative control", evidence_ids=[]),
        message("test_endpoint", sample_id="public_book"),
        message("check_security_rules", check_id="public_book"),
        message("generate_report", format="json"),
        {"role": "assistant", "content": "Public access conforms to policy."}])
    run = run_agent("Check public access", planning=True, state_dir=tmp_path, complete=lambda *_: next(responses))
    state = json.loads(Path(run.checkpoint_path).read_text())
    assert run.execution_status == state["execution_status"] == "completed"
    assert state["report"] == run.report
    assert state["run_id"] and state["updated_at"]
