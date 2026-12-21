# Semester Week 17 Progress Report

## Completed Work

On **21 December 2026**, I added three regression cases for the dashboard and verified the delivery in a separate clone. I checked both recorded workflows without an API key and tested how the live endpoint behaves when credentials are missing. The oral defense and course submission are pending.

The following preparation took place on **18 December**, before the Week 17 window.

I tested installation in a separate Git clone with a fresh virtual environment, added a compact workflow display, rehearsed both outcomes of the conditional task and verified a deliberate stop. I updated the [README](../README.md), prepared the [final report](final-report.md) and created a [bilingual defense guide](../docs/defense.md).

## Important Commits

- [9887968](https://github.com/abdrr271/css4007-ai-agents-final/commit/988796899ad8845dad6388c53983c45d3989c0fc) verifies evidence and plan changes in both offline recordings and checks failure handling for a live request without credentials.

- [4e5f0d4](https://github.com/abdrr271/css4007-ai-agents-final/commit/4e5f0d415dd2ebc42485e6e7fb5ce9fa033a02fa) adds the workflow summary and five regression tests.
- [3694f77](https://github.com/abdrr271/css4007-ai-agents-final/commit/3694f77fcd86d679faad24a964ba7a15127a24c6) contains the final setup guide, defense materials and measured results.

## Current Functionality

The [21 December verification](evidence/final/week-17.json) passed 180 Python tests and 10 separate Node tests. The dependency check passed. The offline fixture reproduced all ten expected labels. The live results below come from the earlier rehearsal.

The `workflow --summary` view shows validated tool actions, plan revisions, evidence IDs, current findings, untested checks, usage and stopping status. The default output remains JSON. Full checkpoints stay local.

The [clean installation](evidence/final/tests.json) passed all 165 application tests and 10 inherited Node tests. The local fixture reproduced four known violations and six conforming cases. The four required guardrail scenarios also passed in a focused run.

| OpenRouter rehearsal | Turns / calls | Seconds | Tokens | Outcome |
|---|---|---:|---:|---|
| Vulnerable fixture | 11 / 10 | 14.719 | 18,561 | Two violations, completed |
| Corrected control | 7 / 6 | 9.437 | 9,873 | Order check passed, completed |
| Two-call budget | 2 / 2 | 2.468 | 2,026 | Partial, no report |

The [rehearsal record](evidence/final/rehearsal.json) includes each action and the remaining work. Live decisions and latency can vary.

## Problems Encountered

The initial dashboard tests checked finding counts but did not establish that the recorded actions supported each conclusion. A live request without credentials also needed an explicit check while recorded results were available.

The full trace is too long to follow easily during the short demonstration. It also includes historical report-generation events that can precede a later refresh. A viewer could mistake an old result for the current assessment. The existing Starlette deprecation warning remains visible in the Python suite.

## Solutions

The new tests follow the actions in order, match evidence IDs to earlier observations and check the final report against each branch. A missing key produced a model error without a report even when the replay was available.

The compact view renders past actions in order and reads final findings only from the current report. Tests cover stale reports, interrupted execution, redaction of rejected arguments, evidence links and unchanged JSON output. I kept the complete trace available for inspection and verified that both export formats retained the same status as the run.

## What I Learned

An assessment can finish successfully while reporting policy violations. A stopped workflow can also have a historical report in its trace. Showing the execution status, current evidence and untested scope together makes both cases easier to explain. Codex assisted with implementation, testing and preparation of the defense materials.

## Next Week

This is the last scheduled project milestone. Remaining course activities are submission of the fork URL and final hash, the live demonstration, the instructor's guardrail challenge and the [TRIDENT presentation](TRIDENT.pptx). No later development week is scheduled.
