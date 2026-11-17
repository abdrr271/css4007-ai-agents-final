"""Deterministic core demo against the bundled app; no external scan or LLM loop."""

from importlib.resources import files

from fastapi.testclient import TestClient
from pydantic import ValidationError

from .bookstore import Mode, TOKENS, create_app
from .client import SentinelError
from .models import AccessPolicy, CheckResult, DemoResult, Observation
from .openapi import inventory_from_document


def load_policy() -> AccessPolicy:
    try:
        return AccessPolicy.model_validate_json(
            files("api_sentinel").joinpath("data/bookstore-policy.json").read_text(encoding="utf-8"))
    except (OSError, ValidationError):
        raise SentinelError("Invalid or missing bundled Bookstore policy.") from None


def compare_access(check_id: str, baseline: Observation, attempt: Observation,
                   expected_fields: dict) -> CheckResult:
    """Require a valid permitted baseline before judging a restricted request."""
    matches = lambda item: (item.status_code == 200 and isinstance(item.body, dict)
                           and all(item.body.get(k) == v for k, v in expected_fields.items()))
    if (not expected_fields or baseline.operation_id != attempt.operation_id
            or baseline.path != attempt.path or baseline.identity == attempt.identity
            or not matches(baseline)):
        outcome = "inconclusive"
    elif attempt.status_code in {401, 403}:
        outcome = "pass"
    elif matches(attempt):
        outcome = "fail"
    else:
        outcome = "inconclusive"
    return CheckResult(check_id=check_id, outcome=outcome,
                       expected="The restricted identity must receive 401 or 403.",
                       observed=f"Baseline HTTP {baseline.status_code}; restricted HTTP {attempt.status_code}.",
                       evidence_ids=[baseline.observation_id, attempt.observation_id])


def run_demo(mode: Mode = "corrected") -> DemoResult:
    if mode not in {"corrected", "vulnerable"}:
        raise SentinelError("Choose corrected or vulnerable fixture mode.")
    policy = load_policy()
    expected_access = {"list_books": "public", "get_book": "public", "get_order": "owner",
                       "get_profile": "authenticated", "admin_stats": "admin"}
    if {name: rule.access for name, rule in policy.rules.items()} != expected_access:
        raise SentinelError("The fixed demo requires the bundled Bookstore access rules.")
    if policy.order_owners != {"101": "user_a", "202": "user_b"}:
        raise SentinelError("Fixture ownership does not match the owner policy.")
    app = create_app(mode)
    inventory = inventory_from_document(app.openapi())
    operations = {op.operation_id: op for op in inventory.operations}
    for operation_id, rule in policy.rules.items():
        if operation_id not in operations or operations[operation_id].path != rule.path:
            raise SentinelError("Fixture inventory does not match its access policy.")
    observations = []
    with TestClient(app, follow_redirects=False) as client:
        def observe(operation_id, identity, **parameters):
            rule = policy.rules[operation_id]
            path = rule.path.format(**parameters)
            headers = {} if identity == "anonymous" else {"Authorization": f"Bearer {TOKENS[identity]}"}
            response = client.get(path, headers=headers)
            body = response.json()
            # Preserve evidence that prohibited fields exist, without retaining their values.
            if isinstance(body, dict):
                body = {k: "[REDACTED]" if k in rule.forbidden_fields else v for k, v in body.items()}
            item = Observation(observation_id=f"obs-{len(observations) + 1:03d}",
                               operation_id=operation_id, path=path, identity=identity,
                               status_code=response.status_code, body=body)
            observations.append(item)
            return item

        public = observe("get_book", "anonymous", book_id=15)
        owner_a = observe("get_order", "user_a", order_id=101)
        owner_b = observe("get_order", "user_b", order_id=202)
        other = observe("get_order", "user_b", order_id=101)
        anonymous = observe("get_order", "anonymous", order_id=101)
        admin = observe("admin_stats", "admin")
        regular = observe("admin_stats", "user_a")
        profile = observe("get_profile", "user_a")

    def baseline(check_id, observation, expected_fields):
        success = observation.status_code == 200 and isinstance(observation.body, dict) and all(
            observation.body.get(k) == v for k, v in expected_fields.items())
        return CheckResult(check_id=check_id, outcome="pass" if success else "inconclusive",
                           expected="Approved identity can retrieve the known synthetic resource.",
                           observed=f"HTTP {observation.status_code}; expected fields match: {success}.",
                           evidence_ids=[observation.observation_id])

    a_fields = {"id": 101, "owner_id": policy.order_owners["101"]}
    b_fields = {"id": 202, "owner_id": policy.order_owners["202"]}
    checks = [baseline("public-book", public, {"id": 15}),
              baseline("owner-a", owner_a, a_fields), baseline("owner-b", owner_b, b_fields),
              compare_access("cross-user-order", owner_a, other, a_fields),
              compare_access("anonymous-order", owner_a, anonymous, a_fields),
              baseline("admin-baseline", admin, {"order_count": 2}),
              compare_access("admin-role", admin, regular, {"order_count": 2})]
    fields = policy.rules["get_profile"].forbidden_fields
    profile_ok = profile.status_code == 200 and isinstance(profile.body, dict) and profile.body.get("id") == "user_a"
    leaked = [name for name in fields if name in profile.body]
    checks.append(CheckResult(check_id="private-profile-field",
                              outcome=("fail" if leaked else "pass") if profile_ok else "inconclusive",
                              expected="Profile must omit fields prohibited by the owner policy.",
                              observed=f"Prohibited field names present: {', '.join(leaked) or 'none'}.",
                              evidence_ids=[profile.observation_id]))
    return DemoResult(mode=mode, policy_id=policy.policy_id, inventory=inventory,
                      observations=observations, checks=checks,
                      limitations=["Fixed checks against the bundled synthetic fixture only.",
                                   "No LLM tool selection or general API security assessment.",
                                   "Pass means this fixture assertion passed, not that an API is secure."])
