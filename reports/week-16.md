# Semester Week 16 Progress Report

Reporting period of 14–20 December 2026. Work recorded on 17 December.

## Completed Work

I ran the Python and Node suites, checked the 16 scenarios from the proposal
and repeated the conditional workflow through OpenRouter. The [evaluation
report](evaluation-report.md) separates local fixture results from live model
behavior. It includes all four mandatory guardrail scenarios.

I also prepared an [eight-slide presentation](TRIDENT.pptx) on the selected
TRIDENT preprint. It covers the invoice example, earlier approaches, the
architecture in Figure 1, information budgets, experiments and limitations.
The speaking notes and [practice questions](../docs/week-16.md#questions-to-rehearse)
support a 5–7 minute explanation.

## Important Commits

[79e340f — Verify evidence, evaluate workflows and prepare the paper presentation](https://github.com/abdrr271/css4007-ai-agents-final/commit/79e340f9c00279edf93bd84fac55ca6d3de8c26f)
contains the implementation, tests, reproduction scripts, measured results and
presentation. This report links to the implementation in a separate commit.

## Current Functionality

The agent can export Markdown and JSON reports to an operator-selected directory.
Each confirmed fixture finding includes a category, local severity estimate,
confidence, request, recommendation and observation IDs. The exports preserve
the execution status and list untested checks.

All 160 Python cases passed, including nine new cases. The ten inherited Node
tests passed separately. Across ten labeled fixture cases, the tool reported
four true positives, six true negatives and no misclassifications.

In [five repeated live runs](evidence/week-16/live.json), the model added an
administrator check after confirming cross-user order access. All five runs
finished with the same two findings. Mean time was 15.053 seconds. The corrected
control finished in 9.531 seconds and omitted the follow-up as requested.

## Problems Encountered

The original suite passed, but a manual test exposed a gap. A book check could
cite a valid profile observation because verification only looked for an
existing ID. An unrelated observation could therefore make an incorrect report
look credible. Redirect responses also needed a clear rejection in the trace.

## Solutions

Before reporting, the application now checks ID uniqueness, verifies sample
identity and recomputes check results against current evidence. It clears stale
reports if verification fails. The [new tests](../tests/test_evaluation.py)
cover mismatched evidence, duplicate IDs, wrong identities, changed verdicts,
redirect rejection, baseline recovery and partial exports.

## What I Learned

The corrected control was essential. Five identical outcomes on the vulnerable
fixture alone could also come from always running both checks. The control showed
that the model followed the condition when the first result changed.

The small fixture cannot establish accuracy on other APIs. The paper also helped
me distinguish resource limits from limits on how much untrusted information
can influence a plan. API Sentinel implements the former and has no formal
TRIDENT guarantee.

Codex assisted with implementation, testing, analysis, documentation, and
preparing the slides and speaker notes. The oral presentation is still pending.

## Next Week

During Week 17, check setup from a fresh checkout, complete the final report,
prepare the live demonstration and unseen-test walkthrough, then submit the
fork URL and final commit hash according to the course instructions.
