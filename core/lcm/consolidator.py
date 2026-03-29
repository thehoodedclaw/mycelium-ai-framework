"""
Consolidator — Merges and compresses related Engrams over time.

As the colony accumulates knowledge, many engrams may cover overlapping
ground. The Consolidator periodically:

1. Finds clusters of highly-connected engrams (via synapse weight)
2. Merges them into a single, stronger engram
3. Preserves the strongest insights, discards redundancy
4. Updates synapses and meta-tags accordingly

This is how the colony keeps its memory lean and fast —
LCM's "garbage collection" for knowledge.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.engram import Engram
from core.entities.synapse import Synapse, SynapseType
from core.ports.llm_provider import LLMProvider
from core.ports.memory_store import MemoryStore
from core.ports.vector_store import VectorStore
from core.ports.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)

CONSOLIDATE_SYSTEM_PROMPT = """You are the Living Colony Mind's memory optimiser.
Given a cluster of related memory entries, merge them into a single concise entry.

Produce a JSON object:
{
  "content": "Merged knowledge in 1-4 sentences. Keep all unique insights. Remove redundancy.",
  "summary": "One-line summary (max 80 chars).",
  "category": "Most appropriate category for the merged knowledge.",
  "tags": ["union", "of", "all", "relevant", "tags"],
  "confidence": 0.0 to 1.0 (weighted by source confidence)
}

Rules:
- PRESERVE all unique, actionable knowledge from every source.
- REMOVE redundant repetition.
- The merged entry should be BETTER than any individual source.
- Output valid JSON only."""


class Consolidator:
    """Merges overlapping Engrams to keep colony memory lean."""

    def __init__(
        self,
        llm: LLMProvider,
        memory_store: MemoryStore,
        vector_store: VectorStore,
        embedder: EmbeddingProvider,
        merge_threshold: float = 0.90,
    ):
        self._llm = llm
        self._memory_store = memory_store
        self._vector_store = vector_store
        self._embedder = embedder
        self._merge_threshold = merge_threshold

    async def consolidate_cluster(self, engrams: list[Engram]) -> Engram | None:
        """
        Merge a cluster of related engrams into one.

        Returns the merged engram, or None if cluster is too small.
        """
        if len(engrams) < 2:
            return None

        # Format for LLM
        cluster_text = "\n---\n".join(
            f"[{e.category}] (confidence: {e.confidence:.2f}, accessed: {e.access_count}x)\n{e.content}"
            for e in engrams
        )

        try:
            result = await self._llm.complete_json(
                system_prompt=CONSOLIDATE_SYSTEM_PROMPT,
                user_message=cluster_text,
            )
        except Exception:
            logger.exception("Consolidation LLM call failed")
            return None

        # Build merged engram
        all_signal_ids = []
        all_agent_ids = []
        all_synapse_ids = []
        max_strength = 0.0
        total_access = 0

        for e in engrams:
            all_signal_ids.extend(e.source_signal_ids)
            all_agent_ids.extend(e.source_agent_ids)
            all_synapse_ids.extend(e.synapse_ids)
            max_strength = max(max_strength, e.strength)
            total_access += e.access_count

        merged = Engram(
            content=result.get("content", ""),
            summary=result.get("summary", ""),
            category=result.get("category", engrams[0].category),
            tags=result.get("tags", []),
            confidence=result.get("confidence", 0.8),
            source_signal_ids=list(set(all_signal_ids)),
            source_agent_ids=list(set(all_agent_ids)),
            strength=max_strength + 0.5,  # Consolidated knowledge is stronger
            access_count=total_access,
        )

        # Embed and store
        embedding = await self._embedder.embed(merged.content)
        merged.embedding = embedding

        await self._memory_store.save_engram(merged)
        await self._vector_store.upsert(
            engram_id=merged.id,
            embedding=embedding,
            metadata={"category": merged.category, "tags": merged.tags},
        )

        # Remove old engrams
        for e in engrams:
            await self._memory_store.delete_engram(e.id)
            await self._vector_store.delete(e.id)

        # Re-point synapses from old engrams to merged
        # (handled by the orchestrating use case)

        logger.info(
            f"Consolidated {len(engrams)} engrams → {merged.id}: {merged.summary}"
        )
        return merged

    async def find_consolidation_candidates(
        self, min_cluster_size: int = 3
    ) -> list[list[Engram]]:
        """
        Find clusters of engrams that should be consolidated.

        Uses synapse weights to identify tightly-connected groups.
        """
        all_engrams = await self._memory_store.find_engrams(limit=500)
        if len(all_engrams) < min_cluster_size:
            return []

        # Build adjacency from synapses
        adjacency: dict[str, set[str]] = {e.id: set() for e in all_engrams}
        for e in all_engrams:
            synapses = await self._memory_store.get_synapses_for(e.id)
            for s in synapses:
                if s.weight >= self._merge_threshold:
                    other = s.other_end(e.id)
                    if other and other in adjacency:
                        adjacency[e.id].add(other)
                        adjacency[other].add(e.id)

        # Simple connected-component clustering
        visited: set[str] = set()
        clusters: list[list[Engram]] = []
        engram_map = {e.id: e for e in all_engrams}

        for eid in adjacency:
            if eid in visited:
                continue
            cluster_ids: list[str] = []
            stack = [eid]
            while stack:
                current = stack.pop()
                if current in visited:
                    continue
                visited.add(current)
                cluster_ids.append(current)
                stack.extend(adjacency[current] - visited)

            if len(cluster_ids) >= min_cluster_size:
                cluster = [engram_map[cid] for cid in cluster_ids if cid in engram_map]
                clusters.append(cluster)

        return clusters
