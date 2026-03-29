"""
EmbeddingProvider — Interface for converting text to vector embeddings.

Used by the QMD to embed Engram content for semantic search.

Implementations:
- SentenceTransformerEmbedder: Local, free, fast (all-MiniLM-L6-v2)
- OpenClawEmbedder: Uses OpenClaw's LLM for embedding
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Abstract interface for text → vector embedding."""

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Convert a single text to a vector embedding."""
        ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Convert multiple texts to embeddings in one call."""
        ...

    @abstractmethod
    def dimension(self) -> int:
        """Return the dimensionality of the embedding vectors."""
        ...
