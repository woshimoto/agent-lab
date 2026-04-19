from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent_lab.memory import SQLiteMemory
from agent_lab.models import AgentEvent


class MemoryTest(unittest.TestCase):
    def test_memory_persists_events(self) -> None:
        with TemporaryDirectory() as raw_dir:
            db_path = Path(raw_dir) / "memory.sqlite"
            memory = SQLiteMemory(db_path)
            memory.start_run("run-test", "demo objective")
            memory.log_event(AgentEvent(run_id="run-test", agent="planner", event_type="plan_created", payload={"tasks": 4}))
            memory.close()

            reopened = SQLiteMemory(db_path)
            events = list(reopened.events("run-test"))
            reopened.close()

            self.assertEqual(events[0][0], "planner")
            self.assertEqual(events[0][1], "plan_created")
            self.assertEqual(events[0][2]["tasks"], 4)


if __name__ == "__main__":
    unittest.main()
