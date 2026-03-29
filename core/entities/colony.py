"""
Colony — The collective state of all agents and their shared mind.

ColonyState is a read-only snapshot of the entire network at a point in time.
AgentHandle is a lightweight reference to a running agent in the colony.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    SPAWNING = "spawning"
    ACTIVE = "active"
    IDLE = "idle"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"


@dataclass(slots=True)
class AgentHandle:
    """Lightweight reference to a live agent in the colony."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    role: str = ""
    model: str = ""
    status: AgentStatus = AgentStatus.SPAWNING
    mission_id: str | None = None
    task_summary: str = ""
    spawned_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    last_heartbeat: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    signals_emitted: int = 0
    parent_agent_id: str | None = None  # e.g. Army Ant that spawned this Dynamic Ant

    def heartbeat(self) -> None:
        self.last_heartbeat = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "model": self.model,
            "status": self.status.value,
            "mission_id": self.mission_id,
            "task_summary": self.task_summary,
            "spawned_at": self.spawned_at,
            "last_heartbeat": self.last_heartbeat,
            "signals_emitted": self.signals_emitted,
            "parent_agent_id": self.parent_agent_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentHandle:
        return cls(
            id=data["id"],
            role=data.get("role", ""),
            model=data.get("model", ""),
            status=AgentStatus(data.get("status", "spawning")),
            mission_id=data.get("mission_id"),
            task_summary=data.get("task_summary", ""),
            spawned_at=data.get("spawned_at", ""),
            last_heartbeat=data.get("last_heartbeat", ""),
            signals_emitted=data.get("signals_emitted", 0),
            parent_agent_id=data.get("parent_agent_id"),
        )


@dataclass(slots=True)
class ColonyState:
    """Read-only snapshot of the entire colony at a moment in time."""

    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    agents: list[AgentHandle] = field(default_factory=list)
    active_missions: int = 0
    total_engrams: int = 0
    total_synapses: int = 0
    total_meta_tags: int = 0
    signals_per_minute: float = 0.0
    average_confidence: float = 0.0
    colony_uptime_seconds: float = 0.0

    @property
    def active_agents(self) -> list[AgentHandle]:
        return [a for a in self.agents if a.status == AgentStatus.ACTIVE]

    @property
    def agent_count(self) -> int:
        return len(self.agents)

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "agents": [a.to_dict() for a in self.agents],
            "active_missions": self.active_missions,
            "total_engrams": self.total_engrams,
            "total_synapses": self.total_synapses,
            "total_meta_tags": self.total_meta_tags,
            "signals_per_minute": self.signals_per_minute,
            "average_confidence": self.average_confidence,
            "colony_uptime_seconds": self.colony_uptime_seconds,
        }
