from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_lab.llm import LLMError, build_llm
from agent_lab.memory import SQLiteMemory
from agent_lab.orchestrator import AgentLab


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-lab", description="Run a local-first multi-agent LLM workflow.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run planner/researcher/writer/critic agents.")
    run_parser.add_argument("objective", help="Goal for the agent workflow.")
    run_parser.add_argument("--knowledge", action="append", default=["examples/knowledge"], help="Knowledge file or directory. Can be repeated.")
    run_parser.add_argument("--workspace", default="runs/demo", help="Directory for run artifacts and SQLite memory.")
    run_parser.add_argument("--llm", default="mock", choices=["mock", "openai", "openai-compatible", "ollama"], help="LLM backend.")
    run_parser.add_argument("--output", default="report.md", help="Markdown artifact name inside the workspace.")
    run_parser.set_defaults(func=run_command)

    trace_parser = subparsers.add_parser("show-trace", help="Print stored events for a run.")
    trace_parser.add_argument("run_id", help="Run id printed by the run command.")
    trace_parser.add_argument("--db", default="runs/demo/agent_memory.sqlite", help="Path to SQLite memory database.")
    trace_parser.set_defaults(func=trace_command)
    return parser


def run_command(args: argparse.Namespace) -> int:
    try:
        llm = build_llm(args.llm)
    except (ValueError, LLMError) as exc:
        print("Failed to initialize LLM: " + str(exc), file=sys.stderr)
        return 2

    lab = AgentLab(
        knowledge_paths=[Path(item) for item in args.knowledge],
        workspace=Path(args.workspace),
        llm=llm,
    )
    try:
        result = lab.run(args.objective, output_name=args.output)
    finally:
        lab.close()

    print(json.dumps(
        {
            "run_id": result.run_id,
            "report_path": result.report_path,
            "memory_path": result.memory_path,
            "score": result.critique.score if result.critique else None,
            "verdict": result.critique.verdict if result.critique else None,
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


def trace_command(args: argparse.Namespace) -> int:
    memory = SQLiteMemory(Path(args.db))
    try:
        rows = list(memory.events(args.run_id))
    finally:
        memory.close()
    if not rows:
        print("No events found for run_id=" + args.run_id)
        return 1
    for agent, event_type, payload, created_at in rows:
        print(f"[{created_at}] {agent}.{event_type}")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
