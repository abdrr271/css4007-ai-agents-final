# Semester Week 13 Progress Report

Reporting window: 23–29 November 2026. Progress recorded on 28 November.

## Completed Work

Connected four tools to the LLM: `parse_openapi`, `test_endpoint`,
`check_security_rules`, and `generate_report`. The model receives their schemas,
chooses calls, and receives the actual results before deciding what to do next.

Added an application-side dispatcher that validates arguments and limits access
to the bundled Bookstore. The model cannot supply arbitrary URLs, file paths,
HTTP methods, tokens, or shell commands. Added a bounded tool-calling loop, error
feedback, execution traces, and a new `agent` CLI command.

Ran three live OpenRouter workflows and added 29 automated test cases. Usage and
tool permissions are described in [the Week 13 guide](../docs/week-13.md).

## Important Commits

- Commit: `3027f226fdfb44a53aaaa7adee05c6abc86f12d5`.
- Change: model-selected tools, validated dispatch, initial multi-step orchestration,
  tests, usage documentation, and live traces.
- [View implementation commit](https://github.com/abdrr271/css4007-ai-agents-final/commit/3027f226fdfb44a53aaaa7adee05c6abc86f12d5).

This report is committed separately to reference the implementation's actual hash.

## Current Functionality

The `agent` command now performs model-selected checks on the local synthetic API.
It is separate from the older deterministic `demo` command. Each test tool call
runs one selected request; the rule tool evaluates recorded evidence; the report
tool builds the output from those evaluations and lists untested checks.

Live runs used OpenRouter with `google/gemini-3.5-flash-lite`:

| Request | Model turns | Tool calls | Result |
|---|---|---|---|
| All supported checks, vulnerable mode | 7 | 15 | Public access passed; four expected violations identified; report generated. |
| Public access and cross-user order access, corrected mode | 9 | 8 | Both passed; the other three checks explicitly remained untested. |
| Explain public access without scanning | 1 | 0 | Direct answer, no fabricated observations or report. |

Saved traces: [vulnerable](evidence/week-13-vulnerable.json),
[corrected](evidence/week-13-corrected.json), and
[explanation](evidence/week-13-explanation.json). These are individual observed
runs, not estimates of general reliability.

All **104 Python tests passed**: 75 existing cases and 29 new tool/agent cases.
The 10 inherited Node starter tests also passed and are counted separately.
The existing Starlette/HTTPX deprecation warning remains; it did not fail testing.

## Problems Encountered

In both live assessment runs, the model's first inspection call had invalid
arguments. Allowing such a call to execute would make model-side schema requests
insufficient as a permission boundary.

Another issue is stale evidence: repeating a request can change the observations
after a check or report has already been produced. A final natural-language answer
can also sound more complete than the actual work performed.

## Solutions

The dispatcher rejected the invalid calls and returned an error. The model then
corrected the arguments and continued; the traces retain both failed and accepted
calls. Missing evidence is similarly returned as an error rather than interpreted
as a finding.

New test observations invalidate previous checks and reports, requiring fresh
evaluation. Reports verify evidence references and explicitly identify untested
checks. Final LLM prose is labelled commentary; verified outcomes come from the
application-generated report.

Defaults limit execution to 10 model turns and 20 tool calls. Three consecutive
tool errors stop the run. Provider failures and limit stops preserve partial traces.
Raw rejected arguments, authorization headers, API keys, and private reasoning
are excluded from exported traces. Only synthetic fixture data is used.

## What I Learned

Tool calling separates choosing an action from executing it. The model proposes
the action, but application code decides whether its arguments and permissions
are acceptable. Returning a tool error gives the model a chance to correct a
request without weakening that boundary.

The live runs also show why coverage must be explicit: a successful check of two
operations does not mean every supported security rule was evaluated.

Codex assisted with implementation, testing, and this report. The student should
be able to follow one tool call from the model response through validation,
execution, the returned observation, and the next model decision.

## Next Week

Week 14 (30 November–6 December): develop explicit plans and durable execution
state, strengthen observation-driven adaptation and stopping behavior, and
demonstrate the end-to-end workflow. Select an eligible recent LLM/agent research
paper and complete `reports/paper-selection.md`.

This week delivers the integrated tool prototype and starts multi-step
orchestration. It does not claim a finished Level A agent or general-purpose API
security scanner.
