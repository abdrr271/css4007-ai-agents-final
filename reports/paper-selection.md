# Research Paper Selection — Semester Week 14 (A level)

## Title

Trident: A Tri-LLM Architecture for Securing Dynamic Agentic AI Systems

## Authors

Vishnu Asutosh Dasu, Lilit Avetisyan, Jorge Guajardo, and Gang Tan.

## Original Public Release Date

25 November 2026 (arXiv v1). Verified on 1 December 2026. This falls within the
required 22 June–22 December 2026 window; the submission history confirms the
original release, not merely a revision date.

## Paper Link

[arXiv record and submission history](https://arxiv.org/abs/2611.35150)

[Version 1 full text](https://arxiv.org/html/2611.35150v1)

## Relevance and Technical Contribution

The paper separates planning, untrusted-data processing, and policy authoring
across three models, with a deterministic monitor controlling execution. It bounds
the influence of external information while allowing data-dependent replanning.
Evaluation includes AgentDojo and ReplanInject.

This directly relates to API Sentinel: responses should inform follow-up checks
without changing permissions. Our single-agent implementation does not reproduce
TRIDENT or inherit its formal guarantees. This is a proposed selection for
instructor review, not a claim of approval or completed presentation preparation.

## Figure, Algorithm, or Experiment to Explain

Explain Table I: a boolean answer carries one bit, while selecting among a fixed
set carries a bounded amount of information. Contrast these control values with
sealed free-text payloads. Then discuss the evaluation in Section V and limitations
in Section VI: policy design, user decisions, and misleading summaries remain
important. Prepare the full 5–7 minute presentation during Week 16.
