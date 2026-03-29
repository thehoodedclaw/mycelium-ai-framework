"""
IndexManager — Manages the QMD vector index lifecycle.

Handles:
- Index creation and initialization
- Periodic re-indexing when engrams are updated/pruned
- Index health checks
- Statistics and diagnostics
"""

from __future__ import annotations

import logging
from typing import Any

from core.ports.vector_store import VectorStore
from core.ports.memory_store import MemoryStore
from core.ports.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)


class IndexManager:
    """Manages the vector index lifecycle."""

    def __init__(
        self,
        vector_store: VectorStore,
        memory_store: MemoryStore,
        embedder: EmbeddingProvider,
    ):
        self._vector_store = vector_store
        self._memory_store = memory_store
        self._embedder = embedder

    async def rebuild_index(self) -> int:
        """
        Full re-index of all engrams.

        Use when the embedding model changes or the index is corrupted.
        Returns the number of engrams indexed.
        """
        all_engrams = await self._memory_store.find_engrams(limit=10000)
        count = 0

        for engram in all_engrams:
            embedding = await self._embedder.embed(engram.content)
            await self._vector_store.upsert(
                engram_id=engram.id,
                embedding=embedding,
                metadata={"category": engram.category, "tags": engram.tags},
            )
            count += 1

        logger.info(f"Re-indexed {count} engrams")
        return count

    async def prune_orphans(self) -> int:
        """
        Remove vector entries whose engrams no longer exist.

        Returns count of orphans removed.
        """
        vector_count = await self._vector_store.count()
        engram_count = await self._memory_store.count_engrams()

        if vector_count <= engram_count:
            return 0

        # This requires a list/scan API on the vector store
        # which is implementation-specific. The adapter handles it.
        logger.info(
            f"Index has {vector_count} vectors for {engram_count} engrams — "
            "orphan pruning deferred to adapter implementation"
        )
        return 0

    async def get_stats(self) -> dict[str, Any]:
        """Return index health statistics."""
        vector_count = await self._vector_store.count()
        engram_count = await self._memory_store.count_engrams()
        return {
            "vector_count": vector_count,
            "engram_count": engram_count,
            "in_sync": vector_count == engram_count,
            "embedding_dimension": self._embedder.dimension(),
        }
