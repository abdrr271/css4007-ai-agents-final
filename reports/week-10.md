# Semester Week 10 Progress Report

Reporting window: 2–8 November 2026. Prepared on 8 November 2026.

Repository: [abdrr271/css4007-ai-agents-final](https://github.com/abdrr271/css4007-ai-agents-final). This report documents the Week 10 planning contribution for review.

## Completed Work

- Reviewed the instructor's shared requirements, the D/C foundations, the A-level requirements, and the proposal/report templates.
- Developed the API Sentinel idea into a proposal targeting Level A.
- Defined a bounded initial scope: an authorized local Bookstore API, synthetic users and objects, predefined read-only checks, and evidence-based reports.
- Specified four model-callable tools, supporting control functions, inputs, outputs, and dependencies.
- Documented the agent workflow, execution state, adaptive decisions, permission checks, stopping conditions, and output verification.
- Planned 16 evaluation scenarios, including all four mandatory guardrail scenarios, and milestones for Weeks 10–17.
- Scheduled the research paper selection for Week 14 and recorded the original-publication-date requirement.
- Verified the personal fork, connected the local workspace to it, and preserved the instructor's starter history and files.

Codex assisted with requirements analysis and drafting. The student should review and understand these decisions before submission. No implementation or experimental results are claimed.

## Important Commits

- Commit hash: `0539cb7bfe499d2df2f4657596444e69bc95f492`.
- Description: proposed API Sentinel's scope, four agent tools, architecture, guardrails, evaluation scenarios, and weekly milestones.
- Link: [docs: propose API Sentinel scope and weekly plan](https://github.com/abdrr271/css4007-ai-agents-final/commit/0539cb7bfe499d2df2f4657596444e69bc95f492).

This report is recorded in a subsequent documentation commit so it can reference the proposal's actual commit hash. Both changes belong to the same Week 10 planning contribution.

## Current Functionality

The project currently has planning documents only. There is no working LLM integration, API test runner, Bookstore fixture, autonomous loop, or generated security report. The first working LLM request is planned for Week 11.

## Problems Encountered

- A general-purpose vulnerability scanner would be too broad for an individual project in the available schedule.
- An unauthenticated successful response does not establish a vulnerability when the endpoint is intentionally public.
- HTTP observations and API descriptions alone may not reveal the intended ownership and role policy.
- Security testing introduces target-permission and side-effect risks that must be controlled by application code.
- Model access and account-specific availability have not yet been tested.

## Solutions

- Limited the initial assessment to a local synthetic fixture and a documented subset of security checks.
- Added an owner-supplied access policy, known identities and object ownership, vulnerable/corrected fixtures, and public negative controls.
- Required evidence references and separate confirmed, suspected, and unverified outcomes.
- Planned a permission gate outside the LLM, approved request templates, bounded execution, and denial of state-changing operations in the MVP.
- Proposed a configurable Gemini model adapter and scheduled access and tool-calling smoke tests for Week 11.

## What I Learned

The planning work identifies these concepts for the student to review and explain:

- A-level autonomy requires observable state, adaptation, recovery, and stopping behavior; the number of tools or use of a framework alone is insufficient.
- The model selects actions, while application code controls whether those actions may execute.
- Authorization findings require an expected policy and supporting observations, including negative controls for legitimate public access.
- A useful security report must disclose incomplete coverage and uncertainty.
- Weekly evidence must reflect genuine progress, and AI assistance must be disclosed.

This section records concepts covered by the draft, rather than claiming a completed personal understanding assessment.

## Next Week

During Week 11, 9–15 November:

1. Set up the Python environment and document reproducible installation.
2. Configure the model through environment variables and verify one real LLM request.
3. Validate a small structured response and handle missing credentials or provider errors.
4. Record the exact model identifier, setup instructions, actual progress, and commits in `reports/week-11.md`.
