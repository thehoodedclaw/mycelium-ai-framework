"""
ObserveColony — Real-time colony state observation.

Produces a ColonyState snapshot that can be viewed at any time.
This is how you "see" the neural network — all agents, signals,
memories, meta-tags, and their relationships in real time.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.colony import ColonyState
from core.entities.meta_tag import MetaTag
from core.ports.agent_gateway import AgentGateway
from core.ports.memory_store import MemoryStore
from core.ports.vector_store import VectorStore

logger = logging.getLogger(__name__)


class ObserveColony:
    """Use case: produce a real-time snapshot of the colony."""

    def __init__(
        self,
        agent_gateway: AgentGateway,
        memory_store: MemoryStore,
        vector_store: VectorStore,
    ):
        self._gateway = agent_gateway
        self._memory_store = memory_store
        self._vector_store = vector_store

    async def snapshot(self) -> ColonyState:
        """Produce a full colony state snapshot."""
        agents = await self._gateway.list_active_agents()
        engram_count = await self._memory_store.count_engrams()
        vector_count = await self._vector_store.count()
        meta_tags = await self._memory_store.get_all_meta_tags()

        # Compute average confidence
        engrams = await self._memory_store.find_engrams(limit=1000)
        avg_conf = (
            sum(e.confidence for e in engrams) / len(engrams) if engrams else 0.0
        )

        return ColonyState(
            agents=agents,
            active_missions=sum(1 for a in agents if a.mission_id),
            total_engrams=engram_count,
            total_synapses=0,  # TODO: count synapses
            total_meta_tags=len(meta_tags),
            average_confidence=avg_conf,
        )

    async def get_network_graph(self) -> dict[str, Any]:
        """
        Produce a graph representation of the colony mind.

        Returns nodes (engrams) and edges (synapses) suitable
        for visualization (e.g. D3.js force-directed graph).
        """
        engrams = await self._memory_store.find_engrams(limit=200)
        nodes = []
        edges = []

        for engram in engrams:
            nodes.append({
                "id": engram.id,
                "label": engram.summary or engram.content[:40],
                "category": engram.category,
                "confidence": engram.confidence,
                "strength": engram.strength,
                "tags": engram.tags,
                "meta_tags": engram.meta_tags,
            })

            synapses = await self._memory_store.get_synapses_for(engram.id)
            for synapse in synapses:
                edges.append({
                    "id": synapse.id,
                    "source": synapse.source_engram_id,
                    "target": synapse.target_engram_id,
                    "type": synapse.synapse_type.value,
                    "weight": synapse.weight,
                })

        return {"nodes": nodes, "edges": edges}

    async def get_taxonomy_tree(self) -> list[dict[str, Any]]:
        """Return the meta-tag taxonomy for visualization."""
        meta_tags = await self._memory_store.get_all_meta_tags()
        return [mt.to_dict() for mt in meta_tags]
