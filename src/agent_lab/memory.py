from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, Tuple

from agent_lab.models import AgentEvent, utc_now_iso


class SQLiteMemory:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(path))
        self.connection.row_factory = sqlite3.Row
        self.initialize()

    def initialize(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                objective TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                agent TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                path TEXT NOT NULL,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        self.connection.commit()

    def start_run(self, run_id: str, objective: str) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO runs(run_id, objective, created_at) VALUES (?, ?, ?)",
            (run_id, objective, utc_now_iso()),
        )
        self.connection.commit()

    def log_event(self, event: AgentEvent) -> None:
        self.connection.execute(
            """
            INSERT INTO events(run_id, agent, event_type, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event.run_id, event.agent, event.event_type, json.dumps(event.payload, ensure_ascii=False), event.created_at),
        )
        self.connection.commit()

    def save_artifact(self, run_id: str, path: Path, kind: str) -> None:
        self.connection.execute(
            "INSERT INTO artifacts(run_id, path, kind, created_at) VALUES (?, ?, ?, ?)",
            (run_id, str(path), kind, utc_now_iso()),
        )
        self.connection.commit()

    def events(self, run_id: str) -> Iterable[Tuple[str, str, Dict[str, Any], str]]:
        cursor = self.connection.execute(
            """
            SELECT agent, event_type, payload_json, created_at
            FROM events
            WHERE run_id = ?
            ORDER BY id
            """,
            (run_id,),
        )
        for row in cursor:
            yield row["agent"], row["event_type"], json.loads(row["payload_json"]), row["created_at"]

    def close(self) -> None:
        self.connection.close()
