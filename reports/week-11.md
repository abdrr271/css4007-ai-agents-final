# Semester Week 11 Progress Report

Reporting window: 9–15 November 2026. Prepared on 15 November 2026.

Status: implementation and offline verification complete; successful live LLM inference remains unverified pending local credential setup. This is not a claim that every Week 11 acceptance criterion is complete.

Follow-up, 17 November 2026 (Week 12): a real OpenRouter request using
`google/gemini-3.5-flash-lite` succeeded and passed local schema validation. The
recorded response is in `evidence/week-12-live-intake.json`. This closes the pending
live check on its actual execution date; the original Week 11 results below are
preserved as recorded.

## Completed Work

- Created a Python 3.12 virtual environment, installable package, CLI entry point, and pinned application/test dependencies.
- Implemented a real OpenRouter HTTP adapter using the configured `google/gemini-3.5-flash-lite` model. The public model catalog lists structured-output support; account-specific inference has not yet been demonstrated.
- Added separate system and user messages, a JSON response schema, and independent Pydantic validation. The response includes an intake summary, proposed checks, missing information, limitations, and `assessment_status: not_performed`.
- Added input validation and controlled errors for missing credentials, HTTP failures, timeouts, malformed responses, and incomplete generation. No automatic retry or mock fallback is used by the application.
- Added 26 passing parameterized Python test cases using mocked HTTP transport and configured CI to run them alongside the course checks.
- Documented setup, execution, limitations, the provider decision, and the distinction between offline tests and live inference in `docs/setup.md`.

Codex assisted with implementation, tests, and documentation. The student must review the code and explain the flow before defense.

## Important Commits

- Commit hash: `83353ed2b52e416dfd012460bcc0a1e7a599e852`.
- Description: initial OpenRouter intake prototype, environment configuration, structured validation, failure handling, documentation, and offline tests.
- Link: [Week 11 implementation](https://github.com/abdrr271/css4007-ai-agents-final/commit/83353ed2b52e416dfd012460bcc0a1e7a599e852).

This report is committed separately to reference the actual implementation commit.

## Current Functionality

The CLI accepts a natural-language goal and is implemented to request a structured preliminary intake from OpenRouter. It sends no requests to the target API, executes no tools, and cannot substantiate vulnerability findings. The Bookstore fixture and OpenAPI parser remain scheduled for Week 12.

Observed local verification:

| Check | Result | Meaning |
|---|---|---|
| Editable installation and CLI help | Passed | The Python application is runnable locally. |
| `python -m pytest -q` | 26 passed | Success and failure paths tested with mocked HTTP; no real inference. |
| `npm test` | 10 passed | Inherited starter tests; not counted as API Sentinel application tests. |
| CLI with no configured key | Exit 1 with a concise configuration error | Missing credentials are handled without a traceback or network request. |
| Git ignore check | `.env` and `.venv` ignored | Local configuration and environment are excluded from commits. |
| Live OpenRouter request | Pending | No successful provider response, latency, cost, or output quality is claimed. |

The 26 cases exercise initial validation/reliability paths; they do not replace the future A-level end-to-end and mandatory guardrail scenarios.

## Problems Encountered

- The student has OpenRouter access rather than a configured direct Gemini API account, so the original proposed provider needed adjustment.
- No usable credential was configured locally during verification. A credential shared in chat was not copied to project files; rotation and local entry of a replacement were requested.
- Provider-generated JSON can be malformed, truncated, or inconsistent with the application's current capabilities.
- Passing mocked tests cannot demonstrate account access, real model quality, or successful inference.

## Solutions

- Changed the runtime provider to OpenRouter while retaining a configurable Gemini model identifier. The Week 10 proposal remains the historical plan; this report records the change.
- Added `.env.example` with `OPENROUTER_API_KEY` and `LLM_MODEL`; created an ignored local `.env` template without credentials.
- Requested strict JSON schema output and independently rejected invalid fields, incorrect types, empty check lists, unfinished responses, and any assessment status other than `not_performed`.
- Used a fixed provider endpoint, disabled redirects, capped output at 2,000 tokens, configured HTTP operation timeouts, and avoided automatic retries. Provider error payloads are not displayed.
- Kept live verification explicitly pending. After adding a replacement key locally, run the documented synthetic Bookstore request, inspect its output, and append the actual result here. No fabricated success response will be substituted.

## What I Learned

Concepts covered for student review:

- An API adapter must turn provider-specific failures into predictable application errors.
- Structured-output requests and local schema validation serve different purposes; valid JSON alone does not guarantee truthful content.
- System instructions describe the application's current capabilities, while user input supplies the assessment goal.
- Mocked HTTP tests allow reproducible failure checks without charges, but a separate live request is needed to demonstrate real integration.
- API credentials belong in ignored local configuration, and exposed credentials need rotation.

## Next Week

First close the remaining Week 11 live-verification item using a replacement OpenRouter key, and record the actual result without backdating it. If account access or credits prevent inference, document that outcome.

Week 12 (16–22 November) then focuses on the local Bookstore API with synthetic users, the owner access policy, OpenAPI parsing, structured evidence schemas, and initial core-function tests. Autonomous tool orchestration remains scheduled for later weeks.
