"""Reproduce the offline 2 × 5 labeled evaluation with scripted model messages."""

import json
from pathlib import Path

from api_sentinel.agent import run_agent
from api_sentinel.reporting import export_report


CHECKS = ("public_book", "cross_user_order", "anonymous_order", "admin_role", "profile_fields")
LABELS = {"corrected": set(), "vulnerable": {"cross_user_order", "anonymous_order",
                                             "admin_role", "profile_fields"}}


def scripted_turns():
    def call(name, **args):
        return {"role": "assistant", "tool_calls": [{"type": "function", "id": name,
                "function": {"name": name, "arguments": json.dumps(args)}}]}
    yield call("parse_openapi", spec_id="bookstore")
    yield call("update_plan", check_ids=list(CHECKS), reason="Evaluate all fixture labels.", evidence_ids=[])
    for sample in ("public_book", "owner_order", "other_user_order", "anonymous_order",
                   "admin_stats", "user_stats", "user_profile"):
        yield call("test_endpoint", sample_id=sample)
    for key in CHECKS:
        yield call("check_security_rules", check_id=key)
    yield call("generate_report", format="json")
    yield {"role": "assistant", "content": "End of scripted evaluation."}


def main():
    root = Path(".private/week-16")
    counts = dict(TP=0, FP=0, FN=0, TN=0)
    cases = []
    for mode, positives in LABELS.items():
        turns = scripted_turns()
        run = run_agent("Evaluate all fixture checks", mode, planning=True, max_turns=18,
                        state_dir=root / "offline", complete=lambda *_: next(turns))
        if run.execution_status != "completed":
            raise RuntimeError(f"Incomplete {mode} evaluation. Inspect the checkpoint.")
        folder = export_report(run, root / mode)
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        outcomes = {item["check_id"]: item["outcome"] for item in report["checks"]}
        predicted = {item["check_id"] for item in report["findings"]}
        for key in CHECKS:
            expected = key in positives
            detected = key in predicted
            if outcomes[key] != ("fail" if detected else "pass"):
                raise RuntimeError("Inconsistent finding and check.")
            label = ("T" if expected == detected else "F") + ("P" if detected else "N")
            counts[label] += 1
            cases.append({"mode": mode, "check": key, "expected_violation": expected,
                          "outcome": outcomes[key], "classification": label})
    tp = counts["TP"]
    metrics = {"precision": tp / (tp + counts["FP"]) if tp + counts["FP"] else None,
               "recall": tp / (tp + counts["FN"])}
    result = {"counts": counts, **metrics, "cases": cases}
    (root / "fixture.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(counts, metrics)
    if counts["FP"] or counts["FN"]:
        raise SystemExit("Fixture results differ from labels.")


if __name__ == "__main__":
    main()
