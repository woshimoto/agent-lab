# Agent Lab

一个面向面试展示的本地优先多 Agent 项目：输入一个目标，系统会经过
Planner、Researcher、Writer、Critic 四个角色，完成任务规划、RAG 检索、
Markdown 产出、质量评估和 SQLite 执行轨迹记录。

项目默认使用 deterministic mock LLM，可以离线演示；也可以切换到
OpenAI-compatible 或 Ollama 接口接入真实大模型。

## Highlights

- Multi-agent workflow: Planner / Researcher / Writer / Critic
- Local RAG: dependency-free TF-IDF retriever over Markdown/text/code files
- Tool registry: search, read artifact, write artifact
- Memory and observability: every step is recorded in SQLite
- Evaluation loop: critic scores grounding, structure, risks, and demo readiness
- CLI first: easy to run in interviews and CI
- Standard-library-first implementation: minimal setup friction

## Architecture

```mermaid
flowchart LR
    U["User Objective"] --> O["Orchestrator"]
    O --> P["Planner Agent"]
    P --> R["Researcher Agent"]
    R --> T["Tool Registry"]
    T --> K["Local Knowledge Base"]
    R --> W["Writer Agent"]
    W --> A["Markdown Artifact"]
    A --> C["Critic Agent"]
    C --> O
    O --> M["SQLite Memory"]
    P --> M
    R --> M
    W --> M
    C --> M
```

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
agent-lab run "Build an interview-ready LLM agent project with RAG, tools, memory, and evaluation."
```

输出示例：

```json
{
  "run_id": "run-xxxxxxxxxxxx",
  "report_path": "runs/demo/report.md",
  "memory_path": "runs/demo/agent_memory.sqlite",
  "score": 100,
  "verdict": "interview-ready"
}
```

查看轨迹：

```bash
agent-lab show-trace run-xxxxxxxxxxxx --db runs/demo/agent_memory.sqlite
```

## LLM Backends

Mock mode is the default:

```bash
agent-lab run "Design an agent workflow."
```

OpenAI-compatible endpoint:

```bash
export OPENAI_API_KEY="..."
export OPENAI_MODEL="gpt-4o-mini"
agent-lab run "Design an agent workflow." --llm openai
```

Ollama:

```bash
export OLLAMA_MODEL="llama3.1"
agent-lab run "Design an agent workflow." --llm ollama
```

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

The tests use only Python's standard library.

## Repository Layout

```text
src/agent_lab/
  agents.py          # Planner, Researcher, Writer, Critic
  cli.py             # agent-lab CLI
  llm.py             # Mock, OpenAI-compatible, Ollama clients
  memory.py          # SQLite run/event/artifact store
  orchestrator.py    # End-to-end workflow coordinator
  retriever.py       # TF-IDF local retrieval
  tools.py           # Tool registry and safe workspace tools

examples/knowledge/ # Local RAG documents
docs/               # Technical flow and interview notes
tests/              # Unit and integration tests
```

## Why This Is Interview-Friendly

This project is intentionally small enough to explain in ten minutes, but has
real agent-system ingredients: planning, retrieval, tool use, persistence,
evaluation, deterministic tests, and model-provider abstraction. It gives you
clear places to discuss trade-offs, reliability, security boundaries, and how
you would evolve the prototype into production.
