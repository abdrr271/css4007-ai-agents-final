"""Run five repeated synthetic workflows and one corrected control. Uses provider credits."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

from api_sentinel.agent import run_agent
from api_sentinel.client import DEFAULT_MODEL

GOAL = ("On the synthetic Bookstore, start with cross_user_order only. "
        "If that check confirms a policy violation, add admin_role to the plan "
        "using recorded evidence and evaluate it. Otherwise stop after the order check. "
        "Generate a JSON report for the selected checks and finish.")


def summarize(run):
    checks = (run.report or {}).get("checks", [])
    expected = ({"cross_user_order": "fail", "admin_role": "fail"}
                if run.mode == "vulnerable" else {"cross_user_order": "pass"})
    observed = {c["check_id"]: c["outcome"] for c in checks}
    plans = [p["check_ids"] for p in run.plan_history]
    target = [["cross_user_order"]]
    if run.mode == "vulnerable":
        target.append(list(expected))
    steps = []
    for event in run.trace:
        output = event["output"]
        args = event.get("arguments", {})
        step = {"turn": event["turn"], "tool": event["tool"], "ok": output["ok"],
                "arguments": {k: v for k, v in args.items() if k != "reason"}}
        if not output["ok"]:
            step["error"] = output["error"]
        elif event["tool"] == "test_endpoint":
            step["observation"] = output["result"]
        elif event["tool"] == "check_security_rules":
            step["check"] = output["result"]
        steps.append(step)
    return {"mode": run.mode, "status": run.execution_status, "stop": run.stop_reason,
            "meets_goal": run.execution_status == "completed" and observed == expected and plans == target,
            "turns": run.model_turns, "calls": run.tool_calls, "seconds": run.elapsed_seconds,
            "tokens": run.total_tokens, "plans": plans, "outcomes": observed,
            "model_events": run.model_events, "actions": steps}


def main():
    load_dotenv(Path.cwd() / ".env", override=False)
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Configure a local OpenRouter key before running live evaluation.")
    root = Path(".private/week-16")
    root.mkdir(parents=True, exist_ok=True)
    output = root / "live.json"
    if output.exists():
        raise SystemExit("Archive the previous live.json before starting a new series.")
    data = {"goal": GOAL, "model": os.getenv("LLM_MODEL", DEFAULT_MODEL), "runs": []}
    for mode in ["vulnerable"] * 5 + ["corrected"]:
        run = run_agent(GOAL, mode, planning=True, state_dir=root / "runs",
                        max_turns=18, max_tool_calls=24, max_seconds=120, max_tokens=60000)
        data["limits"] = run.limits
        summary = summarize(run)
        data["runs"].append(summary)
        output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print({k: v for k, v in summary.items() if k not in {"model_events", "actions"}}, flush=True)
        if not run.tool_calls and run.stop_reason == "model_error":
            print("Provider unavailable. Stopping the series.", flush=True)
            break


if __name__ == "__main__":
    main()
