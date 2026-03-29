"""
VectorStore — The QMD's storage backend.

Interface for storing and searching vector embeddings of Engrams.
This is what makes semantic similarity search possible —
agents don't need exact keywords, they search by MEANING.

Implementations:
- ChromaVectorStore: ChromaDB-backed, persistent, production-ready
- InMemoryVectorStore: For testing and small colonies
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class VectorSearchResult:
    """A single result from a vector similarity search."""

    engram_id: str
    score: float  # Similarity score (higher = more similar)
    metadata: dict[str, Any] | None = None


class VectorStore(ABC):
    """Abstract interface for vector embedding storage and search."""

    @abstractmethod
    async def upsert(
        self,
        engram_id: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Store or update an embedding for an engram."""
        ...

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filter_metadata: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        """
        Find the top_k most similar engrams to the query embedding.

        Args:
            query_embedding: The vector to search for.
            top_k: Number of results to return.
            filter_metadata: Optional metadata filters (e.g. category, tags).
        """
        ...

    @abstractmethod
    async def delete(self, engram_id: str) -> None:
        """Remove an embedding (e.g. when engram is pruned)."""
        ...

    @abstractmethod
    async def count(self) -> int:
        """Total number of stored embeddings."""
        ...
