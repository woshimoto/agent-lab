from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from agent_lab.models import Message


class LLMError(RuntimeError):
    pass


class LLMClient:
    """Small LLM interface used by agents.

    The project is deliberately local-first: the mock client powers tests and demos,
    while HTTP clients can be enabled when a real model endpoint is available.
    """

    name = "base"

    def complete(self, messages: List[Message], *, json_mode: bool = False) -> str:
        raise NotImplementedError


class MockLLM(LLMClient):
    name = "mock"

    def complete(self, messages: List[Message], *, json_mode: bool = False) -> str:
        prompt = "\n".join(message.content for message in messages[-3:])
        if json_mode:
            return json.dumps(
                {
                    "tasks": [
                        {
                            "task_id": "T1",
                            "title": "Decompose the objective",
                            "goal": "Turn the user objective into executable research and writing steps.",
                            "owner": "planner",
                            "depends_on": [],
                        },
                        {
                            "task_id": "T2",
                            "title": "Retrieve grounded context",
                            "goal": "Search the knowledge base for architecture, risk, and implementation evidence.",
                            "owner": "researcher",
                            "depends_on": ["T1"],
                        },
                        {
                            "task_id": "T3",
                            "title": "Synthesize a deliverable",
                            "goal": "Create a concise report with design, implementation details, and trade-offs.",
                            "owner": "writer",
                            "depends_on": ["T2"],
                        },
                        {
                            "task_id": "T4",
                            "title": "Critique the deliverable",
                            "goal": "Evaluate completeness, grounding, risks, and interview readiness.",
                            "owner": "critic",
                            "depends_on": ["T3"],
                        },
                    ]
                },
                ensure_ascii=True,
            )
        return (
            "Mock synthesis: the agent should plan, retrieve grounded context, "
            "write an artifact, and critique the result. Prompt digest: "
            + prompt[:240]
        )


class OpenAICompatibleLLM(LLMClient):
    name = "openai-compatible"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 45,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        self.timeout = timeout
        if not self.api_key:
            raise LLMError("OPENAI_API_KEY is required for OpenAI-compatible mode.")

    def complete(self, messages: List[Message], *, json_mode: bool = False) -> str:
        payload: Dict[str, object] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": 0.2,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise LLMError("LLM request failed: " + str(exc)) from exc
        return data["choices"][0]["message"]["content"]


class OllamaLLM(LLMClient):
    name = "ollama"

    def __init__(self, model: Optional[str] = None, base_url: Optional[str] = None, timeout: int = 60) -> None:
        self.model = model or os.getenv("OLLAMA_MODEL") or "llama3.1"
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434").rstrip("/")
        self.timeout = timeout

    def complete(self, messages: List[Message], *, json_mode: bool = False) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "format": "json" if json_mode else "",
        }
        request = urllib.request.Request(
            self.base_url + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise LLMError("Ollama request failed: " + str(exc)) from exc
        return data["message"]["content"]


def build_llm(kind: str) -> LLMClient:
    normalized = kind.lower().strip()
    if normalized == "mock":
        return MockLLM()
    if normalized in {"openai", "openai-compatible"}:
        return OpenAICompatibleLLM()
    if normalized == "ollama":
        return OllamaLLM()
    raise ValueError("Unsupported LLM kind: " + kind)
