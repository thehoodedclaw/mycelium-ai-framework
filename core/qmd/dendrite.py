"""
Dendrite — The QMD's semantic search engine.

Named after the branching projections of neurons that receive signals,
the Dendrite is how the colony mind reaches into its knowledge base
and retrieves relevant memories by MEANING, not by keyword.

The Dendrite:
1. Takes a natural language query
2. Embeds it into a vector
3. Searches the VectorStore for similar engrams
4. Scores results using the RelevanceScorer
5. Returns ranked, enriched results

This is the primary READ interface for colony memory.
Agents don't need to know exact tags — they describe what they need
and the Dendrite finds the best matches.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from core.entities.engram import Engram
from core.lcm.relevance_scorer import RelevanceScorer
from core.ports.embedding_provider import EmbeddingProvider
from core.ports.memory_store import MemoryStore
from core.ports.vector_store import VectorStore

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class DendriteResult:
    """A single memory retrieval result with full context."""

    engram: Engram
    relevance_score: float
    vector_similarity: float
    related_engram_ids: list[str] = field(default_factory=list)


class Dendrite:
    """Semantic memory search engine — the colony's recall mechanism."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        vector_store: VectorStore,
        memory_store: MemoryStore,
        scorer: RelevanceScorer | None = None,
    ):
        self._embedder = embedder
        self._vector_store = vector_store
        self._memory_store = memory_store
        self._scorer = scorer or RelevanceScorer()

    async def query(
        self,
        query_text: str,
        top_k: int = 10,
        min_relevance: float = 0.1,
        category: str | None = None,
        tags: list[str] | None = None,
    ) -> list[DendriteResult]:
        """
        Search colony memory by semantic meaning.

        Args:
            query_text: Natural language description of what to find.
            top_k: Maximum results to return.
            min_relevance: Minimum composite relevance score.
            category: Filter by engram category.
            tags: Boost results matching these tags.
        """
        # Embed the query
        query_embedding = await self._embedder.embed(query_text)

        # Search vector store
        filter_metadata = {}
        if category:
            filter_metadata["category"] = category

        vector_results = await self._vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k * 2,  # Oversample for post-filtering
            filter_metadata=filter_metadata if filter_metadata else None,
        )

        # Enrich with full engrams and score
        results: list[DendriteResult] = []
        for vr in vector_results:
            engram = await self._memory_store.get_engram(vr.engram_id)
            if engram is None:
                continue

            score = self._scorer.score(
                engram=engram,
                vector_similarity=vr.score,
                query_tags=tags,
            )

            if score >= min_relevance:
                # Mark as accessed (strengthens the memory)
                engram.access()
                await self._memory_store.save_engram(engram)

                # Get connected engram IDs via synapses
                synapses = await self._memory_store.get_synapses_for(engram.id)
                related = [s.other_end(engram.id) for s in synapses]

                results.append(
                    DendriteResult(
                        engram=engram,
                        relevance_score=score,
                        vector_similarity=vr.score,
                        related_engram_ids=[r for r in related if r],
                    )
                )

        # Sort by composite relevance
        results.sort(key=lambda r: r.relevance_score, reverse=True)
        return results[:top_k]

    async def query_for_spore(
        self,
        task_description: str,
        role: str,
        max_items: int = 20,
    ) -> dict[str, list[Engram]]:
        """
        Specialised query for building a Spore (agent bootstrapping).

        Returns engrams grouped by type: lessons, patterns, failures, strategies.
        """
        # Search with task context
        query = f"Task: {task_description}. Role: {role}."
        results = await self.query(query_text=query, top_k=max_items * 2)

        grouped: dict[str, list[Engram]] = {
            "lesson": [],
            "pattern": [],
            "failure": [],
            "strategy": [],
            "other": [],
        }

        for r in results:
            cat = r.engram.category
            if cat in grouped:
                grouped[cat].append(r.engram)
            else:
                grouped["other"].append(r.engram)

        # Trim each group
        for key in grouped:
            grouped[key] = grouped[key][:max_items // 4]

        return grouped
