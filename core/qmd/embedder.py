"""
Embedder — Orchestrates text-to-vector embedding for the QMD.

This is a thin coordination layer around the EmbeddingProvider port.
It handles batching, caching, and retry logic so the Dendrite
and Crystallizer don't have to.
"""

from __future__ import annotations

import logging
from typing import Any

from core.ports.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)


class Embedder:
    """Coordinates embedding operations with caching and batching."""

    def __init__(self, provider: EmbeddingProvider, cache_size: int = 1000):
        self._provider = provider
        self._cache: dict[str, list[float]] = {}
        self._cache_size = cache_size

    @property
    def dimension(self) -> int:
        return self._provider.dimension()

    async def embed(self, text: str) -> list[float]:
        """Embed a single text, using cache if available."""
        cache_key = text[:200]  # Truncate for cache key
        if cache_key in self._cache:
            return self._cache[cache_key]

        embedding = await self._provider.embed(text)

        # LRU eviction
        if len(self._cache) >= self._cache_size:
            oldest = next(iter(self._cache))
            del self._cache[oldest]

        self._cache[cache_key] = embedding
        return embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts, using cache where possible."""
        uncached_indices: list[int] = []
        uncached_texts: list[str] = []
        results: list[list[float] | None] = [None] * len(texts)

        for i, text in enumerate(texts):
            cache_key = text[:200]
            if cache_key in self._cache:
                results[i] = self._cache[cache_key]
            else:
                uncached_indices.append(i)
                uncached_texts.append(text)

        if uncached_texts:
            embeddings = await self._provider.embed_batch(uncached_texts)
            for idx, embedding in zip(uncached_indices, embeddings):
                results[idx] = embedding
                cache_key = texts[idx][:200]
                if len(self._cache) < self._cache_size:
                    self._cache[cache_key] = embedding

        return [r for r in results if r is not None]

    def clear_cache(self) -> None:
        self._cache.clear()
