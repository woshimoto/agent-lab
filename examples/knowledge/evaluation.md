# Evaluation Notes

LLM agent evaluation should combine deterministic checks with model-assisted
judgment. Deterministic checks can validate required sections, schema shape,
tool-call count, retrieved evidence count, and artifact existence. A critic
agent can add qualitative feedback about completeness, grounding, risk, and
interview readiness.

Good evaluation data includes successful examples, adversarial objectives,
empty knowledge-base cases, and regression tests for previously observed
failures. The goal is not to prove that the agent is perfect; the goal is to
make behavior visible enough to improve safely.

For interview use, the best demo is short: run the CLI with mock mode, show the
generated report, inspect the SQLite trace, then explain where a real LLM or
embedding model can be plugged in.
