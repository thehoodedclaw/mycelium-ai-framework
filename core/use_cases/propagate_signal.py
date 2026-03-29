"""
PropagateSignal — Instant colony-wide signal broadcast.

When ANY agent emits a signal:
1. Publish it on the SignalBus (instant delivery to all subscribers)
2. Buffer it for crystallisation by the LCM
3. Update tag observation statistics
4. Check if the signal triggers any immediate reactions

This is the WRITE path into the colony mind.
The signal bus makes it instant. The LCM crystallisation makes it permanent.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.signal import Signal, SignalType
from core.lcm.crystallizer import Crystallizer
from core.lcm.taxonomy_builder import TaxonomyBuilder
from core.ports.signal_bus import SignalBus

logger = logging.getLogger(__name__)


class PropagateSignal:
    """Use case: broadcast a signal and buffer for crystallisation."""

    def __init__(
        self,
        signal_bus: SignalBus,
        crystallizer: Crystallizer,
        taxonomy_builder: TaxonomyBuilder,
        crystallize_buffer_size: int = 5,
        crystallize_on_types: frozenset[SignalType] | None = None,
    ):
        self._signal_bus = signal_bus
        self._crystallizer = crystallizer
        self._taxonomy_builder = taxonomy_builder
        self._buffer: list[Signal] = []
        self._buffer_size = crystallize_buffer_size
        self._crystallize_immediately = crystallize_on_types or frozenset({
            SignalType.FAILURE,
            SignalType.INSIGHT,
            SignalType.DISCOVERY,
        })

    async def execute(self, signal: Signal) -> None:
        """
        Propagate a signal through the colony.

        1. Broadcast instantly via signal bus
        2. Observe tags for taxonomy
        3. Buffer or immediately crystallise
        """
        # 1. Instant broadcast
        await self._signal_bus.publish(signal)
        logger.debug(f"Signal propagated: [{signal.signal_type.value}] {signal.content[:60]}")

        # 2. Update tag observations
        if signal.tags:
            await self._taxonomy_builder.observe_tags(list(signal.tags))

        # 3. Decide: immediate crystallisation or buffer
        if signal.signal_type in self._crystallize_immediately:
            await self._crystallizer.crystallize([signal])
        else:
            self._buffer.append(signal)
            if len(self._buffer) >= self._buffer_size:
                await self._flush_buffer()

    async def _flush_buffer(self) -> None:
        """Crystallise buffered signals and clear the buffer."""
        if not self._buffer:
            return

        # Group by mission for better crystallisation
        by_mission: dict[str | None, list[Signal]] = {}
        for s in self._buffer:
            key = s.mission_id
            by_mission.setdefault(key, []).append(s)

        for mission_id, signals in by_mission.items():
            await self._crystallizer.crystallize(signals)

        self._buffer.clear()

    async def flush(self) -> None:
        """Force-flush any remaining buffered signals."""
        await self._flush_buffer()
