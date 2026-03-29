"""
OrchestrateMission — The Mycelium's core reasoning loop.

This is the central orchestrator. When the Mycelium receives a mission:

1. REASON: Consult memory for relevant knowledge (QueryMemory)
2. HYPOTHESIZE: Generate approaches based on what the colony knows
3. EXPLORE: Delegate exploration to Scout (via BootstrapAgent)
4. PLAN: Build a team of specialists (Army Ant)
5. EXECUTE: Spawn Dynamic Ants with Spores (BootstrapAgent)
6. LEARN: Capture all outcomes as signals (PropagateSignal)
7. CONSOLIDATE: Periodically compress knowledge (CrystallizeMemory)

The Mycelium NEVER does the work. It reasons, plans, delegates, and learns.
"""

from __future__ import annotations

import logging
from typing import Any

from core.entities.mission import Mission, MissionPhase
from core.entities.signal import Signal, SignalType
from core.use_cases.query_memory import QueryMemory
from core.use_cases.propagate_signal import PropagateSignal
from core.ports.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

REASONING_PROMPT = """You are the Mycelium — the reasoning brain of an AI agent colony.

Given a mission and relevant colony memories, decide the best approach.

Produce a JSON object:
{
  "hypotheses": [
    {
      "description": "What to try",
      "reasoning": "Why this might work",
      "confidence": 0.0-1.0,
      "required_roles": ["department/role-name"],
      "estimated_signals": 1-10
    }
  ],
  "recommended_approach": "Which hypothesis to try first and why",
  "risks": ["Known risks from colony memory"],
  "parallel_possible": true/false
}

Rules:
- Use colony memory. If something failed before, don't try it again.
- If patterns exist, build on them.
- If no relevant memory exists, propose small exploration first.
- Be specific about which agent roles are needed.
- Output valid JSON only."""


class OrchestrateMission:
    """Use case: the Mycelium's reasoning and delegation loop."""

    def __init__(
        self,
        llm: LLMProvider,
        query_memory: QueryMemory,
        propagate_signal: PropagateSignal,
    ):
        self._llm = llm
        self._query_memory = query_memory
        self._propagate_signal = propagate_signal

    async def reason(self, mission: Mission) -> dict[str, Any]:
        """
        Phase 1: Reason about how to achieve the mission.

        Consults colony memory and generates hypotheses.
        """
        mission.advance_phase(MissionPhase.REASONING)

        # Query colony memory for relevant knowledge
        results = await self._query_memory.query(
            query_text=mission.description,
            top_k=15,
        )

        # Format memory context for LLM
        memory_context = ""
        if results:
            memory_parts = []
            for r in results:
                prefix = f"[{r.engram.category}] (relevance: {r.relevance_score:.2f})"
                memory_parts.append(f"{prefix} {r.engram.content}")
            memory_context = "\n".join(memory_parts)

        # Ask LLM to reason
        user_msg = f"MISSION: {mission.description}"
        if mission.context:
            user_msg += f"\nCONTEXT: {mission.context}"
        if memory_context:
            user_msg += f"\n\nCOLONY MEMORY:\n{memory_context}"
        else:
            user_msg += "\n\nNo colony memory for this domain yet. Exploration needed."

        try:
            plan = await self._llm.complete_json(
                system_prompt=REASONING_PROMPT,
                user_message=user_msg,
            )
        except Exception:
            logger.exception("Reasoning LLM call failed")
            plan = {
                "hypotheses": [
                    {
                        "description": "Explore — no prior knowledge available",
                        "reasoning": "Colony has no memory for this domain",
                        "confidence": 0.1,
                        "required_roles": [],
                        "estimated_signals": 5,
                    }
                ],
                "recommended_approach": "Start with exploration",
                "risks": ["Unknown territory"],
                "parallel_possible": False,
            }

        # Store hypotheses on the mission
        for h in plan.get("hypotheses", []):
            mission.add_hypothesis(
                description=h.get("description", ""),
                reasoning=h.get("reasoning", ""),
                source="mycelium_reasoning",
            )

        mission.advance_phase(MissionPhase.EXPLORING)

        # Emit a signal about the reasoning
        signal = Signal(
            signal_type=SignalType.INSIGHT,
            source_agent_id="mycelium",
            content=f"Mission '{mission.description}': {plan.get('recommended_approach', '')}",
            tags=("mission", "reasoning", "planning"),
            mission_id=mission.id,
        )
        await self._propagate_signal.execute(signal)

        return plan

    async def record_outcome(
        self, mission: Mission, outcome: str, success: bool
    ) -> None:
        """Record the outcome of a mission phase as a signal."""
        signal_type = SignalType.RESULT if success else SignalType.FAILURE
        signal = Signal(
            signal_type=signal_type,
            source_agent_id="mycelium",
            content=outcome,
            tags=("mission", "outcome"),
            confidence=0.9 if success else 0.8,
            mission_id=mission.id,
        )
        await self._propagate_signal.execute(signal)

        mission.record_learning(outcome)
        if success:
            mission.advance_phase(MissionPhase.COMPLETED)
        else:
            mission.advance_phase(MissionPhase.REVIEWING)
