# Week 16 reproduction guide

Start in the repository root after [environment setup](setup.md). The [evaluation report](../reports/evaluation-report.md) maps all 16 proposal scenarios to evidence.

## Offline checks

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/test_guardrails.py tests/test_evaluation.py -v
.\.venv\Scripts\python.exe scripts/evaluate_fixture.py
npm test
$env:REQUIRED_WEEK = "16"
npm run validate
```

The fixture script uses scripted turns to isolate local tools and report logic. It compares both modes with the expected labels in the script. Look for four true positives, six true negatives and zero errors. It writes `.private/week-16/fixture.json` and a fresh assessment folder under each mode. Compare with the [recorded labels](../reports/evidence/week-16/fixture.json).

## Live workflow

The following commands use OpenRouter credits. Keep credentials in the ignored local `.env`. The model sees only the synthetic task and filtered observations.

```powershell
.\.venv\Scripts\python.exe -m api_sentinel workflow "Start with cross_user_order. If it confirms a violation, add admin_role. Generate a report and finish." --mode vulnerable --report-dir .private/reports
```

Repeat with `--mode corrected` to check whether the model stops after the first comparison. For the exact recorded prompt and limits, use the series command below.

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_live.py
```

The series runs five independent vulnerable trials followed by a corrected control. It saves the summary after each trial to `.private/week-16/live.json` and retains checkpoints in `.private/week-16/runs/`. It stops early if the provider fails before any tool runs. Archive the previous summary under a different name before repeating the series. Compare the [recorded traces](../reports/evidence/week-16/live.json) with the new ones. Model decisions, usage and latency can vary.

## Reading the evidence

1. Check that the initial plan selects only the order comparison.
2. Locate the two observation IDs used by the order check. In vulnerable mode, verify that the later revision cites recorded evidence and adds the role check.
3. In corrected mode, confirm the order check passes and the role check remains untested.
4. Check both `execution_status` and `stop_reason`. A policy violation is a completed check. A workflow may still be partial even when a report exists.

Both `agent` and `workflow` accept `--report-dir`. The operator chooses this directory. The model has no file-writing tool. When a report exists, the application saves `report.md` and `report.json` under a new assessment ID. Without a report it writes neither file. The exports contain the policy ID, scope, results, untested checks, evidence and any verified findings. The Markdown view summarizes observations while JSON includes the retained facts.

## Research presentation

The [eight-slide presentation](../reports/TRIDENT.pptx) includes an English speaking script in the PowerPoint notes. At about 120 words per minute the script takes roughly six minutes. The source is [Dasu et al., TRIDENT, arXiv v1](https://arxiv.org/html/2611.35150v1). The [selection record](../reports/paper-selection.md) gives the original release date.

| Slides | Time | Main point |
|---|---:|---|
| 1–2 | 1 min 15 s | Explain why reading an invoice should not give its sender control over the payment destination. |
| 3–4 | 1 min 35 s | Compare earlier systems, then trace the three models and the deterministic monitor through Figure 1. |
| 5 | 55 s | Use Table I to explain why two choices cost one bit and four choices cost two. |
| 6–7 | 1 min 35 s | Explain the benchmarks and compare task completion with attack success in Table II. |
| 8 | 50 s | Explain the reviewer assumption, policy gaps and the scope of API Sentinel. |

### Questions to rehearse

**Why separate the policy writer from the planner?** A planner can adapt to observed data. Giving its proposals to the policy writer would create an indirect path for that data to influence permissions.

**Can one bit cause harm?** Yes. A false yes can select a harmful action that a permissive policy already allows. A bound on possible choices does not establish their correctness.

**Why report two success rates?** A user task can finish even when the attacker also achieves a goal. A system that stops every task could suppress attacks while providing very little utility.

**Does the zero rate apply to real users?** The ReplanInject calculation assumes a reviewer who rejects every request exposing the attacker's action. Real reviewers may miss one. The automatic-approval comparison on slide 7 uses a different assumption.

**Did API Sentinel reproduce TRIDENT?** API Sentinel uses one model, a fixed read-only registry and local evidence checks. Its time and token limits constrain resource use. TRIDENT also limits how much untrusted information can shape a plan. The Bookstore tests cannot establish that formal guarantee.
