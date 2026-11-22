"""Semantic cache: câu hỏi gần giống (cosine >= ngưỡng) trả lại báo cáo đã có."""
import numpy as np
from .llm import get_embeddings

THRESHOLD = 0.95


class SemanticCache:
    def __init__(self):
        self.keys: list[np.ndarray] = []
        self.values: list[str] = []

    async def _embed(self, text: str) -> np.ndarray:
        v = np.array(await get_embeddings().aembed_query(text))
        return v / (np.linalg.norm(v) or 1)

    async def lookup(self, question: str) -> str | None:
        if not self.keys:
            return None
        q = await self._embed(question)
        sims = np.stack(self.keys) @ q
        i = int(sims.argmax())
        return self.values[i] if sims[i] >= THRESHOLD else None

    async def store(self, question: str, report: str):
        self.keys.append(await self._embed(question))
        self.values.append(report)


semantic_cache = SemanticCache()
