# Agent Architecture Notes

Modern LLM agents are usually built as a loop around a model, a short-term
state object, a tool registry, and a policy for stopping. More advanced systems
split responsibilities across specialized agents: a planner decomposes the
goal, a researcher gathers grounded context, a writer produces the artifact,
and a critic checks quality before the final answer is returned.

Useful portfolio projects should make the agent workflow observable. A local
trace database, structured events, and deterministic test fixtures make it
possible to explain why a model took an action. Interviewers often care less
about a large demo and more about whether the candidate understands failure
modes, evaluation, and operational boundaries.

Dependency-aware plans are easier to debug than a single opaque prompt. Each
task should have an owner, goal, and dependencies. The orchestrator can then
log the beginning and end of each step, persist intermediate artifacts, and
surface the final score from an evaluator.
