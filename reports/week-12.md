# Semester Week 12 Progress Report

Reporting window: 16–22 November 2026. Progress recorded on 17 November.

## Completed Work

Built the local Bookstore API with public books, private orders for two synthetic
users, profiles, and an admin statistics endpoint. It has corrected and deliberately
vulnerable modes. The same owner policy applies to both modes.

Added JSON/YAML OpenAPI parsing, operation and schema inventories, a separate access
policy, validated observation records, and eight deterministic checks. The CLI can
inspect a specification, run the demo, export the fixture specification, or start
the API on localhost. Setup and examples are in [the walkthrough](../docs/week-12.md).

Also completed the outstanding live LLM check from Week 11: OpenRouter returned a
valid intake response using `google/gemini-3.5-flash-lite` on 17 November. Its status
correctly remained `not_performed`; the LLM did not execute API tests.

## Important Commits

- Commit: `859e8ec10b37f243dbe53a8cdd7e8ec8ee14c244`.
- Change: Bookstore fixture, OpenAPI parser, core policy checks, tests, documentation,
  and recorded demo/live-intake evidence.
- [View implementation commit](https://github.com/abdrr271/css4007-ai-agents-final/commit/859e8ec10b37f243dbe53a8cdd7e8ec8ee14c244).

This report is a separate documentation commit so it can reference the implementation.

## Current Functionality

The core works locally without an LLM key. Each demo executes eight GET requests
through the actual FastAPI handlers, records the observations, and evaluates eight
policy assertions. Every result references recorded evidence.

| Verification | Observed result |
|---|---|
| Corrected demo | 8 passes, 0 failures, 0 inconclusive checks |
| Vulnerable demo | 4 passes, 4 failures, 0 inconclusive checks |
| Python tests | 75 passed: 26 existing intake cases and 49 new core cases |
| Course starter tests | 10 passed; kept separate from application tests |
| Dependency check | No broken requirements |
| OpenAPI example | Validated; 5 operations inventoried |
| Real localhost server | Public book 200; anonymous order 401; owner order 200; other-user order 403; admin statistics 200 for admin and 403 for an ordinary user |
| Live LLM request | Exit 0; returned JSON passed `IntakeResponse` validation |

The four intended failures are anonymous order access, access to another user's
order, access to an admin operation with an ordinary account, and an internal
profile field exposed in the response. Public book access passes in both modes.

Saved evidence: [corrected](evidence/week-12-corrected.json),
[vulnerable](evidence/week-12-vulnerable.json), and
[live intake](evidence/week-12-live-intake.json). The live check is recorded on its
actual date rather than being counted as a Week 11 execution.

## Problems Encountered

An HTTP 200 alone cannot tell whether access is legitimate. A failed owner request
also makes a cross-user comparison unreliable. The checks therefore need both an
explicit policy and a successful baseline for the same known object.

OpenAPI security rules can be inherited or overridden by an operation. Files can
also contain malformed structure, duplicate keys, or references to external data.
Those cases need handling before the inventory can be trusted.

The pinned Starlette test client emits one HTTPX deprecation warning. All current
tests pass; the warning is documented and has not been suppressed.

## Solutions

Separated expected access rules from API behavior. For restricted operations, the
comparison checks the permitted baseline and the returned resource fields. Missing
or unexpected evidence produces an inconclusive result. Sensitive fixture field
values are redacted, while their presence remains visible for the assertion.

The parser validates OpenAPI 3.0/3.1, applies operation overrides, and rejects
external references, YAML aliases, duplicate keys, and oversized/deep documents.
It does not use a specification's server URLs as scan targets. The fixture server
binds only to loopback, and the demo runs entirely in process.

## What I Learned

The main lesson from this stage is the difference between an API description, an
access policy, and observed behavior. They provide different evidence. Keeping
them separate makes the results easier to explain and helps avoid false positives.
Baseline checks and the public-book negative control make that distinction visible
in the demo.

Codex assisted with implementation, testing, and this report. The student should
be able to explain the owner-versus-other-user comparison and reproduce the demo.

## Next Week

Week 13 (23–29 November): expose the core functions through validated tool
definitions, let the LLM select tools, return actual tool results to it, and record
tool-selection traces. Add initial permission checks around the tool dispatcher.

The current fixed demo is not an autonomous agent and does not yet produce a
general OWASP/CWE security report. Those capabilities remain in the planned later
stages. Work recorded here covers the Week 12 core-functionality milestone.
