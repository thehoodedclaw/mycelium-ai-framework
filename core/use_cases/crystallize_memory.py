"""
CrystallizeMemory — On-demand memory crystallisation.

While PropagateSignal handles automatic buffered crystallisation,
this use case allows explicit crystallisation of specific signals
or re-crystallisation of existing engrams.
"""

from __future__ import annotations

import logging

from core.entities.signal import Signal
from core.entities.engram import Engram
from core.lcm.crystallizer import Crystallizer
from core.lcm.consolidator import Consolidator

logger = logging.getLogger(__name__)


class CrystallizeMemory:
    """Use case: explicitly crystallise signals or consolidate engrams."""

    def __init__(self, crystallizer: Crystallizer, consolidator: Consolidator):
        self._crystallizer = crystallizer
        self._consolidator = consolidator

    async def crystallize_signals(self, signals: list[Signal]) -> Engram | None:
        """Crystallise a specific set of signals into an engram."""
        return await self._crystallizer.crystallize(signals)

    async def consolidate_all(self) -> list[Engram]:
        """Find and consolidate all eligible engram clusters."""
        clusters = await self._consolidator.find_consolidation_candidates()
        results = []
        for cluster in clusters:
            merged = await self._consolidator.consolidate_cluster(cluster)
            if merged:
                results.append(merged)
        logger.info(f"Consolidated {len(results)} clusters")
        return results
