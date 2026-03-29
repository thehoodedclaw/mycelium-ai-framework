"""
QueryMemory — The colony's recall mechanism.

This is the primary READ interface for agents and the orchestrator.
Wraps the QMD Dendrite with context-aware querying.
"""

from __future__ import annotations

import logging
from typing import Any

from core.qmd.dendrite import Dendrite, DendriteResult
from core.lcm.taxonomy_builder import TaxonomyBuilder

logger = logging.getLogger(__name__)


class QueryMemory:
    """Use case: search colony memory by meaning."""

    def __init__(self, dendrite: Dendrite, taxonomy_builder: TaxonomyBuilder):
        self._dendrite = dendrite
        self._taxonomy_builder = taxonomy_builder

    async def query(
        self,
        query_text: str,
        top_k: int = 10,
        category: str | None = None,
        tags: list[str] | None = None,
    ) -> list[DendriteResult]:
        """
        Search colony memory using natural language.

        Enriches the query with meta-tag context for better results.
        """
        # Enrich tags with meta-tag hierarchy
        enriched_tags = list(tags or [])
        if enriched_tags:
            meta_tags = await self._taxonomy_builder.get_meta_tags_for(enriched_tags)
            for mt in meta_tags:
                enriched_tags.extend(mt.member_tags)
            enriched_tags = list(set(enriched_tags))

        results = await self._dendrite.query(
            query_text=query_text,
            top_k=top_k,
            category=category,
            tags=enriched_tags if enriched_tags else None,
        )

        logger.debug(f"Memory query '{query_text[:40]}' returned {len(results)} results")
        return results

    async def query_lessons(self, domain: str, top_k: int = 10) -> list[DendriteResult]:
        """Shortcut: find lessons relevant to a domain."""
        return await self.query(
            query_text=f"lessons learned about {domain}",
            top_k=top_k,
            category="lesson",
        )

    async def query_failures(self, domain: str, top_k: int = 10) -> list[DendriteResult]:
        """Shortcut: find known failures in a domain."""
        return await self.query(
            query_text=f"failures and mistakes in {domain}",
            top_k=top_k,
            category="failure",
        )

    async def query_patterns(self, domain: str, top_k: int = 10) -> list[DendriteResult]:
        """Shortcut: find known patterns in a domain."""
        return await self.query(
            query_text=f"patterns and best practices for {domain}",
            top_k=top_k,
            category="pattern",
        )
