from pathlib import Path
import unittest

from agent_lab.retriever import TfidfRetriever


class RetrieverTest(unittest.TestCase):
    def test_retriever_ranks_relevant_chunk(self) -> None:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as raw_dir:
            knowledge = Path(raw_dir) / "knowledge.md"
            knowledge.write_text(
                "Planner agents decompose goals into tasks.\n\n"
                "Vector databases store embeddings for semantic retrieval.",
                encoding="utf-8",
            )
            retriever = TfidfRetriever.from_paths([knowledge])

            results = retriever.search("planner task decomposition", limit=1)

            self.assertEqual(len(results), 1)
            self.assertIn("Planner agents", results[0].text)


if __name__ == "__main__":
    unittest.main()
