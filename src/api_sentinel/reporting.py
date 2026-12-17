"""Fixture-only findings and operator-controlled report exports."""

import json
from pathlib import Path
from uuid import uuid4

from .client import SentinelError


# OWASP API Security Top 10 (2023). Severity is a local teaching estimate.
GUIDANCE = {
    "cross_user_order": ("API1:2023", "High", "Enforce order ownership on every read."),
    "anonymous_order": ("API2:2023", "High", "Require an authenticated owner before returning an order."),
    "profile_fields": ("API3:2023", "Medium", "Return only the approved public profile fields."),
    "admin_role": ("API5:2023", "High", "Check the administrator role before returning statistics."),
}


def describe_finding(check, evidence):
    category, severity, action = GUIDANCE[check["check_id"]]
    observation = evidence[check["evidence_ids"][-1]]
    return {"check_id": check["check_id"], "category": category, "severity": severity,
            "method": observation["method"], "path": observation["path"],
            "confidence": "Confirmed in fixture", "recommendation": action,
            "evidence_ids": list(check["evidence_ids"])}


def markdown_report(data):
    lines = ["# API Sentinel Bookstore report", "", data["scope"], "",
             f"Fixture **{data['mode']}** under policy `{data['policy_id']}`.",
             f"Execution **{data['execution_status']}** (`{data['stop_reason']}`).", "",
             "## Checks", ""]
    findings = {item["check_id"]: item for item in data["findings"]}
    for check in data["checks"]:
        key = check["check_id"]
        lines.extend([f"### {key} ({check['outcome']})", "", "**Expected** " + check["expected"], "",
                      "**Observed** " + check["observed"], "",
                      "**Evidence** " + ", ".join(check["evidence_ids"]), ""])
        if key in findings:
            item = findings[key]
            lines.extend([f"**{item['category']}** · {item['severity']} severity · {item['confidence']}",
                          "", item["recommendation"], ""])
    lines.extend(["## Untested checks", "", ", ".join(data["untested_checks"]) or "None",
                  "", "## Observations", "", "| ID | Request | Identity | HTTP |",
                  "|---|---|---|---|"])
    for obs in data["observations"]:
        lines.append(f"| {obs['observation_id']} | `{obs['method']} {obs['path']}` "
                     f"| {obs['identity']} | {obs['status_code']} |")
    return "\n".join(lines) + "\n"


def export_report(run, directory):
    if not run.report:
        raise SentinelError("No verified report is available.")
    data = {**run.report, "execution_status": run.execution_status, "stop_reason": run.stop_reason}
    folder = Path(directory) / f"assessment-{uuid4().hex}"
    try:
        folder.mkdir(parents=True, exist_ok=False)
        (folder / "report.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        (folder / "report.md").write_text(markdown_report(data), encoding="utf-8")
    except OSError:
        raise SentinelError("Cannot export the assessment. Check the report directory.") from None
    return folder
