# API Sentinel — installation and LLM intake

## Scope

For the Week 12 local API, OpenAPI inventory, and deterministic checks, see
[the Bookstore walkthrough](week-12.md). This page describes the LLM intake command.
For model-selected tools, use the [Week 13 agent command](week-13.md).
For explicit planning and persisted state, use the [Week 14 workflow](week-14.md).

This prototype takes a goal and returns a validated JSON intake response containing
a summary, proposed checks, missing information, limitations, and the fixed status
`not_performed`. It makes one LLM request; it has no API scanning tools. Free-text
suggestions still require review: schema validation does not establish factual accuracy.

## Install (PowerShell, from the repository root)

Python 3.12 was used for development. Node 22+ runs the inherited course checks.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
```

`requirements-dev.txt` pins the tested application and test dependencies, including
transitive dependencies. The editable package exposes both `api-sentinel` and
`python -m api_sentinel`. On Linux use `.venv/bin/python` instead.

## Configure OpenRouter

Create `.env` from `.env.example` only if it does not already exist. Set these values
in a local editor:

```dotenv
OPENROUTER_API_KEY=your-new-private-key
LLM_MODEL=google/gemini-3.5-flash-lite
```

Do not paste credentials into chat, commits, test fixtures, or screenshots. Rotate
any exposed key in the OpenRouter dashboard. `.env` is ignored by Git. Existing
environment variables take precedence over `.env`; only the current working
directory's `.env` is loaded. Do not run the command from an untrusted directory.

The provider changed from direct Gemini access to OpenRouter because that is the
account available to the student. The model remains configurable. The public
OpenRouter model catalog lists this model with structured-output support; actual
account access, credits, and successful inference require a live smoke test.

## First request

```powershell
.\.venv\Scripts\python.exe -m api_sentinel "Plan a read-only review of my local Bookstore API using synthetic users."
```

The command sends the goal and a schema to OpenRouter. Use only synthetic examples
and never include secrets or real personal data. The request may consume account
credits. There is one request, a 2,000 output-token cap, 30-second HTTP operation
timeouts, no automatic retries, and no redirect following. This is not yet the
full autonomous agent budget system.

Success prints JSON to stdout and exits with code 0. Invalid input, missing keys,
authentication/payment/rate-limit errors, connectivity failures, incomplete
generation, and invalid JSON produce a short error on stderr and exit code 1.
Provider error bodies and credentials are not printed. No mock response is
substituted when the real provider fails.

The runtime endpoint is fixed to OpenRouter. A user goal containing a URL does
not trigger a request to that URL. The model is not given tools.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm test
$env:REQUIRED_WEEK = '11'
npm run validate
```

The Python tests use `httpx.MockTransport`: they test the actual request/validation
code without network access or charges. They are not evidence of successful live
inference. The Node tests are inherited starter tests and do not count toward the
application's final required tests. CI runs both suites without API keys.

To repeat the live smoke test, run the command above with a valid local key, review
the suggested checks, verify `assessment_status` is `not_performed`, and record
the model identifier and observed outcome in the current week's report. A successful
intake is not proof that API vulnerabilities were detected.

## Implementation guide

- `src/api_sentinel/__main__.py`: CLI, local environment loading, and safe errors.
- `src/api_sentinel/client.py`: input checks, system prompt, HTTP adapter, JSON schema,
  and independent Pydantic validation of model output.
- `tests/test_intake.py`: mocked success and failure paths, including false completion.

The flow is: goal → input validation → system/user messages + schema → OpenRouter
→ HTTP/envelope checks → Pydantic validation → JSON output.

The Week 12 core includes the local Bookstore fixture, access policy, and OpenAPI
parsing. Week 13 adds tool registration and a bounded tool-calling loop. Explicit
planning and saved execution state are available through the Week 14 workflow.

## References and AI assistance

The adapter follows the [OpenRouter API reference](https://openrouter.ai/docs/api/reference/overview)
and [structured-output guide](https://openrouter.ai/docs/guides/features/structured-outputs).
The schema is passed as `response_format.json_schema`; local validation is still
required. `provider.require_parameters` requests routing to compatible providers.

Codex assisted with implementation, documentation, and tests. The student remains
responsible for understanding the request flow, error handling, and limitations,
and for demonstrating a real model response.
