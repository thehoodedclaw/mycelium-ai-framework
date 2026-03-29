"""
Spore — A compressed context package for agent bootstrapping.

When a new agent is spawned (Dynamic Ant, Scout, etc.), it doesn't start
from zero. The colony packages a Spore — a compressed snapshot of all
relevant colony knowledge for the agent's task type.

Think of it like a biological spore: it contains the DNA (patterns, lessons),
nutrients (relevant context), and growth instructions (anti-patterns to avoid)
needed to start a new organism quickly.

A Spore contains:
- Relevant lessons and patterns for the task domain
- Known failures and anti-patterns to avoid
- Active strategies the colony is pursuing
- Key engrams ranked by relevance to the task
- The meta-tag context for the domain
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class Spore:
    """A compressed knowledge package for bootstrapping a new agent."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    target_agent_id: str = ""
    target_role: str = ""
    target_task_summary: str = ""
    mission_id: str | None = None

    # Curated knowledge sections
    lessons: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    anti_patterns: list[str] = field(default_factory=list)  # Known failures to avoid
    strategies: list[str] = field(default_factory=list)
    relevant_engram_ids: list[str] = field(default_factory=list)
    domain_meta_tags: list[str] = field(default_factory=list)

    # Colony state snapshot
    active_agent_count: int = 0
    colony_confidence: float = 0.0  # How confident the colony is in this domain

    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def briefing(self) -> str:
        """Human-readable briefing for the agent's system prompt."""
        sections = []
        if self.lessons:
            sections.append("LESSONS FROM COLONY:\n" + "\n".join(f"- {l}" for l in self.lessons))
        if self.patterns:
            sections.append("KNOWN PATTERNS:\n" + "\n".join(f"- {p}" for p in self.patterns))
        if self.anti_patterns:
            sections.append(
                "AVOID THESE (known failures):\n"
                + "\n".join(f"- ⚠ {a}" for a in self.anti_patterns)
            )
        if self.strategies:
            sections.append(
                "ACTIVE STRATEGIES:\n" + "\n".join(f"- {s}" for s in self.strategies)
            )
        return "\n\n".join(sections) if sections else "No prior colony knowledge for this domain."

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "target_agent_id": self.target_agent_id,
            "target_role": self.target_role,
            "target_task_summary": self.target_task_summary,
            "mission_id": self.mission_id,
            "lessons": self.lessons,
            "patterns": self.patterns,
            "anti_patterns": self.anti_patterns,
            "strategies": self.strategies,
            "relevant_engram_ids": self.relevant_engram_ids,
            "domain_meta_tags": self.domain_meta_tags,
            "active_agent_count": self.active_agent_count,
            "colony_confidence": self.colony_confidence,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Spore:
        return cls(
            id=data["id"],
            target_agent_id=data.get("target_agent_id", ""),
            target_role=data.get("target_role", ""),
            target_task_summary=data.get("target_task_summary", ""),
            mission_id=data.get("mission_id"),
            lessons=data.get("lessons", []),
            patterns=data.get("patterns", []),
            anti_patterns=data.get("anti_patterns", []),
            strategies=data.get("strategies", []),
            relevant_engram_ids=data.get("relevant_engram_ids", []),
            domain_meta_tags=data.get("domain_meta_tags", []),
            active_agent_count=data.get("active_agent_count", 0),
            colony_confidence=data.get("colony_confidence", 0.0),
            created_at=data.get("created_at", ""),
        )
