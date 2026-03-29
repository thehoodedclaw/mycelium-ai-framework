"""
Signal — The atomic unit of colony communication.

A Signal is a raw, unprocessed observation from any agent in the colony.
It is the "nerve impulse" of the mycelium network — fast, transient, unfiltered.

Signals are:
- Emitted by any agent (Scout, Army Ant, Dynamic Ant, or external)
- Propagated instantly to all subscribed listeners via the Signal Bus
- Consumed by the LCM Crystallizer to produce durable Engrams
- Never stored long-term in raw form (they are crystallized or discarded)

This is the entry point for ALL information flowing into the colony mind.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class SignalType(str, Enum):
    """Classification of signal origin and intent."""

    DISCOVERY = "discovery"          # Agent found something new
    OBSERVATION = "observation"      # Agent noticed a pattern or fact
    RESULT = "result"                # Task completed — here's the outcome
    FAILURE = "failure"              # Something went wrong
    HYPOTHESIS = "hypothesis"        # Agent proposes an idea to test
    PROGRESS = "progress"            # Incremental update on ongoing work
    REQUEST = "request"              # Agent needs something from colony
    HEARTBEAT = "heartbeat"          # Agent is alive and working
    WARNING = "warning"              # Something may be going wrong
    INSIGHT = "insight"              # Higher-order inference from experience


@dataclass(frozen=True, slots=True)
class Signal:
    """
    An immutable nerve impulse from an agent to the colony.

    Frozen: once emitted, a signal cannot be altered.
    This guarantees that every listener sees the same data.
    """

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    signal_type: SignalType = SignalType.OBSERVATION
    source_agent_id: str = ""
    content: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = field(default_factory=tuple)
    confidence: float = 1.0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    parent_signal_id: str | None = None  # Chain of causation
    mission_id: str | None = None        # Which mission triggered this

    def derives_from(self, parent: Signal) -> Signal:
        """Create a new signal that is causally linked to this one."""
        return Signal(
            signal_type=self.signal_type,
            source_agent_id=self.source_agent_id,
            content=self.content,
            context=self.context,
            tags=self.tags,
            confidence=self.confidence,
            parent_signal_id=parent.id,
            mission_id=self.mission_id or parent.mission_id,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "signal_type": self.signal_type.value,
            "source_agent_id": self.source_agent_id,
            "content": self.content,
            "context": self.context,
            "tags": list(self.tags),
            "confidence": self.confidence,
            "timestamp": self.timestamp,
            "parent_signal_id": self.parent_signal_id,
            "mission_id": self.mission_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Signal:
        return cls(
            id=data["id"],
            signal_type=SignalType(data["signal_type"]),
            source_agent_id=data.get("source_agent_id", ""),
            content=data.get("content", ""),
            context=data.get("context", {}),
            tags=tuple(data.get("tags", ())),
            confidence=data.get("confidence", 1.0),
            timestamp=data.get("timestamp", ""),
            parent_signal_id=data.get("parent_signal_id"),
            mission_id=data.get("mission_id"),
        )
