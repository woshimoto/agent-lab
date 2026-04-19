from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent_lab.llm import MockLLM
from agent_lab.orchestrator import AgentLab


class OrchestratorTest(unittest.TestCase):
    def test_orchestrator_creates_report_and_trace(self) -> None:
        with TemporaryDirectory() as raw_dir:
            tmp_path = Path(raw_dir)
            knowledge = tmp_path / "knowledge"
            knowledge.mkdir()
            (knowledge / "notes.md").write_text(
                "Agent systems need planning, retrieval, tool use, memory, and evaluation.",
                encoding="utf-8",
            )
            workspace = tmp_path / "run"
            lab = AgentLab(knowledge_paths=[knowledge], workspace=workspace, llm=MockLLM())

            try:
                result = lab.run("Build an interview-ready LLM agent project.")
            finally:
                lab.close()

            report = Path(result.report_path)
            self.assertTrue(report.exists())
            self.assertIn("Proposed Agent Architecture", report.read_text(encoding="utf-8"))
            self.assertTrue(Path(result.memory_path).exists())
            self.assertIsNotNone(result.critique)
            self.assertGreaterEqual(result.critique.score, 80)


if __name__ == "__main__":
    unittest.main()
