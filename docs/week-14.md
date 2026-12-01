# Week 14 — planning and execution state

The new `workflow` command extends the Week 13 tools with `update_plan`. The model
selects an ordered set of checks, runs their required samples, evaluates the results,
and generates a report. It can add follow-up checks when observations justify them.

## Run the conditional example

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m api_sentinel workflow "Start with cross-user order access. If it fails because user B can read user A's order, add admin-role access. Generate a report." --mode vulnerable
```

Repeat with `--mode corrected`. In the recorded live tests, vulnerable mode added
`admin_role` after observing cross-user exposure; corrected mode kept only the
initial check. The same conditional goal produced different subsequent actions.

Use the existing ignored `.env` for OpenRouter credentials. The model receives
synthetic evidence only. The original `agent`, `intake`, `inspect`, and `demo`
commands remain available.

## What is saved

By default, a generated `run-<id>.json` file is maintained under `.private/runs/`.
The result's `checkpoint_path` tells you which file to open. `--state-dir` lets
the operator select a different directory; the LLM cannot choose it.

The snapshot contains the goal, mode, ordered plan versions, pending samples,
check outcomes, observations, report, tool trace, counters, configured limits, and
stopping reason. It is saved before model calls, after dispatched actions, and
at termination. A temporary file is atomically replaced so an incomplete write
does not overwrite the previous snapshot. A saving error stops execution.

Snapshots support inspection after the process exits. They do **not** implement
automatic restart/resume: the program never loads a checkpoint as executable
instructions. API keys, provider conversation metadata, and private reasoning
are not saved. Local snapshots are ignored by Git; reviewed synthetic examples
are separately committed as evidence.

## Planning and adaptation rules

1. Inspect the registered specification.
2. Call `update_plan` with check IDs, a short decision summary, and an empty evidence
   list for the initial plan.
3. Run samples required by the selected checks. Actions outside the plan are rejected.
4. Evaluate the observations. Check status is derived from actual evidence, not a
   model-supplied claim that a step is done.
5. If appropriate for the user's goal, revise the plan using existing observation
   IDs. Revisions cannot silently drop selected checks; at most three revisions
   follow the initial plan.
6. Generate a report and finish, or explain the remaining partial work.

Progress returned after each tool call lists `needs_samples`, `needs_evaluation`,
`pass`, `fail`, or `inconclusive` for each planned check. Retesting invalidates
dependent checks; independent results remain available for an expanded plan.
Any new observation or plan revision invalidates the report until regenerated.

A failed policy assertion means the check found the expected evidence of a
violation; it is a completed check. A failed baseline instead makes the comparison
inconclusive and prevents the workflow from being labelled completed.

## Stopping and status

Workflow defaults: 18 model turns, 24 tool calls. Operator options are
`--max-turns` (1–24) and `--max-tool-calls` (1–24). The older `agent` command retains
its previous defaults and 12-turn maximum. Three consecutive tool errors and
provider failures stop execution. Full token/time-budget hardening remains Week 15 work.

| Execution status | Meaning |
|---|---|
| `completed` | The model finished; every selected check has a conclusive outcome and a current report exists. |
| `partial` | A plan exists, but work/report is incomplete, inconclusive, or execution stopped before normal completion. |
| `failed` | Execution stopped before establishing a plan. |
| `answered` | The model ended without establishing an assessment plan; no completed assessment is claimed. |

`stop_reason` separately records normal model completion, limits, repeated tool
errors, or provider errors. Partial/failed workflows return CLI exit code 1;
completed/answered workflows return 0. Completion is relative to the explicit
selected plan, not proof that all natural-language intentions or API risks were covered.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm test
$env:REQUIRED_WEEK = '14'
npm run validate
```

Evidence under `reports/evidence/week-14-*.json` includes the live runs and their
persisted terminal states. The first vulnerable run reached its 12-turn limit
after producing a report and was retained as partial. A later run with the new
18-turn setting finished with two plan versions. The corrected API needed no
revision. The initial limited run is retained rather than counted as a success.

The tests cover plan prerequisites, out-of-plan actions, invalid evidence references,
revision constraints, preserved independent results, incomplete/inconclusive outcomes,
checkpoint writes, storage failure, and limit/provider-error state. The existing
Starlette HTTPX deprecation warning remains documented in the earlier walkthrough.

The selected research paper is recorded in `reports/paper-selection.md`. Its
architecture is studied for the presentation; API Sentinel does not implement or
claim the paper's formal guarantees. Week 15 will broaden guardrail and recovery tests.
