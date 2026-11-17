import json
import os
import subprocess
import sys

import pytest
from pydantic import ValidationError

from api_sentinel.core import compare_access, load_policy, run_demo
from api_sentinel.models import AccessPolicy, DemoResult, Observation


@pytest.mark.parametrize("mode,failures", [("corrected", set()), ("vulnerable", {
    "cross-user-order", "anonymous-order", "admin-role", "private-profile-field"})])
def test_demo_observed_outcomes_and_evidence(mode, failures):
    result = run_demo(mode)
    assert len(result.observations) == 8
    assert len(result.checks) == 8
    assert {check.check_id for check in result.checks if check.outcome == "fail"} == failures
    assert not any(check.outcome == "inconclusive" for check in result.checks)
    assert next(c for c in result.checks if c.check_id == "public-book").outcome == "pass"
    assert DemoResult.model_validate_json(result.model_dump_json()) == result
    assert "demo-user" not in result.model_dump_json()
    if mode == "vulnerable":
        assert result.observations[-1].body["internal_note"] == "[REDACTED]"


@pytest.mark.parametrize("status", [401, 404, 500])
def test_failed_baseline_is_inconclusive(status):
    baseline = Observation(observation_id="b", operation_id="get_order", path="/api/orders/101",
                           identity="user_a", status_code=status, body={})
    attempt = baseline.model_copy(update={"observation_id": "a", "identity": "user_b",
                                         "status_code": 200, "body": {"id": 101}})
    assert compare_access("order", baseline, attempt, {"id": 101}).outcome == "inconclusive"


def test_unexpected_success_body_does_not_prove_exposure():
    baseline = Observation(observation_id="b", operation_id="get_order", path="/api/orders/101",
                           identity="user_a", status_code=200, body={"id": 101})
    attempt = baseline.model_copy(update={"observation_id": "a", "identity": "user_b", "body": {"error": "denied"}})
    assert compare_access("order", baseline, attempt, {"id": 101}).outcome == "inconclusive"


def test_missing_evidence_and_malformed_policy_rejected():
    result = run_demo().model_dump()
    result["checks"][0]["evidence_ids"] = ["not-recorded"]
    with pytest.raises(ValidationError):
        DemoResult.model_validate(result)
    policy = load_policy().model_dump()
    policy["rules"]["get_order"]["access"] = "anything"
    with pytest.raises(ValidationError):
        AccessPolicy.model_validate(policy)


def test_cli_demo_works_without_model_credentials(tmp_path):
    env = {key: value for key, value in os.environ.items() if key != "OPENROUTER_API_KEY"}
    result = subprocess.run([sys.executable, "-m", "api_sentinel", "demo", "--mode", "vulnerable"],
                            cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert len(json.loads(result.stdout)["observations"]) == 8


def test_cli_inspect_error_has_no_traceback(tmp_path):
    result = subprocess.run([sys.executable, "-m", "api_sentinel", "inspect", str(tmp_path / "missing.json")],
                            cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert "Traceback" not in result.stderr


def test_changed_policy_stops_fixed_demo(monkeypatch):
    policy = load_policy()
    policy.rules["get_order"].access = "public"
    monkeypatch.setattr("api_sentinel.core.load_policy", lambda: policy)
    from api_sentinel.client import SentinelError
    with pytest.raises(SentinelError, match="access rules"):
        run_demo()
