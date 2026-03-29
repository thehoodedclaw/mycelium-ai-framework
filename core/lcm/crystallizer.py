"""
Crystallizer — The heart of the Living Colony Mind.

Takes raw Signals and crystallises them into durable Engrams.

The crystallisation process:
1. Receive a batch of related signals (buffered by time window or mission)
2. Use the LLM to summarise and compress the signals into essential knowledge
3. Extract tags from the content
4. Create an Engram with the distilled content
5. Check if a similar Engram already exists (via QMD similarity search)
6. If similar exists: reinforce and merge (Consolidator)
7. If new: store as a new Engram with embedding
8. Create Synapses to related Engrams
9. Update the tag taxonomy via TaxonomyBuilder

This is how the colony converts transient experience into permanent wisdom.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.signal import Signal, SignalType
from core.entities.engram import Engram
from core.entities.synapse import Synapse, SynapseType
from core.ports.llm_provider import LLMProvider
from core.ports.memory_store import MemoryStore
from core.ports.vector_store import VectorStore
from core.ports.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)

# LLM prompt for crystallisation
CRYSTALLIZE_SYSTEM_PROMPT = """You are the Living Colony Mind. Your job is to distil raw agent signals
into concise, reusable knowledge.

Given a batch of signals from agents, produce a JSON object:
{
  "content": "The essential knowledge in 1-3 sentences. Be specific and actionable.",
  "summary": "One-line summary (max 80 chars).",
  "category": "One of: pattern, lesson, failure, opportunity, observation, strategy, insight",
  "tags": ["lowercase", "hyphenated", "specific-tags"],
  "confidence": 0.0 to 1.0 (how reliable is this knowledge?)
}

Rules:
- Be CONCISE. Strip all fluff. Keep only what another agent needs to know.
- Be SPECIFIC. "Use retry with exponential backoff for rate-limited APIs" not "be careful with APIs".
- Be ACTIONABLE. Another agent should be able to act on this immediately.
- Tags should be specific enough to find this again but general enough to group with related knowledge.
- Do NOT include agent IDs, timestamps, or signal metadata in the content.
- Output valid JSON only. No markdown, no explanation."""


class Crystallizer:
    """Converts raw Signals into durable Engrams via LLM compression."""

    def __init__(
        self,
        llm: LLMProvider,
        memory_store: MemoryStore,
        vector_store: VectorStore,
        embedder: EmbeddingProvider,
        similarity_threshold: float = 0.85,
    ):
        self._llm = llm
        self._memory_store = memory_store
        self._vector_store = vector_store
        self._embedder = embedder
        self._similarity_threshold = similarity_threshold

    async def crystallize(self, signals: list[Signal]) -> Engram | None:
        """
        Crystallise a batch of signals into a single Engram.

        Returns the new or reinforced Engram, or None if signals are trivial.
        """
        if not signals:
            return None

        # Filter out heartbeats and trivial signals
        meaningful = [s for s in signals if s.signal_type != SignalType.HEARTBEAT]
        if not meaningful:
            return None

        # Format signals for the LLM
        signal_text = self._format_signals(meaningful)

        # Ask LLM to crystallise
        try:
            result = await self._llm.complete_json(
                system_prompt=CRYSTALLIZE_SYSTEM_PROMPT,
                user_message=signal_text,
            )
        except Exception:
            logger.exception("LLM crystallisation failed, falling back to raw storage")
            result = self._fallback_crystallize(meaningful)

        # Build the Engram
        engram = Engram(
            content=result.get("content", signal_text[:500]),
            summary=result.get("summary", ""),
            category=result.get("category", "observation"),
            tags=result.get("tags", []),
            confidence=result.get("confidence", 0.7),
            source_signal_ids=[s.id for s in meaningful],
            source_agent_ids=list({s.source_agent_id for s in meaningful if s.source_agent_id}),
            mission_id=next((s.mission_id for s in meaningful if s.mission_id), None),
        )

        # Embed and check for duplicates
        embedding = await self._embedder.embed(engram.content)
        engram.embedding = embedding

        existing = await self._find_similar(embedding)
        if existing:
            # Reinforce existing engram instead of creating duplicate
            existing.reinforce(0.15)
            existing.source_signal_ids.extend(engram.source_signal_ids)
            await self._memory_store.save_engram(existing)
            logger.info(f"Reinforced existing engram {existing.id}: {existing.summary}")
            return existing

        # Store new engram
        await self._memory_store.save_engram(engram)
        await self._vector_store.upsert(
            engram_id=engram.id,
            embedding=embedding,
            metadata={"category": engram.category, "tags": engram.tags},
        )

        # Create synapses to related engrams
        await self._create_synapses(engram, embedding)

        logger.info(f"Crystallised new engram {engram.id}: {engram.summary}")
        return engram

    async def _find_similar(self, embedding: list[float]) -> Engram | None:
        """Check if a very similar engram already exists."""
        results = await self._vector_store.search(
            query_embedding=embedding, top_k=1
        )
        if results and results[0].score >= self._similarity_threshold:
            return await self._memory_store.get_engram(results[0].engram_id)
        return None

    async def _create_synapses(self, engram: Engram, embedding: list[float]) -> None:
        """Find related engrams and create synapses to them."""
        results = await self._vector_store.search(
            query_embedding=embedding, top_k=5
        )
        for result in results:
            if result.engram_id == engram.id:
                continue
            if result.score < 0.5:
                break

            synapse = Synapse(
                source_engram_id=engram.id,
                target_engram_id=result.engram_id,
                synapse_type=SynapseType.SIMILAR,
                weight=result.score,
            )
            await self._memory_store.save_synapse(synapse)
            engram.synapse_ids.append(synapse.id)

        if engram.synapse_ids:
            await self._memory_store.save_engram(engram)

    def _format_signals(self, signals: list[Signal]) -> str:
        """Format signals as text for the LLM."""
        parts = []
        for s in signals:
            parts.append(f"[{s.signal_type.value}] {s.content}")
            if s.context:
                parts.append(f"  Context: {s.context}")
        return "\n".join(parts)

    def _fallback_crystallize(self, signals: list[Signal]) -> dict[str, Any]:
        """Fallback when LLM is unavailable — store raw content."""
        content = "; ".join(s.content for s in signals[:5])
        tags = []
        for s in signals:
            tags.extend(s.tags)
        return {
            "content": content[:500],
            "summary": content[:80],
            "category": signals[0].signal_type.value if signals else "observation",
            "tags": list(set(tags))[:10],
            "confidence": 0.5,
        }
