"""
MemoryStore — Persistent storage for Engrams, Synapses, and MetaTags.

This is the durable backing store for the colony mind.
Separate from VectorStore (which handles embeddings only).

Implementations:
- SQLiteMemoryStore: Single-file, zero-config, production-ready
- FileMemoryStore: JSON file fallback for simplicity
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.entities.engram import Engram
from core.entities.synapse import Synapse
from core.entities.meta_tag import MetaTag, TagNode


class MemoryStore(ABC):
    """Abstract interface for persistent colony memory."""

    # --- Engrams ---

    @abstractmethod
    async def save_engram(self, engram: Engram) -> None:
        ...

    @abstractmethod
    async def get_engram(self, engram_id: str) -> Engram | None:
        ...

    @abstractmethod
    async def find_engrams(
        self,
        category: str | None = None,
        tags: list[str] | None = None,
        min_confidence: float = 0.0,
        limit: int = 50,
    ) -> list[Engram]:
        ...

    @abstractmethod
    async def delete_engram(self, engram_id: str) -> None:
        ...

    @abstractmethod
    async def count_engrams(self) -> int:
        ...

    # --- Synapses ---

    @abstractmethod
    async def save_synapse(self, synapse: Synapse) -> None:
        ...

    @abstractmethod
    async def get_synapses_for(self, engram_id: str) -> list[Synapse]:
        ...

    @abstractmethod
    async def delete_synapse(self, synapse_id: str) -> None:
        ...

    # --- MetaTags ---

    @abstractmethod
    async def save_meta_tag(self, meta_tag: MetaTag) -> None:
        ...

    @abstractmethod
    async def get_meta_tag(self, meta_tag_id: str) -> MetaTag | None:
        ...

    @abstractmethod
    async def get_all_meta_tags(self) -> list[MetaTag]:
        ...

    @abstractmethod
    async def save_tag_node(self, tag_node: TagNode) -> None:
        ...

    @abstractmethod
    async def get_tag_node(self, tag: str) -> TagNode | None:
        ...

    @abstractmethod
    async def get_all_tag_nodes(self) -> list[TagNode]:
        ...
