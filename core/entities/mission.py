"""
Mission — An abstract goal that the Mycelium pursues.

Missions are NOT tasks. They are directions. "Generate revenue."
"Build a landing page." "Improve test coverage." The Mycelium
reasons about HOW to achieve them, generates hypotheses,
and delegates exploration/execution to the colony.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class MissionPhase(str, Enum):
    RECEIVED = "received"        # Just arrived — not yet reasoned about
    REASONING = "reasoning"      # Mycelium is thinking about approach
    EXPLORING = "exploring"      # Scout is investigating hypotheses
    PLANNING = "planning"        # Army Ant is building a team
    EXECUTING = "executing"      # Dynamic Ants are working
    REVIEWING = "reviewing"      # Results being evaluated
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


@dataclass(slots=True)
class Hypothesis:
    """A testable idea about how to achieve a mission."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    description: str = ""
    reasoning: str = ""
    source: str = ""  # "memory_pattern", "memory_failure", "exploration", etc.
    status: str = "untested"  # untested, testing, confirmed, rejected
    confidence: float = 0.0
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "reasoning": self.reasoning,
            "source": self.source,
            "status": self.status,
            "confidence": self.confidence,
            "created_at": self.created_at,
        }


@dataclass(slots=True)
class Mission:
    """An abstract goal the colony pursues."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    description: str = ""
    context: str = ""  # User-provided framing without prescribing action
    priority: float = 1.0
    phase: MissionPhase = MissionPhase.RECEIVED
    confidence: float = 0.0

    hypotheses: list[Hypothesis] = field(default_factory=list)
    assigned_agent_ids: list[str] = field(default_factory=list)
    signal_ids: list[str] = field(default_factory=list)  # All signals related to this mission
    learnings: list[str] = field(default_factory=list)

    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def add_hypothesis(self, description: str, reasoning: str, source: str = "") -> Hypothesis:
        h = Hypothesis(description=description, reasoning=reasoning, source=source)
        self.hypotheses.append(h)
        self.updated_at = datetime.now(timezone.utc).isoformat()
        return h

    def record_learning(self, learning: str) -> None:
        self.learnings.append(learning)
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def advance_phase(self, new_phase: MissionPhase) -> None:
        self.phase = new_phase
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def update_confidence(self) -> None:
        """Recalculate confidence from hypothesis outcomes."""
        confirmed = [h for h in self.hypotheses if h.status == "confirmed"]
        if self.hypotheses:
            self.confidence = len(confirmed) / len(self.hypotheses)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "context": self.context,
            "priority": self.priority,
            "phase": self.phase.value,
            "confidence": self.confidence,
            "hypotheses": [h.to_dict() for h in self.hypotheses],
            "assigned_agent_ids": self.assigned_agent_ids,
            "signal_ids": self.signal_ids,
            "learnings": self.learnings,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Mission:
        m = cls(
            id=data["id"],
            description=data.get("description", ""),
            context=data.get("context", ""),
            priority=data.get("priority", 1.0),
            phase=MissionPhase(data.get("phase", "received")),
            confidence=data.get("confidence", 0.0),
            assigned_agent_ids=data.get("assigned_agent_ids", []),
            signal_ids=data.get("signal_ids", []),
            learnings=data.get("learnings", []),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )
        m.hypotheses = [
            Hypothesis(**h) for h in data.get("hypotheses", [])
        ]
        return m
