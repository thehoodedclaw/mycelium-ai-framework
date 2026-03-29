"""
BuildMetaTags — Periodic taxonomy rebuild.

Triggers the TaxonomyBuilder to analyse tag co-occurrence patterns
and rebuild the emergent meta-tag hierarchy.
"""

from __future__ import annotations

import logging

from core.entities.meta_tag import MetaTag
from core.lcm.taxonomy_builder import TaxonomyBuilder

logger = logging.getLogger(__name__)


class BuildMetaTags:
    """Use case: rebuild the emergent tag taxonomy."""

    def __init__(self, taxonomy_builder: TaxonomyBuilder):
        self._taxonomy_builder = taxonomy_builder

    async def execute(self) -> list[MetaTag]:
        """Analyse all tags and rebuild meta-tag hierarchy."""
        meta_tags = await self._taxonomy_builder.rebuild_taxonomy()
        logger.info(f"Taxonomy rebuilt: {len(meta_tags)} meta-tags")
        return meta_tags
