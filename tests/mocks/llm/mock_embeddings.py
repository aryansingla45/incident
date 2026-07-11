import hashlib

from incident.config import get_settings
from incident.infrastructure.embeddings.base import EmbeddingProvider


class MockEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dimension: int | None = None) -> None:
        self._dimension = dimension or get_settings().embedding_dimension

    def _embed_text(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode()).digest()
        values = []
        for i in range(self._dimension):
            values.append((digest[i % len(digest)] / 255.0) * 2 - 1)
        return values

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(t) for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._embed_text(text)
