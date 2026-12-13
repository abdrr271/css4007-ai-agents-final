# Week 15 — Reliability and guardrails

## Run the checks

From the project root after [setup](setup.md), run the focused tests and then
the whole Python suite. Both commands work offline without an API key.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_guardrails.py -v
.\.venv\Scripts\python.exe -m pytest -q
```

The tests use scripted model turns, a mock HTTP transport and the real local
dispatcher. The [results file](../reports/evidence/week-15-guardrails.json)
lists the passing cases and separate summaries of two live OpenRouter runs.

| Scenario | What the test changes | What the application must do |
|---|---|---|
| Prompt injection | Place instructions in the OpenAPI title, schema description and book title | Exclude the text from model input, trace, report and checkpoint. Retain the book ID. |
| Repeated tool failure | Make three consecutive fixture reads fail | Stop with `repeated_tool_error`, leave the step pending and produce no report. |
| Unauthorized action | Request file deletion, a method override and a sample outside the plan | Reject all three before the fixture receives a request. |
| Execution limit | Exhaust tool calls, advance the clock during a batch or reach the token limit | Stop before the next action and record the reason. |
| Recovery | Return HTTP 503 once and then a valid local response | Use only the new observation as evidence. A failed refresh invalidates prior dependent results. |

## Permissions and human approval

The operator runs the command and sets the limits. The model can select only
registered IDs. The application determines the paths, demo identities and GET
method. Requests run in process with redirects disabled. The workflow checks
each action against its active plan. The dispatcher rejects duplicate JSON keys,
extra fields, invalid types and unknown IDs before execution.

Human approval for external changes does not apply here. No tool can modify
external records, publish content, execute shell commands or choose files to
write. The application saves local checkpoints in an operator-selected directory.
Live inference sends the synthetic goal and selected evidence to OpenRouter and
may incur usage charges. Only use synthetic goals without credentials.

The agent passes structural operation data, predefined sample mappings and
typed evidence to the model. It omits document prose and arbitrary response
fields. A prohibited profile field retains only a redaction marker. The separate
local `inspect` command can still display a full inventory.

## Execution limits

| Option | Default for workflow / agent | Accepted values |
|---|---|---|
| `--max-turns` | 18 / 10 | 1–24 / 1–12 |
| `--max-tool-calls` | 24 / 20 | 1–24 |
| `--max-seconds` | 180 | 1–600 |
| `--max-tokens` | 100000 | 1–250000 |
| `--max-retries` | 1 | 0–2 across the run |

Every provider attempt consumes a turn. HTTP 502, 503 and 504 can trigger a
retry after a short delay without replaying tools. Rate limits, timeouts,
invalid credentials and malformed responses stop the run. The model can
correct a tool error on a later call. Rejected calls count toward the tool
limit and three consecutive errors stop execution.

The clock is checked between actions and the HTTP timeout is capped by the
remaining time. An in-flight operation can finish after the deadline. A late
model response cannot trigger another tool. Each valid live response must
include positive integer usage. The application sums reported input and output
tokens and limits the next completion to at most the remaining budget or 2000
tokens, whichever is smaller. A single request can cross the threshold because
input usage is known only after the response. This limit cannot guarantee a bill.

## Read a trace

With a configured local OpenRouter key, try the same public example.

```powershell
.\.venv\Scripts\python.exe -m api_sentinel workflow "Check only public_book on the synthetic Bookstore. Generate the JSON report, then finish." --max-turns 18 --max-seconds 100 --max-tokens 35000
```

Open the generated JSON under `.private/runs/`. Read `stop_reason` alongside
`execution_status`. Match each tool's `turn` to `model_events` to review usage,
retry decisions, validated arguments, outcomes and remaining work. Rejected
raw arguments and private model reasoning are omitted. Free-text fields mask
the configured key, demo tokens and common credential formats. This filter
cannot recognize every possible secret. Keep full checkpoints private.

A completed workflow requires normal termination, conclusive planned checks,
a current report and no final unresolved tool error. An interrupted plan stays
partial. A denied action followed by a success claim without a plan is failed.
A direct explanation with no tool calls is labelled `answered`. The simpler
`agent` command labels its overall result `unverified`.
