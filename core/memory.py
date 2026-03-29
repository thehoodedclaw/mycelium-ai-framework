"""
Mycelium Memory System — Foundation of Intelligence

Memory IS the intelligence. Not an add-on.
Without memory, every session starts from zero.
With memory, the system accumulates knowledge, patterns, capability over time.

Mimics natural mycelium networks:
- Pheromone trails: memories reinforced by use grow stronger
- Decay: unused paths fade over time
- Exploration: random foraging discovers new territory
- Connections: related memories form networks
- Adaptation: the system routes around failures
"""

import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class MemoryCategory(str, Enum):
    EXPERIENCE = "experience"
    PATTERN = "pattern"
    OPPORTUNITY = "opportunity"
    LESSON = "lesson"
    RELATIONSHIP = "relationship"
    SKILL = "skill"
    GOAL = "goal"
    HYPOTHESIS = "hypothesis"
    OBSERVATION = "observation"
    STRATEGY = "strategy"
    FAILURE = "failure"
    SUCCESS = "success"


class MemoryEntry:
    """
    A single unit of memory.

    Mimics a pheromone trail in nature:
    - strength (confidence) increases with reinforcement
    - decays over time if not used
    - connections form a network
    - access frequency indicates importance
    """

    def __init__(
        self,
        category: MemoryCategory,
        content: str,
        metadata: Dict[str, Any] = None,
        tags: List[str] = None,
        confidence: float = 1.0,
        source: str = "mycelium",
    ):
        self.id = self._generate_id(category, content)
        self.category = category
        self.content = content
        self.metadata = metadata or {}
        self.tags = tags or []
        self.confidence = confidence
        self.source = source
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.accessed_count = 0
        self.last_accessed = None
        self.reinforced_count = 0
        self.relations: List[str] = []

    def _generate_id(self, category: MemoryCategory, content: str) -> str:
        raw = f"{category.value}:{content}"
        return hashlib.sha256(raw.encode()).hexdigest()[:12]

    def access(self) -> None:
        """Record access — like an ant following a trail, this strengthens it."""
        self.accessed_count += 1
        self.last_accessed = datetime.now(timezone.utc).isoformat()
        # Strengthen with use (pheromone deposition)
        self.reinforce(0.02)

    def reinforce(self, amount: float = 0.1) -> None:
        """Strengthen this memory — like depositing pheromones on a trail."""
        self.confidence = min(1.0, self.confidence + amount)
        self.reinforced_count += 1

    def decay(self, amount: float = 0.01) -> None:
        """Decay — unused trails fade. Natural process."""
        self.confidence = max(0.0, self.confidence - amount)

    def relate(self, other_id: str) -> None:
        """Form a connection to another memory — mycelium network growth."""
        if other_id not in self.relations:
            self.relations.append(other_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category.value,
            "content": self.content,
            "metadata": self.metadata,
            "tags": self.tags,
            "confidence": self.confidence,
            "source": self.source,
            "created_at": self.created_at,
            "accessed_count": self.accessed_count,
            "last_accessed": self.last_accessed,
            "reinforced_count": self.reinforced_count,
            "relations": self.relations,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        entry = cls(
            category=MemoryCategory(data["category"]),
            content=data["content"],
            metadata=data.get("metadata", {}),
            tags=data.get("tags", []),
            confidence=data.get("confidence", 1.0),
            source=data.get("source", "mycelium"),
        )
        entry.id = data["id"]
        entry.created_at = data["created_at"]
        entry.accessed_count = data.get("accessed_count", 0)
        entry.last_accessed = data.get("last_accessed")
        entry.reinforced_count = data.get("reinforced_count", 0)
        entry.relations = data.get("relations", [])
        return entry


class Memory:
    """
    The memory system. Persistent, searchable, evolving.

    Mimics a mycelium network:
    - Stores experiences as nodes
    - Connections form between related memories
    - Frequently used paths strengthen (pheromone reinforcement)
    - Unused paths decay over time
    - New exploration discovers territory
    - The network adapts to environmental signals
    """

    def __init__(self, storage_path: Path = None):
        self.storage_path = (
            storage_path or Path.home() / ".openclaw" / "mycelium-memory"
        )
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.entries: Dict[str, MemoryEntry] = {}
        self._load()
        logger.info(f"Memory initialized: {len(self.entries)} entries")

    def _load(self) -> None:
        memory_file = self.storage_path / "memory.json"
        if memory_file.exists():
            try:
                with open(memory_file) as f:
                    data = json.load(f)
                for entry_data in data.get("entries", []):
                    entry = MemoryEntry.from_dict(entry_data)
                    self.entries[entry.id] = entry
            except Exception as e:
                logger.error(f"Failed to load memory: {e}")

    def save(self) -> None:
        memory_file = self.storage_path / "memory.json"
        data = {
            "version": 1,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "entry_count": len(self.entries),
            "entries": [e.to_dict() for e in self.entries.values()],
        }
        with open(memory_file, "w") as f:
            json.dump(data, f, indent=2)

    def store(
        self,
        category: MemoryCategory,
        content: str,
        metadata: Dict[str, Any] = None,
        tags: List[str] = None,
        confidence: float = 1.0,
        source: str = "mycelium",
    ) -> MemoryEntry:
        """Store a memory. If it exists, reinforce it."""
        entry = MemoryEntry(category, content, metadata, tags, confidence, source)
        if entry.id in self.entries:
            self.entries[entry.id].reinforce()
            return self.entries[entry.id]
        self.entries[entry.id] = entry
        logger.info(f"Memory stored: [{category.value}] {content[:60]}...")
        return entry

    def recall(
        self,
        category: MemoryCategory = None,
        tags: List[str] = None,
        content_contains: str = None,
        min_confidence: float = 0.0,
        limit: int = 10,
    ) -> List[MemoryEntry]:
        """
        Search memory. Returns entries sorted by relevance.

        Relevance = confidence × recency × access frequency
        Accessing memory reinforces it (pheromone deposition).
        """
        results = []
        for entry in self.entries.values():
            if category and entry.category != category:
                continue
            if tags and not any(t in entry.tags for t in tags):
                continue
            if (
                content_contains
                and content_contains.lower() not in entry.content.lower()
            ):
                continue
            if entry.confidence < min_confidence:
                continue
            entry.access()
            results.append(entry)

        now = datetime.now(timezone.utc)
        for entry in results:
            created = datetime.fromisoformat(entry.created_at)
            age_hours = (now - created).total_seconds() / 3600
            recency = 1.0 / (1.0 + age_hours / 24)
            entry._relevance = (
                entry.confidence * recency * (1 + entry.accessed_count * 0.01)
            )

        results.sort(key=lambda e: e._relevance, reverse=True)
        return results[:limit]

    def remember_lesson(
        self, lesson: str, context: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.LESSON, lesson, {"context": context}, tags or []
        )

    def remember_opportunity(
        self, description: str, potential: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.OPPORTUNITY,
            description,
            {"potential": potential},
            tags or [],
            source="scout",
        )

    def remember_pattern(
        self, pattern: str, evidence: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.PATTERN, pattern, {"evidence": evidence}, tags or []
        )

    def remember_experience(
        self, experience: str, outcome: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.EXPERIENCE, experience, {"outcome": outcome}, tags or []
        )

    def remember_goal(
        self, goal: str, status: str = "active", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(MemoryCategory.GOAL, goal, {"status": status}, tags or [])

    def remember_failure(
        self, failure: str, context: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.FAILURE, failure, {"context": context}, tags or []
        )

    def remember_success(
        self, success: str, context: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.SUCCESS, success, {"context": context}, tags or []
        )

    def remember_strategy(
        self, strategy: str, rationale: str = "", tags: List[str] = None
    ) -> MemoryEntry:
        return self.store(
            MemoryCategory.STRATEGY, strategy, {"rationale": rationale}, tags or []
        )

    def relate_memories(self, id1: str, id2: str) -> None:
        if id1 in self.entries and id2 in self.entries:
            self.entries[id1].relate(id2)
            self.entries[id2].relate(id1)

    def decay_all(self, amount: float = 0.001) -> None:
        """Natural decay process — unused memories fade."""
        for entry in self.entries.values():
            if entry.reinforced_count > 0 or entry.accessed_count > 5:
                continue
            entry.decay(amount)

    def prune(self, min_confidence: float = 0.1) -> int:
        """Remove memories that have fully decayed."""
        to_remove = [
            eid for eid, e in self.entries.items() if e.confidence < min_confidence
        ]
        for eid in to_remove:
            del self.entries[eid]
        return len(to_remove)

    def get_active_goals(self) -> List[MemoryEntry]:
        return self.recall(category=MemoryCategory.GOAL, limit=50)

    def get_known_opportunities(self, min_confidence: float = 0.3) -> List[MemoryEntry]:
        return self.recall(
            category=MemoryCategory.OPPORTUNITY, min_confidence=min_confidence
        )

    def get_lessons(self, tags: List[str] = None) -> List[MemoryEntry]:
        return self.recall(category=MemoryCategory.LESSON, tags=tags)

    def get_failures(self) -> List[MemoryEntry]:
        return self.recall(category=MemoryCategory.FAILURE)

    def get_patterns(self) -> List[MemoryEntry]:
        return self.recall(category=MemoryCategory.PATTERN)

    def get_stats(self) -> Dict[str, Any]:
        categories = {}
        for entry in self.entries.values():
            cat = entry.category.value
            categories[cat] = categories.get(cat, 0) + 1
        avg_conf = (
            sum(e.confidence for e in self.entries.values()) / len(self.entries)
            if self.entries
            else 0
        )
        return {
            "total_entries": len(self.entries),
            "categories": categories,
            "average_confidence": round(avg_conf, 2),
            "storage_path": str(self.storage_path),
        }
