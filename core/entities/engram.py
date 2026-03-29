"""
Engram — A crystallized unit of colony memory.

Named after the neuroscience concept of a memory trace, an Engram is what
the Living Colony Mind (LCM) produces when it crystallizes raw Signals
into durable, searchable, reusable knowledge.

Engrams are:
- Produced by the LCM Crystallizer from one or more Signals
- Stored permanently in the Memory Store (SQLite/JSON)
- Embedded as vectors in the QMD (ChromaDB/FAISS) for semantic search
- Connected to other Engrams via Synapses (weighted links)
- Tagged with MetaTags that the Taxonomy Builder maintains
- Subject to reinforcement (strengthen on access) and decay (fade if unused)

An Engram is NOT a raw observation. It is distilled, generalised knowledge —
the colony's equivalent of a neuron's long-term potentiation.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class Engram:
    """A durable, distilled unit of colony memory."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    content: str = ""
    summary: str = ""  # LCM-produced concise version
    category: str = ""  # e.g. "pattern", "lesson", "failure", "opportunity"
    tags: list[str] = field(default_factory=list)
    meta_tags: list[str] = field(default_factory=list)  # Emergent taxonomy tags
    source_signal_ids: list[str] = field(default_factory=list)
    source_agent_ids: list[str] = field(default_factory=list)
    mission_id: str | None = None

    # Pheromone dynamics
    confidence: float = 1.0
    strength: float = 1.0  # Reinforcement counter (log-scaled)
    access_count: int = 0
    reinforce_count: int = 0
    last_accessed: str | None = None
    last_reinforced: str | None = None

    # Vector embedding (populated by QMD)
    embedding: list[float] | None = field(default=None, repr=False)

    # Metadata
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    context: dict[str, Any] = field(default_factory=dict)

    # Synapse references (ids of connected engrams)
    synapse_ids: list[str] = field(default_factory=list)

    @property
    def content_hash(self) -> str:
        """Deterministic hash for deduplication."""
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]

    def access(self) -> None:
        """Record an access — strengthens the memory trace."""
        self.access_count += 1
        self.last_accessed = datetime.now(timezone.utc).isoformat()
        self.reinforce(0.02)

    def reinforce(self, amount: float = 0.1) -> None:
        """Strengthen this engram — pheromone deposition."""
        self.confidence = min(1.0, self.confidence + amount)
        self.strength += amount
        self.reinforce_count += 1
        self.last_reinforced = datetime.now(timezone.utc).isoformat()
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def decay(self, amount: float = 0.005) -> None:
        """Natural decay — unused memory traces fade."""
        self.confidence = max(0.0, self.confidence - amount)
        self.updated_at = datetime.now(timezone.utc).isoformat()

    @property
    def is_alive(self) -> bool:
        """An engram with zero confidence is dead and can be pruned."""
        return self.confidence > 0.0

    def to_dict(self) -> dict[str, Any]:
        d = {
            "id": self.id,
            "content": self.content,
            "summary": self.summary,
            "category": self.category,
            "tags": self.tags,
            "meta_tags": self.meta_tags,
            "source_signal_ids": self.source_signal_ids,
            "source_agent_ids": self.source_agent_ids,
            "mission_id": self.mission_id,
            "confidence": self.confidence,
            "strength": self.strength,
            "access_count": self.access_count,
            "reinforce_count": self.reinforce_count,
            "last_accessed": self.last_accessed,
            "last_reinforced": self.last_reinforced,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "context": self.context,
            "synapse_ids": self.synapse_ids,
        }
        # Embedding stored separately in QMD — not serialized here
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Engram:
        return cls(
            id=data["id"],
            content=data.get("content", ""),
            summary=data.get("summary", ""),
            category=data.get("category", ""),
            tags=data.get("tags", []),
            meta_tags=data.get("meta_tags", []),
            source_signal_ids=data.get("source_signal_ids", []),
            source_agent_ids=data.get("source_agent_ids", []),
            mission_id=data.get("mission_id"),
            confidence=data.get("confidence", 1.0),
            strength=data.get("strength", 1.0),
            access_count=data.get("access_count", 0),
            reinforce_count=data.get("reinforce_count", 0),
            last_accessed=data.get("last_accessed"),
            last_reinforced=data.get("last_reinforced"),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            context=data.get("context", {}),
            synapse_ids=data.get("synapse_ids", []),
        )
