import argparse
from pathlib import Path
import sys

from dotenv import load_dotenv

from .client import SentinelError, request_intake


def main() -> int:
    parser = argparse.ArgumentParser(description="API Sentinel: LLM intake and local Bookstore core demo.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("web", help="Open the local dashboard at http://127.0.0.1:8765")
    intake = commands.add_parser("intake", help="Send a preliminary goal to the LLM.")
    intake.add_argument("goal", help="Use synthetic data, without secrets.")
    agent = commands.add_parser("agent", help="Let the LLM choose tools for the bundled Bookstore.")
    agent.add_argument("goal", help="Use synthetic data, without secrets.")
    agent.add_argument("--mode", choices=["corrected", "vulnerable"], default="corrected")
    agent.add_argument("--max-turns", type=int, default=10)
    agent.add_argument("--max-tool-calls", type=int, default=20)
    workflow = commands.add_parser("workflow", help="Execute an explicit plan and save state checkpoints.")
    workflow.add_argument("goal")
    workflow.add_argument("--mode", choices=["corrected", "vulnerable"], default="corrected")
    workflow.add_argument("--max-turns", type=int, default=18)
    workflow.add_argument("--max-tool-calls", type=int, default=24)
    workflow.add_argument("--state-dir", type=Path, default=Path(".private/runs"))
    workflow.add_argument("--summary", action="store_true",
                          help="Show the action timeline and verified results instead of full JSON.")
    for command in (agent, workflow):
        command.add_argument("--report-dir", type=Path, help="Save verified JSON and Markdown in a new run folder.")
        command.add_argument("--max-seconds", type=int, default=180, help="Run deadline in seconds (1-600).")
        command.add_argument("--max-tokens", type=int, default=100_000,
                             help="Stop at this cumulative reported usage (1-250000).")
        command.add_argument("--max-retries", type=int, default=1,
                             help="Extra attempts for gateway errors across the run (0-2).")
    inspect = commands.add_parser("inspect", help="Validate and inventory a local OpenAPI file.")
    inspect.add_argument("file", type=Path)
    demo = commands.add_parser("demo", help="Run fixed checks in process against the bundled fixture.")
    demo.add_argument("--mode", choices=["corrected", "vulnerable"], default="corrected")
    serve = commands.add_parser("serve", help="Start the synthetic Bookstore on loopback only.")
    serve.add_argument("--mode", choices=["corrected", "vulnerable"], default="corrected")
    serve.add_argument("--port", type=int, default=8000)
    export = commands.add_parser("export-openapi", help="Print the fixture OpenAPI document.")
    argv = sys.argv[1:]
    # Preserve the Week 11 positional goal command.
    if argv and not argv[0].startswith("-") and argv[0] not in commands.choices:
        argv = ["intake", *argv]
    args = parser.parse_args(argv)
    # Read only the explicitly chosen working directory, not arbitrary parent .env files.
    load_dotenv(Path.cwd() / ".env", override=False)
    try:
        if args.command == "web":
            import uvicorn
            from .web import create_dashboard
            uvicorn.run(create_dashboard(), host="127.0.0.1", port=8765, proxy_headers=False,
                        access_log=False)
            return 0
        elif args.command == "intake":
            result = request_intake(args.goal)
        elif args.command in {"agent", "workflow"}:
            from .agent import run_agent
            result = run_agent(args.goal, args.mode, max_turns=args.max_turns,
                               max_tool_calls=args.max_tool_calls,
                               max_seconds=args.max_seconds, max_tokens=args.max_tokens,
                               max_retries=args.max_retries,
                               planning=args.command == "workflow",
                               state_dir=getattr(args, "state_dir", None))
            if args.report_dir and result.report:
                from .reporting import export_report
                folder = export_report(result, args.report_dir)
                print(f"Report saved in {folder}", file=sys.stderr)
        elif args.command == "inspect":
            from .openapi import parse_openapi
            result = parse_openapi(args.file)
        elif args.command == "demo":
            from .core import run_demo
            result = run_demo(args.mode)
        elif args.command == "serve":
            import uvicorn
            from .bookstore import create_app
            if not 1024 <= args.port <= 65535:
                raise SentinelError("Choose a port between 1024 and 65535.")
            uvicorn.run(create_app(args.mode), host="127.0.0.1", port=args.port, access_log=False)
            return 0
        else:
            import json
            from .bookstore import create_app
            print(json.dumps(create_app().openapi(), indent=2))
            return 0
    except SentinelError as exc:
        print(f"API Sentinel: {exc}", file=sys.stderr)
        return 1
    if args.command == "workflow" and args.summary:
        from .reporting import workflow_summary
        print(workflow_summary(result))
    else:
        print(result.model_dump_json(indent=2))
    if args.command == "agent" and result.stop_reason != "model_finished":
        return 1
    if args.command == "workflow" and result.execution_status not in {"completed", "answered"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
