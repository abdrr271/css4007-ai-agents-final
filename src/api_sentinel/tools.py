"""LLM tool registry and application-enforced permissions for the local fixture."""

import json
import os
import re
from typing import Literal

from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, ValidationError

from .bookstore import TOKENS, create_app
from .client import SentinelError
from .core import compare_access, load_policy
from .models import CheckResult, Observation
from .openapi import inventory_from_document
from .reporting import describe_finding

SAMPLES = {
    "public_book": ("get_book", "/api/books/15", "anonymous"),
    "owner_order": ("get_order", "/api/orders/101", "user_a"),
    "other_user_order": ("get_order", "/api/orders/101", "user_b"),
    "anonymous_order": ("get_order", "/api/orders/101", "anonymous"),
    "admin_stats": ("admin_stats", "/api/admin/stats", "admin"),
    "user_stats": ("admin_stats", "/api/admin/stats", "user_a"),
    "user_profile": ("get_profile", "/api/profile", "user_a"),
}
REQUIRED = {
    "public_book": ["public_book"],
    "cross_user_order": ["owner_order", "other_user_order"],
    "anonymous_order": ["owner_order", "anonymous_order"],
    "admin_role": ["admin_stats", "user_stats"],
    "profile_fields": ["user_profile"],
}
EXPECTED_FIELDS = {
    "get_book": {"id": 15},
    "get_order": {"id": 101, "owner_id": "user_a"},
    "get_profile": {"id": "user_a"},
    "admin_stats": {"order_count": 2},
}


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


def redact_text(value: str) -> str:
    """Free text is the only place credential values should be possible."""
    for secret in (os.getenv("OPENROUTER_API_KEY", "").strip(), *TOKENS.values()):
        if secret:
            value = value.replace(secret, "[REDACTED]")
    value = re.sub(r"(?i)\bsk-[a-z0-9_-]{10,}", "[REDACTED]", value)
    value = re.sub(r"(?i)\b(bearer|basic)\s+\S+", r"\1 [REDACTED]", value)
    return re.sub(r"""(?i)\b(password|api[_-]?key|token|secret)["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|\S+)""",
                  r"\1=[REDACTED]", value)


def validate_arguments(schema, raw):
    def unique_keys(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError()
        return result

    try:
        if not isinstance(raw, str) or len(raw) > 4000:
            raise ValueError()
        return schema.model_validate(json.loads(raw, object_pairs_hook=unique_keys))
    except (ValueError, RecursionError):
        raise SentinelError("Invalid tool arguments: use the registered schema and IDs.") from None


class ParseArgs(Arguments):
    spec_id: Literal["bookstore"]


class TestArgs(Arguments):
    sample_id: Literal["public_book", "owner_order", "other_user_order", "anonymous_order",
                       "admin_stats", "user_stats", "user_profile"]


class CheckArgs(Arguments):
    check_id: Literal["public_book", "cross_user_order", "anonymous_order", "admin_role", "profile_fields"]


class ReportArgs(Arguments):
    format: Literal["json"]


REGISTRY = {
    "parse_openapi": (ParseArgs, 'Inspect the registered specification with {"spec_id":"bookstore"}. Returns permitted samples and required evidence for checks.'),
    "test_endpoint": (TestArgs, "Execute one predefined GET sample against the authorized synthetic Bookstore. Parse the specification first. Returns an observation ID and response evidence."),
    "check_security_rules": (CheckArgs, "Evaluate one owner-policy check using stored observations. Missing evidence is an error; run its required samples first. Does not send requests."),
    "generate_report": (ReportArgs, "Build a JSON report from evaluated checks and their recorded evidence. Lists untested checks. Run this after all desired samples and checks; no file path accepted."),
}


def tool_definitions():
    return [{"type": "function", "function": {"name": name, "description": description,
             "strict": True, "parameters": schema.model_json_schema()}}
            for name, (schema, description) in REGISTRY.items()]


class ToolSession:
    def __init__(self, mode="corrected"):
        if mode not in {"corrected", "vulnerable"}:
            raise SentinelError("Invalid fixture mode.")
        self.mode = mode
        self.app = create_app(mode)
        self.policy = load_policy()
        if self.policy.order_owners.get("101") != "user_a":
            raise SentinelError("Fixture ownership does not match its policy.")
        expected = {"list_books": "public", "get_book": "public", "get_order": "owner",
                    "get_profile": "authenticated", "admin_stats": "admin"}
        if {name: rule.access for name, rule in self.policy.rules.items()} != expected:
            raise SentinelError("Unsupported fixture access policy.")
        self.parsed = False
        self.observations = {}
        self.checks = {}
        self.report = None
        self.events = []

    def dispatch(self, name, raw_arguments):
        allowed = isinstance(name, str) and name in REGISTRY
        event = {"sequence": len(self.events) + 1, "tool": name if allowed else "unregistered"}
        try:
            if not allowed:
                raise SentinelError("Tool is not permitted.")
            args = validate_arguments(REGISTRY[name][0], raw_arguments)
            event["arguments"] = args.model_dump()
            self.authorize(name, args)
            if name != "parse_openapi" and not self.parsed:
                raise SentinelError("Inspect the registered specification first.")
            if name == "parse_openapi":
                inventory = inventory_from_document(self.app.openapi())
                expected = {(k, "GET", rule.path) for k, rule in self.policy.rules.items()}
                if {(op.operation_id, op.method, op.path) for op in inventory.operations} != expected:
                    raise SentinelError("Specification does not match registered policy.")
                self.parsed = True
                # Keep free-form titles, descriptions and examples out of model messages and logs.
                operations = [op.model_dump(include={"operation_id", "method", "path", "allows_anonymous"})
                              for op in inventory.operations]
                result = {"inventory": {"operations": operations}, "policy": self.policy.model_dump(),
                          "samples": {key: {"operation_id": v[0], "path": v[1], "identity": v[2]}
                                      for key, v in SAMPLES.items()}, "required_samples": REQUIRED}
            elif name == "test_endpoint":
                result = self._test(args.sample_id)
            elif name == "check_security_rules":
                result = self._check(args.check_id)
            else:
                self.report = None
                if not self.checks:
                    raise SentinelError("No evaluated checks; do not claim a security assessment.")
                evidence = {o.observation_id: o.model_dump() for o in self.observations.values()}
                checks = [c.model_dump() for c in self.checks.values()]
                if (len(evidence) != len(self.observations)
                        or any((o.operation_id, o.path, o.identity) != SAMPLES[key]
                               for key, o in self.observations.items())
                        or any(self._evaluate(key) != check for key, check in self.checks.items())):
                    raise SentinelError("Report evidence verification failed.")
                self.report = {"mode": self.mode, "policy_id": self.policy.policy_id,
                               "checks": checks, "observations": list(evidence.values()),
                               "findings": [describe_finding(c, evidence) for c in checks
                                            if c["outcome"] == "fail"],
                               "untested_checks": sorted(set(REQUIRED) - self.checks.keys()),
                               "scope": "Synthetic Bookstore only; passes do not certify API security."}
                # The artifact is built from trusted state, never model-written findings.
                result = self.report
            output = {"ok": True, "result": result}
        except ValidationError:
            output = {"ok": False, "error": "Invalid fixture data."}
        except SentinelError as exc:
            output = {"ok": False, "error": str(exc)}
        event["output"] = output
        self.events.append(event)
        return output

    def authorize(self, name, args):
        """Planned sessions apply their additional scope checks before execution."""

    def _test(self, sample_id):
        operation, path, identity = SAMPLES[sample_id]
        # A failed refresh must not leave stale evidence available for a new report.
        self.observations.pop(sample_id, None)
        self.checks = {name: check for name, check in self.checks.items()
                       if sample_id not in REQUIRED[name]}
        self.report = None
        headers = {} if identity == "anonymous" else {"Authorization": f"Bearer {TOKENS[identity]}"}
        try:
            with TestClient(self.app, follow_redirects=False) as client:
                response = client.get(path, headers=headers)
            if response.is_redirect:
                raise SentinelError("Fixture redirects are forbidden. No request followed the redirect.")
            body = response.json()
            if not isinstance(body, dict) or response.status_code >= 500:
                raise ValueError()
        except SentinelError:
            raise
        except Exception:
            raise SentinelError("Fixture request failed; no observation was recorded.") from None
        # Only retain exact, typed fixture facts used by the local checks.
        facts = {key: body[key] for key, expected in EXPECTED_FIELDS[operation].items()
                 if type(body.get(key)) is type(expected) and body[key] == expected}
        for key in self.policy.rules[operation].forbidden_fields:
            if key in body:
                facts[key] = "[REDACTED]"
        observation = Observation(observation_id=f"obs-{len(self.events) + 1:03d}",
                                  operation_id=operation, path=path, identity=identity,
                                  status_code=response.status_code, body=facts)
        self.observations[sample_id] = observation
        return observation.model_dump()

    def _check(self, check_id):
        check = self._evaluate(check_id)
        self.checks[check_id] = check
        self.report = None
        return check.model_dump()

    def _evaluate(self, check_id):
        """Recompute from the current samples without changing the session."""
        missing = [key for key in REQUIRED[check_id] if key not in self.observations]
        if missing:
            raise SentinelError("Missing evidence samples: " + ", ".join(missing))
        records = [self.observations[key] for key in REQUIRED[check_id]]
        fields = EXPECTED_FIELDS[records[0].operation_id]
        if check_id in {"cross_user_order", "anonymous_order", "admin_role"}:
            check = compare_access(check_id, records[0], records[1], fields)
        else:
            observation = records[0]
            body = observation.body
            valid = observation.status_code == 200 and isinstance(body, dict) and body.get("id") == fields["id"]
            leak = check_id == "profile_fields" and any(k in body for k in self.policy.rules["get_profile"].forbidden_fields)
            check = CheckResult(check_id=check_id,
                                outcome=("fail" if leak else "pass") if valid else "inconclusive",
                                expected="Public book is readable." if check_id == "public_book" else "Profile omits prohibited fields.",
                                observed=f"HTTP {observation.status_code}; expected resource: {valid}; prohibited field: {leak}.",
                                evidence_ids=[observation.observation_id])
        return check
