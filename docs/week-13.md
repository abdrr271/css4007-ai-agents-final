# Week 13 — tools selected by the LLM

The `agent` command sends the user's goal and four tool definitions to OpenRouter.
The model chooses the actions. API Sentinel validates each call, executes it, and
returns the result with the matching tool-call ID. This continues until the model
answers, a configured limit is reached, or recovery fails.

## Run

Update the editable package from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
```

Keep `OPENROUTER_API_KEY` and `LLM_MODEL` in the ignored local `.env` as described
in [setup](setup.md). Each agent turn makes a billable model request according to
the account's provider plan; use synthetic goals and data only.

```powershell
.\.venv\Scripts\python.exe -m api_sentinel agent "Check public book access and cross-user order access. Generate a report." --mode corrected
.\.venv\Scripts\python.exe -m api_sentinel agent "Assess all supported Bookstore checks and generate an evidence-based report." --mode vulnerable
.\.venv\Scripts\python.exe -m api_sentinel agent "Explain why a public endpoint does not always need authentication. Do not scan."
```

The JSON output contains the stop reason, model/tool counts, tool trace, a report
when one was generated, and model commentary. Save stdout with `Set-Content
-Encoding utf8` if you want a local record. No transcript is automatically uploaded.

`model_finished` means the model ended its response, not that all security checks
were performed. Inspect `report.checks`, `report.untested_checks`, and inconclusive
outcomes. `report: null` means no report was generated. The model's prose is labelled
commentary; the report is constructed independently from actual observations.

## Four tools and their permissions

| Tool | Accepted arguments | Permitted operation |
|---|---|---|
| `parse_openapi` | `spec_id: "bookstore"` | Inspect the bundled specification, policy, and allowed samples. No model-selected file or URL. |
| `test_endpoint` | A registered `sample_id` | Execute one GET against the in-process Bookstore using a synthetic identity. No arbitrary HTTP method, header, credential, or target. |
| `check_security_rules` | A registered `check_id` | Evaluate existing evidence against the owner policy. No additional requests. |
| `generate_report` | `format: "json"` | Build a report object from evaluated checks and verify its evidence references. No arbitrary file writes. |

Unknown tools, extra fields, wrong argument types, and unregistered IDs are rejected
before execution. The registry sends JSON schemas to the model, but application
code enforces them again. The mode is selected by the operator, not by the LLM.

Samples: `public_book`, `owner_order`, `other_user_order`, `anonymous_order`,
`admin_stats`, `user_stats`, and `user_profile`. The inspection result explains
each sample's operation, path, and identity. Only the requested sample runs.

Checks: `public_book`, `cross_user_order`, `anonymous_order`, `admin_role`, and
`profile_fields`. The check tool identifies missing samples rather than treating
missing evidence as a finding. Restricted-access comparisons require a successful
permitted baseline. A new test invalidates previous checks/reports so they must be
evaluated again against the updated observations. Run the desired samples first,
then the checks, then generate the report.

These are owner-policy checks on the fixture. General OWASP/CWE classification
and testing arbitrary authorized APIs are not implemented in this milestone.

## Bounds and failure handling

Defaults are 10 model turns, 20 tool calls, and 2,000 output tokens per model call.
Use `--max-turns` (1–12) and `--max-tool-calls` (1–24) to lower or adjust the limits.
HTTP operation timeouts remain 30 seconds; there is no automatic provider retry.
Three consecutive rejected/failed tool calls stop the run. A provider error stops
the run while preserving the successful tool trace and any current report.

Model/provider failures and limits produce a structured partial result and CLI
exit code 1. Normal model completion exits 0 even when the report finds policy
violations. Earlier `demo`, `inspect`, and `intake` commands still work.

Tool traces contain validated arguments, outcomes, and evidence, not authorization
headers, API keys, or private reasoning. Provider metadata needed to continue a
tool call may be replayed in memory but is excluded from the exported trace.
Rejected raw arguments are not logged. Reports redact prohibited profile values.

## Actual verification on 28 November 2026

Three requests ran through OpenRouter with `google/gemini-3.5-flash-lite`:

| Goal | Turns / tool calls | Observed result |
|---|---|---|
| Full supported assessment, vulnerable mode | 7 / 15 | Public access passed; four intended policy violations found; all five checks reported. |
| Public book and cross-user order, corrected mode | 9 / 8 | Both passed; three unrequested checks explicitly listed as untested. |
| Explanation without scanning | 1 / 0 | Direct explanation; no report or API observations invented. |

In both assessment runs, the first inspection call had invalid arguments. The
dispatcher rejected it; the model then supplied accepted arguments and continued.
The saved traces preserve these failures. They are single observed runs, not a
statistical reliability claim. Trace files live in `reports/evidence/week-13-*.json`.

The Python suite covers tool dispatch, restricted arguments, selected-only execution,
missing evidence, report integrity, error recovery, limits, provider response shape,
and the existing intake/core behavior. Run `python -m pytest -q` from the environment.

## Implementation and next stage

- `tools.py`: registry, strict argument schemas, fixture permission checks, evidence,
  and report construction.
- `client.py`: OpenRouter tool protocol and shared HTTP error handling.
- `agent.py`: bounded model/tool loop and returned execution trace.

Week 14 will develop explicit plans and durable execution state, demonstrate
adaptation more fully, and select the required research paper. The current loop
starts multi-step orchestration but is not the complete Level A submission.

The protocol follows [OpenRouter's tool-calling documentation](https://openrouter.ai/docs/guides/features/tool-calling).
Codex assisted with implementation, testing, and documentation. The student should
be able to explain why a model-selected action is still checked by application code.
