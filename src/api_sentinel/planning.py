"""Explicit plans, evidence-based revisions, and durable inspection checkpoints."""

import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from pydantic import Field

from .client import SentinelError
from .tools import (Arguments, CheckArgs, REQUIRED, ToolSession, redact_text,
                    tool_definitions, validate_arguments)


class PlanArgs(Arguments):
    check_ids: list[CheckArgs.model_fields["check_id"].annotation] = Field(min_length=1, max_length=5)
    reason: str = Field(min_length=1, max_length=400)
    evidence_ids: list[str] = Field(max_length=7)


def planned_definitions():
    return tool_definitions() + [{"type": "function", "function": {
        "name": "update_plan", "description":
        "After inspection, select ordered checks before testing. Initial evidence_ids may be empty. "
        "Revise by adding follow-up checks based on existing observation IDs; never drop initial checks. "
        "Supply a concise decision summary, not private reasoning.",
        "strict": True, "parameters": PlanArgs.model_json_schema()}}]


class PlannedSession(ToolSession):
    def __init__(self, mode="corrected"):
        super().__init__(mode)
        self.plan_history = []

    @property
    def selected(self):
        return self.plan_history[-1]["check_ids"] if self.plan_history else []

    def progress(self):
        steps = []
        for check_id in self.selected:
            missing = [s for s in REQUIRED[check_id] if s not in self.observations]
            result = self.checks.get(check_id)
            steps.append({"check_id": check_id, "missing_samples": missing,
                          "status": result.outcome if result else ("needs_samples" if missing else "needs_evaluation")})
        return {"plan_version": len(self.plan_history), "steps": steps,
                "report_current": self.report is not None}

    def authorize(self, name, args):
        if name == "parse_openapi":
            return
        if not self.selected:
            raise SentinelError("Create an explicit plan with update_plan before executing checks.")
        if name == "test_endpoint" and args.sample_id not in {
                s for c in self.selected for s in REQUIRED[c]}:
            raise SentinelError("Sample is outside the current plan; revise the plan first.")
        if name == "check_security_rules" and args.check_id not in self.selected:
            raise SentinelError("Check is outside the current plan.")

    def dispatch(self, name, raw_arguments):
        try:
            if name == "update_plan":
                args = validate_arguments(PlanArgs, raw_arguments)
                args.reason = redact_text(args.reason)
                if not self.parsed:
                    raise SentinelError("Inspect the specification before planning.")
                if len(args.check_ids) != len(set(args.check_ids)) or not args.reason.strip():
                    raise SentinelError("Use unique checks and a non-empty decision summary.")
                ids = {o.observation_id for o in self.observations.values()}
                if not set(args.evidence_ids) <= ids:
                    raise SentinelError("Plan refers to unknown evidence.")
                if self.plan_history:
                    if not args.evidence_ids:
                        raise SentinelError("A plan revision must cite recorded observations.")
                    if not set(self.selected) <= set(args.check_ids):
                        raise SentinelError("A revision cannot silently drop previously selected checks.")
                    if args.check_ids == self.selected:
                        raise SentinelError("The plan is unchanged; continue its pending steps.")
                if len(self.plan_history) >= 4:
                    raise SentinelError("Plan revision limit reached.")
                self.plan_history.append({"version": len(self.plan_history) + 1, **args.model_dump()})
                self.report = None
                output = {"ok": True, "result": self.plan_history[-1]}
                self.events.append({"sequence": len(self.events) + 1, "tool": name,
                                    "arguments": args.model_dump(), "output": output})
            else:
                output = super().dispatch(name, raw_arguments)
        except SentinelError as exc:
            output = {"ok": False, "error": str(exc)}
            self.events.append({"sequence": len(self.events) + 1,
                                "tool": "update_plan", "output": output})
        output["workflow"] = self.progress()
        return output

    def outcome(self, reason):
        if not self.selected:
            return "answered" if reason == "model_finished" and not self.events else "failed"
        evaluated = all(c in self.checks and self.checks[c].outcome != "inconclusive" for c in self.selected)
        if (reason == "model_finished" and evaluated and self.report is not None
                and self.events[-1]["output"]["ok"]):
            return "completed"
        return "partial"


class CheckpointStore:
    """Operator-selected directory, generated filename, atomic latest-state writes.

    Checkpoints are inspection artifacts, not executable conversations or resume input.
    """
    def __init__(self, directory):
        self.path = Path(directory) / f"run-{uuid4().hex}.json"

    def save(self, state):
        temporary = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            state = {"run_id": self.path.stem, "updated_at": datetime.now(timezone.utc).isoformat(), **state}
            temporary.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
            temporary.replace(self.path)
        except OSError:
            raise SentinelError("Cannot save execution checkpoint; execution stopped.") from None
