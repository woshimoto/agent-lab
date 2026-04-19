from __future__ import annotations

import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Optional

from agent_lab.agents import CriticAgent, PlannerAgent, ResearcherAgent, WriterAgent
from agent_lab.llm import LLMClient, MockLLM
from agent_lab.memory import SQLiteMemory
from agent_lab.models import AgentEvent, RunResult
from agent_lab.retriever import TfidfRetriever
from agent_lab.tools import build_default_tools


class AgentLab:
    def __init__(
        self,
        *,
        knowledge_paths: Iterable[Path],
        workspace: Path,
        llm: Optional[LLMClient] = None,
        memory_path: Optional[Path] = None,
    ) -> None:
        self.workspace = workspace
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.llm = llm or MockLLM()
        self.retriever = TfidfRetriever.from_paths(knowledge_paths)
        self.tools = build_default_tools(self.retriever, self.workspace)
        self.memory = SQLiteMemory(memory_path or self.workspace / "agent_memory.sqlite")
        self.planner = PlannerAgent(self.llm)
        self.researcher = ResearcherAgent(self.tools)
        self.writer = WriterAgent(self.llm, self.tools)
        self.critic = CriticAgent()

    def run(self, objective: str, *, output_name: str = "report.md") -> RunResult:
        run_id = "run-" + uuid.uuid4().hex[:12]
        self.memory.start_run(run_id, objective)
        self._log(run_id, "orchestrator", "run_started", {"objective": objective, "llm": self.llm.name})

        plan = self.planner.plan(objective)
        self._log(run_id, "planner", "plan_created", {"tasks": [asdict(task) for task in plan.tasks]})

        research = self.researcher.research(objective, plan)
        self._log(run_id, "researcher", "research_completed", research.data)

        written = self.writer.write(objective, plan, research, output_name)
        report_path = Path(str(written.data["artifact_path"]))
        self.memory.save_artifact(run_id, report_path, "markdown-report")
        self._log(run_id, "writer", "artifact_written", {"path": str(report_path)})

        evidence_count = len(research.data.get("evidence", []))
        critique = self.critic.critique(str(written.data["report"]), evidence_count)
        self._log(run_id, "critic", "critique_completed", asdict(critique))
        self._log(run_id, "orchestrator", "run_completed", {"report_path": str(report_path), "score": critique.score})

        return RunResult(
            run_id=run_id,
            report_path=str(report_path),
            memory_path=str(self.memory.path),
            critique=critique,
        )

    def close(self) -> None:
        self.memory.close()

    def _log(self, run_id: str, agent: str, event_type: str, payload: dict) -> None:
        self.memory.log_event(AgentEvent(run_id=run_id, agent=agent, event_type=event_type, payload=payload))
