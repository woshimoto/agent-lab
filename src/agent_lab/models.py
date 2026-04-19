from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


def utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


@dataclass
class Message:
    role: str
    content: str


@dataclass
class Task:
    task_id: str
    title: str
    goal: str
    owner: str
    depends_on: List[str] = field(default_factory=list)


@dataclass
class Plan:
    objective: str
    tasks: List[Task]


@dataclass
class Evidence:
    source: str
    score: float
    text: str


@dataclass
class AgentEvent:
    run_id: str
    agent: str
    event_type: str
    payload: Dict[str, Any]
    created_at: str = field(default_factory=utc_now_iso)


@dataclass
class AgentResult:
    agent: str
    summary: str
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Critique:
    score: int
    verdict: str
    strengths: List[str]
    risks: List[str]
    suggestions: List[str]


@dataclass
class RunResult:
    run_id: str
    report_path: str
    memory_path: str
    critique: Optional[Critique]
