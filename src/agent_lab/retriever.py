from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from agent_lab.models import Evidence


TOKEN_RE = re.compile(r"[A-Za-z0-9_\-]+|[\u4e00-\u9fff]")


@dataclass
class DocumentChunk:
    source: str
    text: str
    tokens: Counter


def tokenize(text: str) -> List[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def chunk_text(text: str, *, max_chars: int = 900) -> List[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: List[str] = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) + 2 > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = paragraph if not current else current + "\n\n" + paragraph
    if current:
        chunks.append(current)
    return chunks


class TfidfRetriever:
    def __init__(self, chunks: Sequence[DocumentChunk]) -> None:
        self.chunks = list(chunks)
        self.document_frequency: Dict[str, int] = defaultdict(int)
        for chunk in self.chunks:
            for token in chunk.tokens:
                self.document_frequency[token] += 1
        self.total_docs = max(len(self.chunks), 1)

    @classmethod
    def from_paths(cls, paths: Iterable[Path]) -> "TfidfRetriever":
        chunks: List[DocumentChunk] = []
        for root in paths:
            if not root.exists():
                continue
            files = [root] if root.is_file() else sorted(root.rglob("*"))
            for file_path in files:
                if not file_path.is_file() or file_path.suffix.lower() not in {".md", ".txt", ".py", ".json", ".yaml", ".yml"}:
                    continue
                text = file_path.read_text(encoding="utf-8", errors="ignore")
                for index, chunk in enumerate(chunk_text(text)):
                    chunks.append(
                        DocumentChunk(
                            source=str(file_path) + f"#chunk-{index + 1}",
                            text=chunk,
                            tokens=Counter(tokenize(chunk)),
                        )
                    )
        return cls(chunks)

    def idf(self, token: str) -> float:
        return math.log((self.total_docs + 1) / (self.document_frequency.get(token, 0) + 1)) + 1

    def vectorize(self, tokens: Counter) -> Dict[str, float]:
        return {token: count * self.idf(token) for token, count in tokens.items()}

    @staticmethod
    def cosine(left: Dict[str, float], right: Dict[str, float]) -> float:
        if not left or not right:
            return 0.0
        dot = sum(weight * right.get(token, 0.0) for token, weight in left.items())
        left_norm = math.sqrt(sum(weight * weight for weight in left.values()))
        right_norm = math.sqrt(sum(weight * weight for weight in right.values()))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return dot / (left_norm * right_norm)

    def search(self, query: str, *, limit: int = 5) -> List[Evidence]:
        query_vector = self.vectorize(Counter(tokenize(query)))
        scored = []
        for chunk in self.chunks:
            score = self.cosine(query_vector, self.vectorize(chunk.tokens))
            if score > 0:
                scored.append(Evidence(source=chunk.source, score=score, text=chunk.text))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]
