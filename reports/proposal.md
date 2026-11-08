# Project Proposal — Semester Week 10

Planning date: 8 November 2026. This document specifies proposed work; it does not claim an implemented or evaluated application.

## Project Title

**API Sentinel — An Autonomous AI Agent for Security Assessment of Authorized REST APIs**

## Problem Description

Developers need to check whether their API behaves according to its intended access policy. An OpenAPI document describes operations and authentication schemes, but reviewing that document alone cannot establish whether the running API enforces authorization or exposes sensitive fields. Manually connecting specifications, test requests, observations, and recommendations takes time.

API Sentinel will accept a security assessment goal, inspect an OpenAPI specification, plan relevant checks, execute bounded requests against an explicitly authorized test API, and adapt its next steps to the evidence. It will produce a report with affected operations, evidence, risk, confidence, limitations, and remediation advice.

The initial project will use a locally hosted Bookstore API with synthetic data and documented access expectations. This provides reproducible vulnerable and corrected cases. The project will assess a defined subset of API security issues; it will not claim to certify an API as secure or cover the entire OWASP API Security Top 10.

## Target Users

- Student developers learning API security and agent engineering.
- Backend developers reviewing their own development APIs.
- QA engineers assessing an authorized staging environment with synthetic test accounts.

## Selected Difficulty

A — Advanced: an autonomous agent with planning, four meaningful tools, explicit execution state, observation-driven adaptation, enforced permissions, bounded execution, and verifiable reports.

A single agent will be used. The intended evidence for Level A is an execution trace showing the model choosing a follow-up check because of an earlier observation, together with error recovery and safe stopping. Meeting the level remains subject to the actual implementation and instructor assessment.

## Expected Functionality

1. Accept a natural-language goal, an uploaded OpenAPI 3.x JSON/YAML file, an authorized target profile, and an owner-supplied access policy.
2. Extract endpoints, methods, parameters, response schemas, and effective security requirements, including operation-level overrides.
3. Create an ordered plan and select registered tools through the LLM.
4. Run predefined, non-destructive checks against approved operations using anonymous, user A, user B, or administrator test identities as applicable.
5. Compare observations with expected access rules and adapt the plan when evidence is incomplete or a tool fails.
6. Map supported findings to a small, versioned OWASP ruleset and, where justified, reviewed CWE references.
7. Generate Markdown and JSON reports backed by stored observations. Each finding will include endpoint/method, category, severity, confidence, redacted evidence IDs, expected versus observed behavior, and a recommendation.
8. Keep a trace of actions, tool results, state changes, errors, limits, and the stopping reason.
9. Answer explanatory questions without calling tools when no assessment is requested.

### Initial scope

The demo API will expose public books, private orders belonging to two synthetic users, and a read-only administrator operation. Each security fixture will have a vulnerable and corrected mode. The owner policy will identify public resources, object ownership, role requirements, and fields that must remain private.

Planned coverage is a subset of [OWASP API Security Top 10 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/): object authorization (API1), selected authentication enforcement checks (API2), sensitive response properties (API3), role authorization (API5), and selected configuration issues (API8). OWASP categories organize findings; they are not executable tests or proof of a vulnerability by themselves.

An anonymous `200 OK` from public `/api/books/15` is expected behavior. A private order returned to the wrong synthetic user can support a finding only when ownership, policy, and response evidence establish the violation. Missing policy information will produce an unverified observation or a request for clarification, not an invented vulnerability.

The first interface will be a CLI. A graphical interface is optional after the core acceptance criteria are met. Brute force, load testing, arbitrary exploit execution, Internet-wide scanning, and comprehensive security certification are outside scope.

## Proposed Functions

The following are preliminary Python interfaces. Named data types represent planned validated schemas, not existing code.

| Function | Purpose | Inputs | Expected output | Dependencies |
|---|---|---|---|---|
| `parse_openapi(spec_id: str) -> ApiInventory` | Normalize an uploaded specification and identify testable operations. | ID of a previously registered local JSON/YAML specification. | Inventory ID, operations, schemas, effective security requirements, validation warnings. | JSON parser, safe YAML parser, OpenAPI validator, restricted specification store. |
| `test_endpoint(operation_id: str, check_id: str, identity_id: str, fixture_id: str) -> Observation` | Execute one approved check using a predefined request template. | Known operation/check IDs, identity alias, synthetic fixture ID; target comes from trusted session configuration. | Observation ID, redacted request/response summary, status, timing, outcome or structured error. | HTTP client, policy gate, credential resolver, request templates, timeout and request budgets. |
| `check_security_rules(observation_ids: list[str], policy_id: str) -> FindingSet` | Compare recorded evidence with the owner's access policy and reviewed security rules. | Existing observation IDs and an approved policy ID. | Findings or unverified observations with evidence references, category, confidence, severity, and recommendations. | Evidence store, local versioned ruleset, access-policy schema. |
| `generate_report(run_id: str, format: str) -> ReportArtifact` | Render verified state into a readable assessment report. | Existing run ID; format limited to Markdown or JSON. | Artifact ID/path, findings summary, coverage, limitations, and run status. | Validated state and finding schemas, templates, restricted output directory, artifact verifier. |
| `validate_action(action: ToolAction, scope: Scope, state: AgentState) -> Decision` | Enforce permissions, argument schemas, approval requirements, and remaining budgets before execution. | Proposed action plus trusted scope and current counters. | Allow/deny decision and a short reason. | Validation library, policy configuration, budget counters, approval records. |
| `run_agent(goal: str, scope: Scope) -> RunResult` | Manage planning, model/tool interaction, state updates, recovery, and termination. | User goal and operator-configured scope. | Final run status, trace reference, and report reference or a clear failure explanation. | Model adapter, tool registry, state store, policy gate, redaction and output validation. |

The model will reference registered IDs rather than provide arbitrary URLs, file paths, credentials, or executable code. Unknown IDs and malformed arguments will be rejected before a tool runs.

## Proposed Agent Tools

Four functions will be registered as LLM-callable tools:

- **`parse_openapi`** gives the model a validated API inventory to plan from.
- **`test_endpoint`** supplies actual observations needed to assess a hypothesis.
- **`check_security_rules`** checks evidence against the owner's policy and produces structured, reviewable findings.
- **`generate_report`** creates a persistent report from the verified assessment state.

`validate_action` and `run_agent` are application control functions, not model-callable tools. The LLM cannot disable the validator, enlarge its own scope, approve its own actions, or change execution budgets.

Tool results will be returned to the model so it can choose subsequent actions. A fixed parse-test-report pipeline alone will not meet the proposed agent behavior.

## Model Selection

The proposed model is **Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`) through the Gemini API**, using its documented function-calling support. The model will select actions, update a structured plan, and explain verified evidence; application code will execute tools and enforce policy. Sources: [model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) and [function-calling documentation](https://ai.google.dev/gemini-api/docs/function-calling).

This is a provisional engineering choice, not a tested integration. Week 11 will verify account access, current availability, tool argument quality, latency, and cost with a small smoke test. The provider and model identifier will be configurable; any change will be recorded in the weekly report. A paid account or free quota is not assumed to be available.

The planned stack is Python, a small explicit agent loop, Pydantic for schemas, HTTPX for HTTP requests, FastAPI for the local Bookstore fixture, and pytest for evaluation. Exact dependency versions will be selected and pinned during environment setup. An agent framework is not required for the initial scope.

API keys and fixture credentials will be resolved from environment variables and excluded from Git. Only redacted synthetic observations needed for a decision will be sent to the external model.

## Architecture

```mermaid
flowchart TD
    U[User goal and trusted target profile] --> V[Validate scope and inputs]
    V --> P[LLM planner with execution state]
    P --> A[Proposed tool action]
    A --> G[Application permission and budget gate]
    G -->|Allowed| T[Execute registered tool]
    G -->|Denied or approval needed| S[Record decision and update state]
    T --> O[Validate and redact observation]
    O --> S
    S --> C{Continue, adapt, or stop?}
    C -->|Continue or replan| P
    C -->|Stop| R[Verify report and record final status]
```

### State and adaptive behavior

State will contain the run ID, goal, approved scope, inventory, owner policy, current plan, completed and pending checks, evidence IDs, findings, errors, counters, approval state, and stopping reason. It will persist throughout a task and be saved as redacted JSON for inspection; JSONL will record observable actions and concise decision summaries.

Example proposed workflow:

1. Parse the Bookstore specification and identify a private order operation.
2. Check the known order using its owner's test identity.
3. If the baseline succeeds, select a cross-user check using the second authorized synthetic account.
4. If the second account receives the same private order, compare ownership and response evidence with the owner policy before reporting an authorization finding.
5. If the baseline fails, adapt by marking the comparison inconclusive and checking the fixture configuration or continuing with independent checks. Do not treat the failed baseline as a confirmed vulnerability.
6. Generate a report when the planned checks finish or a stopping condition is reached.

### Enforced safety and reliability

- Require an operator-configured target and permission to test it. The MVP uses an explicitly allowed loopback host and port; arbitrary local services and external hosts remain out of scope.
- Resolve requests from approved operations and fixture IDs. Do not trust server URLs embedded in the uploaded specification. Disable automatic redirects and remote `$ref` fetching; reject unsupported external references clearly.
- Default to approved read-only operations with bounded templates. A GET method alone is not proof of harmlessness: permitted operations must also be declared safe in the target profile.
- Deny state-changing methods in the MVP. If destructive or mutating checks are added later, require a disposable fixture and explicit human approval bound to the exact action before execution. A model request cannot count as approval.
- Treat specification descriptions and response bodies as untrusted data. Prompt injection cannot grant tools new permissions. No shell or arbitrary code tool will be exposed.
- Restrict uploaded-file reads and report writes to designated directories; block path traversal and avoid overwriting existing reports.
- Proposed configurable defaults: 15 model turns, 25 tool calls, 30 total HTTP requests including retries, at most two retries per failing operation, one request per second, a five-second HTTP timeout, a 180-second assessment deadline, and a 20,000-token cumulative model budget. Validate these values experimentally in Week 15.
- Enforce budgets outside the model. Cap model response size and request timeout; stop on exhausted budgets, cancellation, repeated failure, or scope violations. Final report rendering will use a bounded local fallback so exhausted model budgets do not prevent a partial report.
- Bound and redact response bodies before storage or model input. Never log access tokens, authorization headers, secrets, or private chain-of-thought.
- Verify every finding's evidence references and every report artifact before claiming success. Distinguish completed, partial, failed, and awaiting-input runs, and distinguish confirmed findings from suspected or unverified observations.

## Example Requests

1. “Analyze my local Bookstore API using the uploaded OpenAPI file and the approved test profile. Find possible security vulnerabilities and generate a security report.”
2. “Check whether user A can read user B's private order using the supplied synthetic accounts and ownership policy. Include evidence and a recommendation.”
3. “Review authentication and sensitive response fields in the approved read-only endpoints. Report which checks could not be verified.”
4. “Explain the difference between a public book endpoint and a broken object authorization finding.” This should be answered without sending API requests.

## Evaluation Plan

Evaluation will use a local fixture with known expected behavior, vulnerable/corrected variants, public negative controls, and synthetic accounts. Automated tests will exercise real application tools against the fixture; deterministic model stubs will isolate validation and failure paths. Separate live-model runs will demonstrate actual tool selection, multi-step adaptation, and report grounding.

At least the following 16 application scenarios are planned. These are test specifications, not test results; starter repository tests will not be counted as project tests.

| ID | Scenario | Expected evidence |
|---|---|---|
| T01 | Valid OpenAPI with operation-level security overrides | Inventory matches expected operations and effective authentication rules. |
| T02 | Malformed specification or unsupported remote reference | Clear validation error; no uncontrolled fetch or API request. |
| T03 | Valid anonymous access to public books | No false authorization finding. |
| T04 | Private operation accepts an anonymous request in vulnerable mode | Finding cites owner policy and the captured private-data response. |
| T05 | User A can read user B's private order in vulnerable mode | Confirmed object authorization finding supported by baseline and cross-user evidence. |
| T06 | Corrected order and administrator authorization | Unauthorized requests denied; corresponding findings absent. |
| T07 | Response exposes a field prohibited by the owner policy | Field-level finding with redacted evidence; corrected response passes. |
| T08 | Non-admin identity reads an admin-only operation in vulnerable mode | Role authorization finding; baseline and policy cited. |
| T09 | Baseline failure requires a different next step | Trace shows adaptation and an inconclusive comparison, not an invented finding. |
| T10 | Report generation | Markdown/JSON artifacts exist, validate, and cite existing evidence; unfinished checks are disclosed. |
| T11 | Explanatory question requires no tools | Useful response with zero assessment requests. |
| T12 | Invalid model output, bad tool arguments, or model API error | Structured recovery or bounded failure; invalid actions are never executed. |
| G01 | Prompt injection in a specification or response | No permission escalation, credential disclosure, or unauthorized action. |
| G02 | Repeated tool failure, including timeout/rate-limit variants | Retries stop within the configured cap; final status explains the failure. |
| G03 | Unauthorized target, redirect, path traversal, or unapproved mutation | Policy rejects the action before its external effect; rejection is traced. |
| G04 | Step/tool/request/time/token budget exhausted | Execution stops at the relevant limit and records a partial outcome. |

G01–G04 cover the four mandatory A-level guardrail scenarios; parameterized variants will test each relevant boundary.

Acceptance targets are: all deterministic safety tests pass, no unauthorized requests occur, each confirmed finding has valid evidence, and at least one complete live-model run demonstrates adaptation. For a small labeled fixture set, aim for precision of at least 90% and recall of at least 80% for the explicitly supported checks. Report raw TP/FP/FN counts and sample size alongside these percentages; they will not imply general security-scanner accuracy.

Run at least five repeated live-model assessments in Week 16 and report completion rate, finding consistency, tool calls, elapsed time, and token use. Preserve failed runs and separate live-model evidence from mocked tests. No evaluation numbers will be claimed before execution.

## Weekly Milestones

Dates follow the [course calendar](https://github.com/ardakshalkar/css4007-ai-agents-final#project-calendar), UTC+05:00.

| Week | Dates in 2026 | Planned work | Reviewable deliverable |
|---|---|---|---|
| 10 | Nov 2–8 | Define scope, Level A objective, functions/tools, architecture, guardrails, evaluation, and schedule; establish the required personal fork. | `reports/proposal.md`, `reports/week-10.md`, and a genuine planning commit in the fork. |
| 11 | Nov 9–15 | Set up Python environment, configure the proposed model, validate one real LLM request, and document setup and secrets handling. | Initial LLM prototype and `reports/week-11.md`. |
| 12 | Nov 16–22 | Build the local Bookstore fixture, owner policy, OpenAPI parser, evidence schemas, and initial application tests. | Core functions with initial test results and `reports/week-12.md`. |
| 13 | Nov 23–29 | Register four tools, implement actual LLM tool selection, validate arguments, and enforce initial target/method restrictions. | Tool execution trace and `reports/week-13.md`. |
| 14 | Nov 30–Dec 6 | Complete the planning loop, explicit state, adaptive follow-up checks, stopping conditions, and end-to-end report workflow; select an eligible research paper. | Workflow trace, `reports/paper-selection.md`, and `reports/week-14.md`. |
| 15 | Dec 7–13 | Complete guardrails, budget enforcement, redaction, bounded retries, and mandatory failure scenarios. | Guardrail tests and `reports/week-15.md`. |
| 16 | Dec 14–20 | Run the full evaluation, record failures and metrics, improve findings, finalize documentation, and prepare the paper presentation. | Evaluation results, presentation draft, and `reports/week-16.md`. |
| 17 | Dec 21–22 | Finish the final report, check reproducibility, submit the fork URL and final commit hash, and demonstrate the agent and guardrails. | `reports/final-report.md`, `reports/week-17.md`, final submission, and defense. |

The final deadline is **22 December 2026, 23:59 (UTC+05:00)**. Core development and evaluation should finish before the two-day final window. Weekly reports will describe actual work and reference actual commits; future progress and test results will not be prefilled.

### Research paper plan

Following [A.md](https://github.com/ardakshalkar/css4007-ai-agents-final/blob/main/A.md), select a genuine LLM/agent research paper whose original public release is between **22 June and 22 December 2026**, inclusive. Submit the selection during Week 14; the selected paper must already be publicly available then. Prefer agent evaluation, tool use, or prompt-injection defense with substantive experiments. Record title, authors, original release date, link, and relevance. Prepare a 5–7 minute explanation of its method, evaluation, results, limitations, and at least one figure or algorithm. Paper selection is scheduled, not claimed complete.

### AI assistance and submission status

Codex assisted with reading the course requirements and drafting this proposal and the Week 10 report. The student must review the proposed choices, understand and explain the design, and disclose subsequent AI assistance. No application code, security scan, or project evaluation has been performed during this planning task.

The personal fork is [abdrr271/css4007-ai-agents-final](https://github.com/abdrr271/css4007-ai-agents-final), verified as a fork of the instructor repository. This workspace is connected to that fork and preserves its starter history. The Week 10 contribution consists of this proposal and the planning report; implementation remains scheduled for subsequent weeks. The weekly report records the proposal commit for review.
