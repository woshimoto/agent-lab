from __future__ import annotations

import json
import re
from dataclasses import asdict
from typing import Dict, List

from agent_lab.llm import LLMClient
from agent_lab.models import AgentResult, Critique, Evidence, Message, Plan, Task
from agent_lab.tools import ToolRegistry


def extract_json(text: str) -> Dict[str, object]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


class PlannerAgent:
    name = "planner"

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def plan(self, objective: str) -> Plan:
        prompt = (
            "Create a compact JSON task plan for a multi-agent LLM workflow. "
            "Return only JSON with a tasks array. Each task needs task_id, title, "
            "goal, owner, and depends_on.\nObjective: "
            + objective
        )
        try:
            payload = extract_json(
                self.llm.complete(
                    [
                        Message("system", "You are a pragmatic agent planner."),
                        Message("user", prompt),
                    ],
                    json_mode=True,
                )
            )
            tasks = [
                Task(
                    task_id=str(item["task_id"]),
                    title=str(item["title"]),
                    goal=str(item["goal"]),
                    owner=str(item["owner"]),
                    depends_on=[str(dep) for dep in item.get("depends_on", [])],
                )
                for item in payload.get("tasks", [])
            ]
            if tasks:
                return Plan(objective=objective, tasks=tasks)
        except Exception:
            pass
        return Plan(
            objective=objective,
            tasks=[
                Task("T1", "Decompose objective", "Identify scope, constraints, and required output.", "planner"),
                Task("T2", "Retrieve context", "Find relevant knowledge chunks for grounding.", "researcher", ["T1"]),
                Task("T3", "Write deliverable", "Produce a structured markdown artifact.", "writer", ["T2"]),
                Task("T4", "Critique deliverable", "Score the result and list improvement risks.", "critic", ["T3"]),
            ],
        )


class ResearcherAgent:
    name = "researcher"

    def __init__(self, tools: ToolRegistry) -> None:
        self.tools = tools

    def research(self, objective: str, plan: Plan) -> AgentResult:
        queries = [
            objective,
            "agent architecture planning tool use memory RAG evaluation",
            "LLM agent risks observability deterministic tests",
        ]
        evidence: List[Evidence] = []
        for query in queries:
            raw = self.tools.call("search_knowledge", {"query": query, "limit": 3})
            for block in raw.split("\n\n---\n\n"):
                if not block.startswith("source="):
                    continue
                header, _, text = block.partition("\n")
                source_part, _, score_part = header.partition(" score=")
                source = source_part.replace("source=", "")
                try:
                    score = float(score_part)
                except ValueError:
                    score = 0.0
                evidence.append(Evidence(source=source, score=score, text=text.strip()))

        unique: Dict[str, Evidence] = {}
        for item in evidence:
            unique.setdefault(item.source, item)
        ranked = sorted(unique.values(), key=lambda item: item.score, reverse=True)[:6]
        return AgentResult(
            agent=self.name,
            summary=f"Collected {len(ranked)} evidence chunks for {len(plan.tasks)} planned tasks.",
            data={"evidence": [asdict(item) for item in ranked]},
        )


class WriterAgent:
    name = "writer"

    def __init__(self, llm: LLMClient, tools: ToolRegistry) -> None:
        self.llm = llm
        self.tools = tools

    def write(self, objective: str, plan: Plan, research: AgentResult, output_name: str) -> AgentResult:
        evidence = research.data.get("evidence", [])
        report = self._compose_report(objective, plan, evidence)
        artifact_path = self.tools.call("write_artifact", {"path": output_name, "content": report})
        return AgentResult(
            agent=self.name,
            summary="Wrote markdown deliverable to " + artifact_path,
            data={"artifact_path": artifact_path, "report": report},
        )

    def _compose_report(self, objective: str, plan: Plan, evidence: List[Dict[str, object]]) -> str:
        task_lines = [
            f"- **{task.task_id} {task.title}** ({task.owner}): {task.goal}"
            for task in plan.tasks
        ]
        evidence_lines = []
        for index, item in enumerate(evidence, start=1):
            snippet = str(item["text"]).replace("\n", " ")
            if len(snippet) > 320:
                snippet = snippet[:317] + "..."
            evidence_lines.append(f"{index}. `{item['source']}` score={float(item['score']):.3f}: {snippet}")
        if not evidence_lines:
            evidence_lines = ["No external knowledge chunks matched; output is based on the objective and built-in workflow heuristics."]

        return "\n".join(
            [
                "# Agent Lab Run Report",
                "",
                "## Objective",
                objective,
                "",
                "## Execution Plan",
                *task_lines,
                "",
                "## Grounded Evidence",
                *evidence_lines,
                "",
                "## Proposed Agent Architecture",
                "- Planner converts a user goal into a dependency-aware task graph.",
                "- Researcher uses registered tools to retrieve local knowledge chunks with TF-IDF ranking.",
                "- Writer composes a structured markdown artifact and stores it in the run workspace.",
                "- Critic scores the artifact against grounding, completeness, risks, and interview readiness.",
                "- SQLite memory records every agent event, making the workflow observable and debuggable.",
                "",
                "## Engineering Trade-offs",
                "- The default mock model makes demos and tests deterministic.",
                "- The LLM interface can switch to OpenAI-compatible or Ollama endpoints without touching agent logic.",
                "- Tool calls are constrained to the run workspace to avoid accidental file writes outside the project.",
                "- The retriever is intentionally simple and dependency-free; production usage could replace it with vector embeddings.",
                "",
                "## Next Iteration",
                "- Add streaming UI for step-by-step traces.",
                "- Add richer evaluator rubrics and regression datasets.",
                "- Add optional embedding-based retrieval and model-specific function calling adapters.",
                "",
            ]
        )


class CriticAgent:
    name = "critic"

    def critique(self, report: str, evidence_count: int) -> Critique:
        strengths: List[str] = []
        risks: List[str] = []
        suggestions: List[str] = []
        score = 100

        required_sections = ["## Objective", "## Execution Plan", "## Grounded Evidence", "## Engineering Trade-offs"]
        missing = [section for section in required_sections if section not in report]
        if missing:
            score -= 12 * len(missing)
            risks.append("Missing report sections: " + ", ".join(missing))
        else:
            strengths.append("Report includes objective, plan, evidence, and trade-off sections.")

        if evidence_count == 0:
            score -= 18
            risks.append("No retrieved evidence was included, so grounding is weak.")
            suggestions.append("Add knowledge documents or connect an external search tool.")
        else:
            strengths.append(f"Report is grounded with {evidence_count} retrieved evidence chunks.")

        if "SQLite memory" not in report:
            score -= 8
            suggestions.append("Explain the observability and memory layer more explicitly.")
        if "mock model" in report.lower():
            strengths.append("Deterministic mock mode makes the project easy to demo during interviews.")

        if len(report) < 1000:
            score -= 10
            risks.append("Report is short for an interview portfolio artifact.")

        score = max(0, min(100, score))
        verdict = "interview-ready" if score >= 80 else "needs another iteration"
        if not suggestions:
            suggestions.append("Prepare a short live demo script and architecture diagram for interviews.")
        return Critique(score=score, verdict=verdict, strengths=strengths, risks=risks, suggestions=suggestions)
