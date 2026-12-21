# Final Report

## Fork URL and Final Commit Hash

**API Sentinel** · CSS 4007 · Updated on 21 December 2026

- Fork [abdrr271/css4007-ai-agents-final](https://github.com/abdrr271/css4007-ai-agents-final)
- Tested application and dashboard revision [`988796899ad8845dad6388c53983c45d3989c0fc`](https://github.com/abdrr271/css4007-ai-agents-final/commit/988796899ad8845dad6388c53983c45d3989c0fc)
- [Submission commit including both final reports](https://github.com/abdrr271/css4007-ai-agents-final/commits/main/reports/final-report.md)

The submission hash is supplied separately with the fork URL. The command below prints the full hash of the commit containing this report. Embedding that hash in the same commit would change it.

```powershell
git log -1 --format=%H -- reports/final-report.md
```

## Demonstrated Level and Functionality

The project targets [Level A](../A.md). A single language model selects tools, builds a plan and revises it using observations. The operator chooses one of two synthetic Bookstore versions. The workflow checks public access, order ownership, anonymous order access, administrator permissions and profile fields. Each report identifies which checks were actually performed.

The main demonstration uses the same goal in both modes. In the first, a confirmed order violation prompts an additional role check. In the second, the order policy holds and the agent omits the follow-up. A separate limited run shows how it stops. The [rehearsal](evidence/final/rehearsal.json) records these runs. The live course defense and instructor assessment are pending.

## Setup and Execution

The [local dashboard](../README.md#present-in-a-browser) streams the same workflow
used by the CLI. A Chrome rehearsal confirmed live tool events, a completed
two-finding assessment, corrected-mode replay, history and both download formats.
The [dashboard tests](../tests/test_web.py) and [custom specification tests](../tests/test_spec_review.py)
bring the [verified Python suite](evidence/final/week-17.json) to 180 cases as of 21 December.
The [Custom API page](../README.md#review-a-custom-specification)
uses local rules to summarize uploaded Swagger and OpenAPI documents. It makes no
requests to their servers and does not change the live agent's scope.
The 165-case record below predates this interface.

Start with the [quick start](../README.md#quick-start) for Python 3.12 and the pinned dependencies. The [defense guide](../docs/defense.md) contains copyable PowerShell commands. Node 22 or later runs the course utilities.

| Task | Command after installation |
|---|---|
| Run the local suite | `python -m pytest -q` in the project virtual environment |
| Check the labeled fixture offline | `python scripts/evaluate_fixture.py` |
| Run a model-selected plan | `python -m api_sentinel workflow "Check public_book and generate a report." --summary` |
| Export evidence | Add `--report-dir .private/reports` to the workflow command |
| Inspect the full trace | Omit `--summary` or open the printed checkpoint path |

The live workflow uses OpenRouter. Configure the local environment as described in [setup](../docs/setup.md). The recorded model was `google/gemini-3.5-flash-lite`. Use synthetic input only. Provider calls can consume credits. The offline suite needs no key or external target.

## Architecture and Decisions

The [client](../src/api_sentinel/client.py) validates each provider response. The [agent loop](../src/api_sentinel/agent.py) sends the goal, tool definitions and structured results back to the model. The [dispatcher](../src/api_sentinel/tools.py) validates arguments, permissions and the active plan before execution.

The fixed [Bookstore policy](../src/api_sentinel/data/bookstore-policy.json) defines which identities may read each resource. The fixture runs inside the Python process. A successful response alone cannot establish a violation. A comparison also needs a valid permitted baseline and matching resource evidence. Missing or inconsistent evidence leaves a check inconclusive.

The application recomputes results before reporting. Repeating a sample invalidates dependent conclusions, even when the refresh fails. The [exporter](../src/api_sentinel/reporting.py) preserves status and evidence in JSON and Markdown. Model commentary is excluded from verified findings.

## Evaluation Results and Limitations

The [evaluation report](evaluation-report.md) maps all 16 proposed scenarios to outcomes. On 18 December a fresh local Git clone and virtual environment passed `pip check`, **165 Python tests** and **10 separate Node tests**. The [test record](evidence/final/tests.json) lists the Python cases, including five new summary tests. One Starlette warning concerns future support for the HTTPX test client.

| Experiment | Result | Interpretation |
|---|---|---|
| [Scripted checks](evidence/week-16/fixture.json) | 4 TP, 6 TN, 0 FP and 0 FN | Precision and recall were 100% on ten known fixture cases. |
| [Repeated live goal](evidence/week-16/live.json) | All five vulnerable runs added the role check. The corrected control skipped it. | The model followed the stated condition in these trials. |
| [Final rehearsal](evidence/final/rehearsal.json) | Two completed assessments and one deliberate tool-limit stop | Summary, current evidence and stopping behavior agreed. |

These experiments use a small, known policy and one synthetic application. They cannot establish accuracy on unfamiliar services. The goal explicitly specifies the branch condition. The separate OpenAPI inspector accepts local files, but the workflow has no arbitrary-target mode. The delivered scope covers four OWASP categories. It omits API8 and CWE mapping. Checkpoints support inspection only. In-flight requests can exceed the time or token threshold.

## Tool Selection Evidence (C/A)

| Tool | Decision and evidence |
|---|---|
| `parse_openapi` | Match the registered operations to the fixture policy and return the permitted samples. |
| `update_plan` | Select check IDs. Revisions must cite existing observations and retain earlier checks. |
| `test_endpoint` | Run one predefined read and store the observation ID, identity, status and approved facts. |
| `check_security_rules` | Compare evidence with policy and return pass, fail or inconclusive. |
| `generate_report` | Verify the results again, include supported findings and identify untested checks. |

The [direct explanation example](evidence/week-13-explanation.json) used zero tools. The [final rehearsal](evidence/final/rehearsal.json) shows how different observations led to different model-selected calls. The [sample report](evidence/week-16/report.md) demonstrates all five checks with scripted decisions.

## State, Multi-step Trace, and Guardrails (A)

In the first final rehearsal, turns 1–2 inspected the specification and created a one-check plan. Turns 3–4 recorded the owner and other user as `obs-003` and `obs-004`. The comparison on turn 5 found the same order under both identities. Turn 6 cited both observations to add `admin_role`. Turns 7–9 collected and compared the role samples. Turn 10 generated the report. The model finished on turn 11.

In the corrected run, the second identity received HTTP 403. The agent finished in seven turns with the role check listed as untested. A third run exhausted a two-call limit after planning. The status was `partial`, both samples were still pending, and no report existed.

[State management](../src/api_sentinel/planning.py) records plan history, pending samples, observation IDs, checks, errors and stop reasons. It writes checkpoints atomically. The [guardrail tests](../tests/test_guardrails.py) cover embedded instructions, unauthorized actions, repeated failure and execution limits. See the [guardrail guide](../docs/week-15.md) for details. The tool registry exposes no external mutations, so approval for such changes is inapplicable. The operator controls local output locations.

## Research Paper and Presentation (A)

[Dasu, Avetisyan, Guajardo and Tan, TRIDENT](https://arxiv.org/abs/2611.35150) was first released on 25 November 2026. The [selection record](paper-selection.md) explains its relevance. The [research presentation](TRIDENT.pptx) covers prior approaches, the architecture, a bit-budget example, benchmark results and the reviewer assumption.

The project uses a single model with fixed permissions. Its limits measure resource consumption. TRIDENT studies how much untrusted information can influence planning. API Sentinel makes no claim to TRIDENT's formal guarantees.

The [project presentation](API-Sentinel.pptx) accompanies the live demonstration. The research presentation has its own 5–7 minute speaking notes. Both are prepared for oral delivery.

## AI Assistance Disclosure

I used OpenAI Codex to help interpret course requirements, design and implement the Python agent, write tests, run experiments, debug failures, prepare reports and create both presentations. The application uses a pretrained model through OpenRouter. No model training or fine-tuning was performed. I am responsible for understanding the code, explaining the evidence and responding to the instructor's unseen challenge.
