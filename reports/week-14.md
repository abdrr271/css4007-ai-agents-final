# Semester Week 14 Progress Report

Reporting window: 30 November–6 December 2026. Progress recorded on 1 December.

## Completed Work

Added a `workflow` command with explicit plans, observation-based revisions, and
saved execution state. The model selects checks through `update_plan`; application
code derives progress from recorded samples and evaluated results. A revision
must cite existing observations and cannot silently drop earlier checks.

State is saved before model calls, after tool actions, and at termination. It
includes the goal, plan versions, remaining work, observations, report, counters,
trace, and stopping reason. Snapshots support later inspection; automatic resume
is not implemented.

Selected the recent TRIDENT paper and completed [paper-selection.md](paper-selection.md).
The original arXiv release date is 25 November 2026, within the course's required
window. Selection remains subject to instructor review.

## Important Commits

- Commit: `6a49055fd9ce9369869f532c8e164f670f3fd4bd`.
- Change: explicit plans, durable checkpoints, conditional follow-up execution,
  tests, live evidence, documentation, and research paper selection.
- [View implementation commit](https://github.com/abdrr271/css4007-ai-agents-final/commit/6a49055fd9ce9369869f532c8e164f670f3fd4bd).

This report is committed separately to reference the actual implementation hash.

## Current Functionality

The same goal was run against both fixture modes: start with cross-user order
access; add an admin-role check only if the first check confirms exposure.

| Live run | Turns / tool calls | Plan versions | Result |
|---|---|---|---|
| Initial vulnerable run, 12-turn budget | 12 / 12 | 2 | Both checks failed as expected, but execution hit its limit before the final answer; retained as partial. |
| Vulnerable run, 18-turn budget | 11 / 10 | 2 | Order exposure caused the model to add admin-role testing; both violations were reported; completed. |
| Corrected run | 7 / 6 | 1 | Cross-user access was denied; no admin-role follow-up was added; completed. |

These OpenRouter runs used `google/gemini-3.5-flash-lite`. Saved traces and terminal
checkpoints are available for the [limited run](evidence/week-14-limit.json),
[completed vulnerable run](evidence/week-14-vulnerable.json), and
[corrected run](evidence/week-14-corrected.json). They demonstrate conditional
decisions, not a statistical reliability claim.

All **120 Python tests passed**, including 16 new planning/state cases. The 10
inherited Node tests also passed and are counted separately. The existing
Starlette/HTTPX deprecation warning remains documented.

## Problems Encountered

The original behavior invalidated every check when any new sample was collected.
That unnecessarily discarded completed work when a revised plan added an
independent check. Also, producing a report alone was not enough to demonstrate
normal termination: the first live workflow hit its turn limit afterward.

A model can end its answer before all planned steps finish. Its text therefore
cannot be the source of truth for completion.

## Solutions

New observations now invalidate only dependent checks, while always invalidating
the report. Independent completed work survives plan expansion. Reports must be
regenerated after changes.

Completion requires normal model termination, conclusive results for every
selected check, and a current report. Incomplete or inconclusive work stays
partial. A policy violation is a completed check; a failed baseline is not proof
of a violation.

The new workflow defaults to 18 model turns and 24 tool calls, with configurable
bounded limits. The older agent command keeps its earlier limits. The limited
live run was saved rather than relabelled successful. Checkpoints use generated
filenames and atomic replacement, and storage failure stops further execution.

## What I Learned

An explicit plan makes the difference between completed and remaining work
visible. Replanning should preserve valid evidence and record what observation
motivated the change. Persisting state also makes interrupted and failed runs
inspectable, even without implementing automatic resume.

The paper selection connects these engineering choices to research on controlling
how untrusted observations influence planning. API Sentinel does not implement
TRIDENT or claim its guarantees.

Codex assisted with implementation, testing, documentation, and identifying the
paper. The student should reproduce the conditional example and read the selected
paper before preparing its presentation.

## Next Week

Week 15 (7–13 December): broaden prompt-injection, unauthorized-action, repeated
failure, and execution-limit tests; strengthen time/token budgets, recovery, and
trace handling. The workflow remains restricted to the synthetic read-only
Bookstore. Full A-level evaluation and the paper presentation are later milestones.
