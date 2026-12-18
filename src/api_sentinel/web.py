"""Loopback dashboard. The browser never receives provider credentials or raw checkpoints."""

import json
import os
from pathlib import Path
from queue import Queue
from threading import Lock, Thread
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field

from .agent import run_agent
from .client import DEFAULT_MODEL, SentinelError
from .reporting import markdown_report
from .openapi import MAX_BYTES
from .spec_review import review

HOST = "127.0.0.1:8765"


class Goal(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    goal: str = Field(min_length=1, max_length=1500)
    mode: Literal["vulnerable", "corrected"]


def action(event):
    output = event["output"]
    args = {k: v for k, v in event.get("arguments", {}).items() if k != "reason"}
    step = dict(turn=event["turn"], tool=event["tool"], ok=output["ok"], arguments=args)
    if not output["ok"]:
        step["error"] = output["error"]
    elif event["tool"] == "test_endpoint":
        step["observation"] = output["result"]
    elif event["tool"] == "check_security_rules":
        step["check"] = output["result"]
    return step


def result(data):
    info = {k: data[k] for k in ("mode", "execution_status", "stop_reason", "model_turns",
                                  "elapsed_seconds", "total_tokens")}
    if data["report"]:
        report = {**data["report"], "execution_status": info["execution_status"],
                  "stop_reason": info["stop_reason"]}
        info.update(report=report, markdown=markdown_report(report))
    return info


def create_dashboard():
    app = FastAPI(openapi_url=None)
    busy = Lock()

    @app.middleware("http")
    async def local(request: Request, call_next):
        if request.headers.get("host") != HOST:
            from fastapi.responses import Response
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        return response

    @app.get("/config")
    def config():
        path = Path("reports/evidence/final/rehearsal.json")
        recorded = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        examples = {}
        for run in recorded.get("runs", []):
            if run["execution_status"] != "completed":
                continue
            report = run["report"]
            observations = {o["observation_id"]: o for o in report["observations"]}
            checks = {c["check_id"]: c for c in report["checks"]}
            for step in run["actions"]:
                if "observation_id" in step:
                    step["observation"] = observations[step["observation_id"]]
                if step["tool"] == "check_security_rules":
                    step["check"] = checks[step["arguments"]["check_id"]]
            examples[run["mode"]] = dict(**result(run), actions=run["actions"])
        return dict(live=bool(os.getenv("OPENROUTER_API_KEY", "").strip()),
                    model=os.getenv("LLM_MODEL", DEFAULT_MODEL),
                    goal=recorded.get("goal", "Review the public book and generate a report."),
                    examples=examples)

    def require_dashboard(request: Request):
        if request.headers.get("origin") != "http://" + HOST or request.headers.get("x-sentinel") != "1":
            raise HTTPException(403, "Use the local dashboard.")

    @app.post("/review")
    async def inspect_spec(request: Request, suffix: Literal[".json", ".yaml", ".yml"]):
        require_dashboard(request)
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > MAX_BYTES:
                raise HTTPException(413, "The file exceeds 1 MB.")
            data.extend(chunk)
        try:
            return await run_in_threadpool(review, bytes(data), suffix)
        except SentinelError as exc:
            raise HTTPException(422, str(exc)) from None

    @app.post("/run")
    def start(body: Goal, request: Request):
        require_dashboard(request)
        if not busy.acquire(blocking=False):
            raise HTTPException(409, "An assessment is already running.")
        events = Queue()

        def worker():
            try:
                run = run_agent(body.goal, body.mode, planning=True, max_turns=18, max_tool_calls=24,
                                on_action=lambda e: events.put({"step": action(e)}))
                end = result(run.model_dump())
                if run.stop_reason == "model_error":
                    end["error"] = run.model_commentary
                elif run.execution_status == "answered":
                    end["answer"] = run.model_commentary
                events.put({"end": end})
            except SentinelError as exc:
                events.put({"error": str(exc)})
            except Exception:
                events.put({"error": "Run interrupted. Check the local terminal."})
            finally:
                busy.release()
                events.put(None)

        def stream():
            for item in iter(events.get, None):
                yield json.dumps(item) + "\n"

        Thread(target=worker, daemon=True).start()
        return StreamingResponse(stream(), media_type="application/x-ndjson")

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
    return app
