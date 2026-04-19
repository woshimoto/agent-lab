from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List

from agent_lab.models import Evidence
from agent_lab.retriever import TfidfRetriever


ToolHandler = Callable[[Dict[str, object]], str]


@dataclass
class Tool:
    name: str
    description: str
    handler: ToolHandler


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def call(self, name: str, arguments: Dict[str, object]) -> str:
        if name not in self._tools:
            raise KeyError("Unknown tool: " + name)
        return self._tools[name].handler(arguments)

    def describe(self) -> List[Dict[str, str]]:
        return [{"name": tool.name, "description": tool.description} for tool in self._tools.values()]


def build_default_tools(retriever: TfidfRetriever, workspace: Path) -> ToolRegistry:
    registry = ToolRegistry()
    workspace.mkdir(parents=True, exist_ok=True)

    def search_knowledge(arguments: Dict[str, object]) -> str:
        query = str(arguments.get("query", ""))
        limit = int(arguments.get("limit", 5))
        results: List[Evidence] = retriever.search(query, limit=limit)
        if not results:
            return "No matching evidence found."
        lines = []
        for item in results:
            lines.append(f"source={item.source} score={item.score:.3f}\n{item.text}")
        return "\n\n---\n\n".join(lines)

    def write_artifact(arguments: Dict[str, object]) -> str:
        raw_path = str(arguments.get("path", "artifact.md"))
        content = str(arguments.get("content", ""))
        target = (workspace / raw_path).resolve()
        if workspace.resolve() not in target.parents and target != workspace.resolve():
            raise ValueError("Artifact path must stay inside workspace.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return str(target)

    def read_artifact(arguments: Dict[str, object]) -> str:
        raw_path = str(arguments.get("path", "artifact.md"))
        target = (workspace / raw_path).resolve()
        if not target.exists():
            return "Artifact does not exist: " + str(target)
        return target.read_text(encoding="utf-8")

    registry.register(Tool("search_knowledge", "Retrieve ranked chunks from the local knowledge base.", search_knowledge))
    registry.register(Tool("write_artifact", "Write a markdown artifact inside the run workspace.", write_artifact))
    registry.register(Tool("read_artifact", "Read a previously written run artifact.", read_artifact))
    return registry
