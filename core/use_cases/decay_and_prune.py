"""
DecayAndPrune — Memory lifecycle management.

Periodically:
1. Decay all engrams that haven't been accessed recently
2. Prune dead engrams (confidence ≤ 0)
3. Prune dead synapses (weight ≤ 0)
4. Clean up orphaned vector entries
5. Consolidate dense clusters

This keeps the colony mind lean and fast.
"""

from __future__ import annotations

import logging
from typing import Any

from core.ports.memory_store import MemoryStore
from core.ports.vector_store import VectorStore
from core.lcm.consolidator import Consolidator

logger = logging.getLogger(__name__)


class DecayAndPrune:
    """Use case: memory lifecycle — decay, prune, consolidate."""

    def __init__(
        self,
        memory_store: MemoryStore,
        vector_store: VectorStore,
        consolidator: Consolidator,
        decay_amount: float = 0.005,
        prune_threshold: float = 0.05,
    ):
        self._memory_store = memory_store
        self._vector_store = vector_store
        self._consolidator = consolidator
        self._decay_amount = decay_amount
        self._prune_threshold = prune_threshold

    async def execute(self) -> dict[str, int]:
        """
        Run a full memory maintenance cycle.

        Returns stats: {decayed, pruned_engrams, pruned_synapses, consolidated}
        """
        stats = {"decayed": 0, "pruned_engrams": 0, "pruned_synapses": 0, "consolidated": 0}

        # 1. Decay
        all_engrams = await self._memory_store.find_engrams(limit=10000)
        for engram in all_engrams:
            if engram.access_count < 3 and engram.reinforce_count < 2:
                engram.decay(self._decay_amount)
                await self._memory_store.save_engram(engram)
                stats["decayed"] += 1

        # 2. Prune dead engrams
        for engram in all_engrams:
            if engram.confidence <= self._prune_threshold:
                await self._memory_store.delete_engram(engram.id)
                await self._vector_store.delete(engram.id)
                stats["pruned_engrams"] += 1

        # 3. Prune dead synapses
        for engram in all_engrams:
            if engram.confidence <= self._prune_threshold:
                continue
            synapses = await self._memory_store.get_synapses_for(engram.id)
            for synapse in synapses:
                if not synapse.is_alive:
                    await self._memory_store.delete_synapse(synapse.id)
                    stats["pruned_synapses"] += 1

        # 4. Consolidate
        clusters = await self._consolidator.find_consolidation_candidates()
        for cluster in clusters:
            merged = await self._consolidator.consolidate_cluster(cluster)
            if merged:
                stats["consolidated"] += 1

        logger.info(f"Memory maintenance: {stats}")
        return stats
