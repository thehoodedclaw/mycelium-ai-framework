"""
Synapse — A weighted connection between two Engrams.

In the biological mycelium, hyphae connect nodes in the network.
In the colony mind, Synapses connect related memories.

Synapses are:
- Created automatically when the LCM detects related engrams
- Strengthened when both ends are accessed in the same context
- Decayed when unused
- Bidirectional (if A connects to B, B connects to A)
- Typed (causal, similarity, temporal, hierarchical)

The synapse network IS the colony's understanding of how knowledge relates.
Traversing synapses is how agents find connected knowledge during recall.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class SynapseType(str, Enum):
    """How two engrams relate."""

    CAUSAL = "causal"           # A caused or led to B
    SIMILAR = "similar"         # A and B are semantically close
    TEMPORAL = "temporal"       # A and B occurred near each other in time
    HIERARCHICAL = "hierarchical"  # A is a generalisation/specialisation of B
    CONTRADICTS = "contradicts"  # A and B conflict — important for avoiding mistakes
    SUPPORTS = "supports"       # A provides evidence for B
    DERIVED = "derived"         # B was crystallized from A (signal → engram chain)


@dataclass(slots=True)
class Synapse:
    """A weighted, typed edge between two Engrams."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    source_engram_id: str = ""
    target_engram_id: str = ""
    synapse_type: SynapseType = SynapseType.SIMILAR
    weight: float = 1.0
    access_count: int = 0
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    context: dict[str, Any] = field(default_factory=dict)

    def strengthen(self, amount: float = 0.1) -> None:
        """Strengthen this connection — both ends accessed together."""
        self.weight = min(10.0, self.weight + amount)
        self.access_count += 1
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def decay(self, amount: float = 0.01) -> None:
        """Weaken unused connections."""
        self.weight = max(0.0, self.weight - amount)
        self.updated_at = datetime.now(timezone.utc).isoformat()

    @property
    def is_alive(self) -> bool:
        return self.weight > 0.0

    def connects(self, engram_id: str) -> bool:
        """Does this synapse connect to the given engram?"""
        return engram_id in (self.source_engram_id, self.target_engram_id)

    def other_end(self, engram_id: str) -> str | None:
        """Given one end, return the other."""
        if engram_id == self.source_engram_id:
            return self.target_engram_id
        if engram_id == self.target_engram_id:
            return self.source_engram_id
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_engram_id": self.source_engram_id,
            "target_engram_id": self.target_engram_id,
            "synapse_type": self.synapse_type.value,
            "weight": self.weight,
            "access_count": self.access_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "context": self.context,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Synapse:
        return cls(
            id=data["id"],
            source_engram_id=data.get("source_engram_id", ""),
            target_engram_id=data.get("target_engram_id", ""),
            synapse_type=SynapseType(data.get("synapse_type", "similar")),
            weight=data.get("weight", 1.0),
            access_count=data.get("access_count", 0),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            context=data.get("context", {}),
        )
