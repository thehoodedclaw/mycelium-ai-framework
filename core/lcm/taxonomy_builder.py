"""
TaxonomyBuilder — Builds the emergent meta-tag hierarchy.

This is one of the most novel aspects of the framework.
Instead of a predefined category system, the taxonomy EMERGES
from actual agent activity:

1. Track every tag seen in signals and engrams
2. Track co-occurrence (which tags appear together)
3. When tags frequently co-occur, group them under a MetaTag
4. When MetaTags overlap, create parent MetaTags (generalisation)
5. Prune dead tags that haven't been seen recently

The result is a living DAG that mirrors the colony's actual domains
of knowledge — not what someone THOUGHT the domains would be.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.meta_tag import MetaTag, TagNode
from core.ports.memory_store import MemoryStore
from core.ports.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

NAME_METATAG_PROMPT = """Given these frequently co-occurring tags, generate a short
descriptive name for the group. The name should be lowercase-hyphenated, 2-4 words,
and describe what these tags have in common.

Tags: {tags}

Respond with just the name, nothing else. Example: "python-dependency-management" """


class TaxonomyBuilder:
    """Builds and maintains the emergent meta-tag taxonomy."""

    def __init__(
        self,
        memory_store: MemoryStore,
        llm: LLMProvider,
        co_occurrence_threshold: int = 5,
        group_min_size: int = 3,
    ):
        self._memory_store = memory_store
        self._llm = llm
        self._co_occurrence_threshold = co_occurrence_threshold
        self._group_min_size = group_min_size

    async def observe_tags(self, tags: list[str]) -> None:
        """Record a set of tags that appeared together (from a signal or engram)."""
        for tag in tags:
            node = await self._memory_store.get_tag_node(tag)
            if node is None:
                node = TagNode(tag=tag)
            node.observe(co_tags=tags)
            await self._memory_store.save_tag_node(node)

    async def rebuild_taxonomy(self) -> list[MetaTag]:
        """
        Analyse all tag nodes and rebuild the meta-tag hierarchy.

        This is intended to run periodically (e.g. every N signals)
        rather than on every tag observation.
        """
        all_nodes = await self._memory_store.get_all_tag_nodes()
        if len(all_nodes) < self._group_min_size:
            return []

        # Find groups of frequently co-occurring tags
        groups = self._find_co_occurrence_groups(all_nodes)

        meta_tags = []
        for group_tags in groups:
            # Check if a MetaTag already covers this group
            existing = await self._find_existing_meta_tag(group_tags)
            if existing:
                # Update membership
                for tag in group_tags:
                    existing.add_member(tag)
                existing.record_engram()
                await self._memory_store.save_meta_tag(existing)
                meta_tags.append(existing)
            else:
                # Create new MetaTag
                name = await self._generate_name(group_tags)
                mt = MetaTag(
                    name=name,
                    member_tags=list(group_tags),
                )
                mt.record_engram()
                await self._memory_store.save_meta_tag(mt)
                meta_tags.append(mt)
                logger.info(f"New MetaTag emerged: '{name}' from tags {group_tags}")

        return meta_tags

    def _find_co_occurrence_groups(
        self, nodes: list[TagNode]
    ) -> list[set[str]]:
        """Find groups of tags that co-occur above the threshold."""
        # Build a graph of strong co-occurrences
        edges: dict[str, set[str]] = {}
        for node in nodes:
            edges[node.tag] = set()
            for co_tag, count in node.co_occurrences.items():
                if count >= self._co_occurrence_threshold:
                    edges[node.tag].add(co_tag)

        # Find connected components (simple BFS)
        visited: set[str] = set()
        groups: list[set[str]] = []

        for tag in edges:
            if tag in visited:
                continue
            component: set[str] = set()
            queue = [tag]
            while queue:
                current = queue.pop(0)
                if current in visited:
                    continue
                visited.add(current)
                component.add(current)
                if current in edges:
                    queue.extend(edges[current] - visited)

            if len(component) >= self._group_min_size:
                groups.append(component)

        return groups

    async def _find_existing_meta_tag(self, tags: set[str]) -> MetaTag | None:
        """Check if a MetaTag already covers most of these tags."""
        all_meta = await self._memory_store.get_all_meta_tags()
        for mt in all_meta:
            overlap = set(mt.member_tags) & tags
            # If >60% overlap, it's the same group
            if len(overlap) >= 0.6 * max(len(tags), len(mt.member_tags)):
                return mt
        return None

    async def _generate_name(self, tags: set[str]) -> str:
        """Use LLM to generate a descriptive name for a tag group."""
        try:
            name = await self._llm.complete(
                system_prompt="You name tag groups. Respond with just the name.",
                user_message=NAME_METATAG_PROMPT.format(tags=", ".join(sorted(tags))),
                max_tokens=20,
            )
            return name.strip().lower().replace(" ", "-")
        except Exception:
            # Fallback: join first 3 tags
            return "-".join(sorted(tags)[:3])

    async def get_meta_tags_for(self, tags: list[str]) -> list[MetaTag]:
        """Find all MetaTags that include any of the given tags."""
        all_meta = await self._memory_store.get_all_meta_tags()
        tag_set = set(tags)
        return [mt for mt in all_meta if set(mt.member_tags) & tag_set]
