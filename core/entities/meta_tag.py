"""
MetaTag — Emergent taxonomy nodes that self-organise over time.

The meta-tag system is one of the novel contributions of this framework.
Instead of a pre-defined taxonomy, tags EMERGE from agent activity:

1. Agents emit Signals with raw, ad-hoc tags ("python", "api-error", "timeout")
2. The LCM Taxonomy Builder observes tag co-occurrence patterns
3. Tags that frequently appear together get grouped under a MetaTag
4. MetaTags form a DAG (directed acyclic graph) — not a rigid tree
5. The taxonomy evolves: new tags appear, rare tags merge, dead tags prune

This means the colony's organisational structure mirrors its ACTUAL experience,
not someone's preconceived idea of what categories should exist.

Example emergence:
  Raw tags: "python", "import-error", "dependency", "pip"
  → MetaTag: "python-dependency-management" (auto-generated)
  → Parent MetaTag: "dependency-management" (generalised)
  → Parent MetaTag: "development-tooling" (further generalised)
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class TagNode:
    """
    A single node in the emergent taxonomy graph.

    Tracks co-occurrence statistics so the Taxonomy Builder
    can decide when to merge, split, or promote tags.
    """

    tag: str
    occurrence_count: int = 0
    co_occurrences: dict[str, int] = field(default_factory=dict)
    first_seen: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    last_seen: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def observe(self, co_tags: list[str] | None = None) -> None:
        """Record that this tag was seen, optionally with co-occurring tags."""
        self.occurrence_count += 1
        self.last_seen = datetime.now(timezone.utc).isoformat()
        for t in co_tags or []:
            if t != self.tag:
                self.co_occurrences[t] = self.co_occurrences.get(t, 0) + 1

    def top_co_occurrences(self, n: int = 5) -> list[tuple[str, int]]:
        """Most frequently co-occurring tags."""
        return sorted(
            self.co_occurrences.items(), key=lambda x: x[1], reverse=True
        )[:n]

    def to_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "occurrence_count": self.occurrence_count,
            "co_occurrences": self.co_occurrences,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TagNode:
        node = cls(tag=data["tag"])
        node.occurrence_count = data.get("occurrence_count", 0)
        node.co_occurrences = data.get("co_occurrences", {})
        node.first_seen = data.get("first_seen", "")
        node.last_seen = data.get("last_seen", "")
        return node


@dataclass(slots=True)
class MetaTag:
    """
    An emergent grouping of related tags.

    MetaTags form a DAG — a tag can belong to multiple parents.
    The structure mirrors how the colony actually organises its knowledge.
    """

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = ""  # Auto-generated descriptive name
    member_tags: list[str] = field(default_factory=list)
    parent_ids: list[str] = field(default_factory=list)
    child_ids: list[str] = field(default_factory=list)
    engram_count: int = 0  # How many engrams carry this meta-tag
    confidence: float = 0.5  # How stable is this grouping
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def add_member(self, tag: str) -> None:
        if tag not in self.member_tags:
            self.member_tags.append(tag)
            self.updated_at = datetime.now(timezone.utc).isoformat()

    def remove_member(self, tag: str) -> None:
        if tag in self.member_tags:
            self.member_tags.remove(tag)
            self.updated_at = datetime.now(timezone.utc).isoformat()

    def record_engram(self) -> None:
        self.engram_count += 1
        # Confidence grows with usage
        self.confidence = min(1.0, self.confidence + 0.01)
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "member_tags": self.member_tags,
            "parent_ids": self.parent_ids,
            "child_ids": self.child_ids,
            "engram_count": self.engram_count,
            "confidence": self.confidence,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MetaTag:
        return cls(
            id=data["id"],
            name=data.get("name", ""),
            member_tags=data.get("member_tags", []),
            parent_ids=data.get("parent_ids", []),
            child_ids=data.get("child_ids", []),
            engram_count=data.get("engram_count", 0),
            confidence=data.get("confidence", 0.5),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )
