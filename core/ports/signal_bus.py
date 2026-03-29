"""
SignalBus — The colony's nervous system.

Interface for instant publish/subscribe signal propagation.
When any agent emits a Signal, every subscriber hears it immediately.

Implementations:
- LocalSignalBus: In-process, for single-machine colonies
- RedisSignalBus: Distributed, for multi-machine colonies
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from core.entities.signal import Signal

# Callback type: receives a Signal, returns nothing
SignalHandler = Callable[[Signal], None]


class SignalBus(ABC):
    """Abstract interface for colony-wide signal propagation."""

    @abstractmethod
    async def publish(self, signal: Signal) -> None:
        """Publish a signal to ALL subscribers. Must be non-blocking."""
        ...

    @abstractmethod
    async def subscribe(self, handler: SignalHandler, filter_types: list[str] | None = None) -> str:
        """
        Subscribe to signals. Returns a subscription ID.

        Args:
            handler: Callback invoked for each matching signal.
            filter_types: If provided, only signals of these types are delivered.
                          If None, ALL signals are delivered.
        """
        ...

    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> None:
        """Remove a subscription."""
        ...

    @abstractmethod
    async def replay(self, since_timestamp: str, limit: int = 100) -> list[Signal]:
        """
        Replay recent signals since a timestamp.
        Used when an agent connects late and needs to catch up.
        """
        ...
