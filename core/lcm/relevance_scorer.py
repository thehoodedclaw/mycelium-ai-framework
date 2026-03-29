"""
RelevanceScorer — Scores Engrams for relevance to a query context.

Used by query_memory to rank results beyond raw vector similarity.
Combines:
- Vector similarity (from QMD)
- Recency (newer = more relevant)
- Strength (reinforced memories rank higher)
- Synapse connectivity (well-connected = more central)
- Meta-tag alignment (matches the query's domain)
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from core.entities.engram import Engram


class RelevanceScorer:
    """Multi-factor relevance scoring for memory retrieval."""

    def __init__(
        self,
        similarity_weight: float = 0.40,
        recency_weight: float = 0.20,
        strength_weight: float = 0.20,
        connectivity_weight: float = 0.10,
        meta_tag_weight: float = 0.10,
    ):
        self._weights = {
            "similarity": similarity_weight,
            "recency": recency_weight,
            "strength": strength_weight,
            "connectivity": connectivity_weight,
            "meta_tag": meta_tag_weight,
        }

    def score(
        self,
        engram: Engram,
        vector_similarity: float,
        query_tags: list[str] | None = None,
        query_meta_tags: list[str] | None = None,
    ) -> float:
        """
        Compute a composite relevance score for an engram.

        Returns a float in [0.0, 1.0].
        """
        sim_score = max(0.0, min(1.0, vector_similarity))
        recency_score = self._recency_score(engram)
        strength_score = self._strength_score(engram)
        connectivity_score = self._connectivity_score(engram)
        meta_tag_score = self._meta_tag_score(engram, query_tags, query_meta_tags)

        composite = (
            self._weights["similarity"] * sim_score
            + self._weights["recency"] * recency_score
            + self._weights["strength"] * strength_score
            + self._weights["connectivity"] * connectivity_score
            + self._weights["meta_tag"] * meta_tag_score
        )

        return max(0.0, min(1.0, composite))

    def _recency_score(self, engram: Engram) -> float:
        """More recent engrams score higher. Exponential decay over hours."""
        try:
            created = datetime.fromisoformat(engram.created_at)
            now = datetime.now(timezone.utc)
            age_hours = (now - created).total_seconds() / 3600
            # Half-life of ~7 days
            return math.exp(-age_hours / 168)
        except (ValueError, TypeError):
            return 0.5

    def _strength_score(self, engram: Engram) -> float:
        """Stronger (more reinforced) engrams score higher. Log-scaled."""
        return min(1.0, math.log1p(engram.strength) / 5.0)

    def _connectivity_score(self, engram: Engram) -> float:
        """Well-connected engrams (many synapses) are more central knowledge."""
        return min(1.0, len(engram.synapse_ids) / 10.0)

    def _meta_tag_score(
        self,
        engram: Engram,
        query_tags: list[str] | None,
        query_meta_tags: list[str] | None,
    ) -> float:
        """How well does this engram's domain match the query's domain?"""
        if not query_tags and not query_meta_tags:
            return 0.5  # Neutral when no domain context

        matches = 0
        total = 0

        if query_tags:
            engram_tags = set(engram.tags)
            for qt in query_tags:
                total += 1
                if qt in engram_tags:
                    matches += 1

        if query_meta_tags:
            engram_meta = set(engram.meta_tags)
            for qm in query_meta_tags:
                total += 1
                if qm in engram_meta:
                    matches += 1

        return matches / total if total > 0 else 0.5
