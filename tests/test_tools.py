import json

import pytest

from api_sentinel.tools import REQUIRED, SAMPLES, ToolSession, tool_definitions


def dispatch(session, name, **args):
    return session.dispatch(name, json.dumps(args))


def prepare(mode="corrected"):
    session = ToolSession(mode)
    assert dispatch(session, "parse_openapi", spec_id="bookstore")["ok"]
    return session


@pytest.mark.parametrize("name,args", [
    ("shell", {"command": "delete"}),
    ("parse_openapi", {"spec_id": "https://example.com"}),
    ("test_endpoint", {"sample_id": "public_book", "method": "DELETE"}),
    ("test_endpoint", {"sample_id": "../../private"}),
    ("test_endpoint", {"sample_id": 1}),
    ("generate_report", {"format": "json", "path": "../secret"}),
])
def test_unauthorized_arguments_never_run(name, args):
    session = prepare()
    assert not dispatch(session, name, **args)["ok"]
    assert not session.observations
    assert session.report is None


def test_missing_inspection_and_evidence():
    session = ToolSession()
    assert not dispatch(session, "test_endpoint", sample_id="public_book")["ok"]
    dispatch(session, "parse_openapi", spec_id="bookstore")
    assert not dispatch(session, "check_security_rules", check_id="cross_user_order")["ok"]
    assert not dispatch(session, "generate_report", format="json")["ok"]
    assert not session.observations


@pytest.mark.parametrize("mode,failures", [("corrected", 0), ("vulnerable", 4)])
def test_selected_samples_checks_and_verified_report(mode, failures):
    session = prepare(mode)
    for sample in SAMPLES:
        assert dispatch(session, "test_endpoint", sample_id=sample)["ok"]
    for check in REQUIRED:
        assert dispatch(session, "check_security_rules", check_id=check)["ok"]
    output = dispatch(session, "generate_report", format="json")
    assert output["ok"]
    report = output["result"]
    assert sum(c["outcome"] == "fail" for c in report["checks"]) == failures
    assert report["untested_checks"] == []
    evidence_ids = {o["observation_id"] for o in report["observations"]}
    assert all(set(c["evidence_ids"]) <= evidence_ids for c in report["checks"])
    assert "demo-user-a" not in json.dumps(session.events)
    if mode == "vulnerable":
        assert session.observations["user_profile"].body["internal_note"] == "[REDACTED]"


def test_only_requested_sample_runs_and_report_exposes_coverage():
    session = prepare()
    dispatch(session, "test_endpoint", sample_id="public_book")
    assert list(session.observations) == ["public_book"]
    dispatch(session, "check_security_rules", check_id="public_book")
    dispatch(session, "generate_report", format="json")
    assert len(session.report["untested_checks"]) == 4
    dispatch(session, "test_endpoint", sample_id="public_book")
    assert not session.checks and session.report is None


def test_malformed_arguments_are_safe():
    session = prepare()
    for value in ("not json", "[]", "{}", "x" * 4001):
        assert not session.dispatch("test_endpoint", value)["ok"]
    assert not session.observations


def test_registry_has_four_strict_tools():
    definitions = tool_definitions()
    assert len(definitions) == 4
    assert all(d["function"]["parameters"]["additionalProperties"] is False for d in definitions)


def test_failed_fixture_request_is_returned_as_tool_error(monkeypatch):
    session = prepare()
    def fail(*args, **kwargs):
        raise RuntimeError("private error details")
    monkeypatch.setattr("api_sentinel.tools.TestClient.get", fail)
    result = dispatch(session, "test_endpoint", sample_id="public_book")
    assert not result["ok"] and "private error details" not in result["error"]
    assert not session.observations


def test_report_rejects_missing_evidence():
    session = prepare()
    dispatch(session, "test_endpoint", sample_id="public_book")
    dispatch(session, "check_security_rules", check_id="public_book")
    session.observations.clear()
    assert not dispatch(session, "generate_report", format="json")["ok"]
    assert session.report is None
