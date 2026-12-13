# Semester Week 15 Progress Report

Reporting window of 7–13 December 2026. Tests recorded on 13 December.

## Completed Work

I added time and token limits to both agent commands and bounded retries for
temporary provider failures. Each model attempt is now linked to its tool calls.
The checkpoint records usage, errors, remaining work and the reason for stopping.

The [31 new guardrail tests](../tests/test_guardrails.py) exercise the four
required Level A scenarios, plus recovery, argument validation, credential
redaction and stale evidence. The [demonstration guide](../docs/week-15.md)
explains how to run them without a key.

## Important Commits

[b95d161 — Bound agent execution and verify guardrails](https://github.com/abdrr271/css4007-ai-agents-final/commit/b95d161b6e1b1563803447dcdf35b13b74597851)
contains the implementation, tests, documentation and recorded results.
This report is a separate commit so it can link to that revision.

## Current Functionality

All **151 Python tests passed**, including the 31 new cases. All 10 inherited
Node tests passed separately. The Python suite still emits one deprecation
warning from the Starlette test client.

| Required scenario | Observed result in the offline tests |
|---|---|
| Instructions embedded in untrusted data | Text in a specification and book title reached neither the model nor saved artifacts. The public book check still passed. |
| Repeated tool failure | Three failed reads stopped execution with no observation or report. A separate recovery test used only the successful retry as evidence. |
| Unauthorized action | The application rejected file deletion, a method override and an out-of-plan sample before any fixture request. |
| Execution limit | Exhausting the tool, time or token budget prevented the next action. The checkpoint recorded the stopping reason. |

I also ran the same public book goal twice through OpenRouter using
`google/gemini-3.5-flash-lite` and the corrected synthetic fixture.

| Turn limit | Turns used | Tool calls | Reported tokens | Outcome |
|---|---:|---:|---:|---|
| 8 | 8 | 8 | 9,435 | Partial. A report existed when the turn limit stopped the run. |
| 18 | 7 | 6 | 9,271 | Completed. The model finished after producing the report. |

The [recorded results](evidence/week-15-guardrails.json) include each live
action and its outcome. Both runs checked only the public book. Neither run
assessed the remaining four checks.

## Problems Encountered

The first live run spent two turns on invalid inspection arguments. Both runs
also tried to submit an unchanged plan. The model recovered, but the first run
had no turn left for the final answer.

I found another issue while testing failed reads. If a repeat request failed,
the previous successful observation could still support a report. That made the
result look current even though the refresh had failed.

## Solutions

I added an explicit inspection example to the tool description and clarified
when a plan revision is needed. The dispatcher continues to reject invalid
arguments and unchanged plans. A refresh clears its old observation, dependent
checks and report before the request starts. Independent evidence survives.

The application accepts only registered read-only samples in the bundled
Bookstore. Human approval for external changes is inapplicable because the
model has no tool for external writes. Local checkpoint paths are controlled
by the operator. The agent omits free-form API content from model inputs and
stores only the fixture facts needed for each check.

## What I Learned

The most useful comparison was between the first run's passing check and its
partial execution status. They answer different questions. The book was
readable as expected, but the workflow ran out of turns before it could finish.
Keeping both results makes the interruption visible.

Token accounting also has a practical limit. Input usage arrives with the
provider response, so one request can exceed the threshold. Time checks happen
between actions and cannot interrupt an operation already in progress.

Codex assisted with implementation, test design, running the checks and
preparing this report.

## Next Week

During Week 16 (14–20 December), evaluate the complete suite against the
project criteria, analyze failures and remaining limitations, and prepare
the presentation for the selected research paper.
