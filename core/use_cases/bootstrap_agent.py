"""
BootstrapAgent — Package colony knowledge into a Spore for a new agent.

When any agent is spawned, it should start with the colony's collective
wisdom for its task domain. This use case:

1. Queries the QMD for relevant lessons, patterns, failures
2. Packages them into a Spore
3. The Spore's briefing becomes part of the agent's system prompt

This is how the colony avoids repeating mistakes and builds on success.
"""

from __future__ import annotations

import logging

from core.entities.spore import Spore
from core.entities.agent_identity import AgentIdentity
from core.entities.colony import AgentHandle
from core.qmd.dendrite import Dendrite
from core.ports.agent_gateway import AgentGateway
from core.ports.memory_store import MemoryStore

logger = logging.getLogger(__name__)


class BootstrapAgent:
    """Use case: spawn an agent pre-loaded with colony knowledge."""

    def __init__(
        self,
        dendrite: Dendrite,
        agent_gateway: AgentGateway,
        memory_store: MemoryStore,
        max_spore_items: int = 20,
    ):
        self._dendrite = dendrite
        self._gateway = agent_gateway
        self._memory_store = memory_store
        self._max_items = max_spore_items

    async def execute(
        self,
        identity: AgentIdentity,
        task: str,
        mission_id: str | None = None,
    ) -> tuple[AgentHandle, Spore]:
        """
        Build a Spore and spawn the agent with it.

        Returns both the agent handle and the spore for inspection.
        """
        # Query colony memory for relevant knowledge
        grouped = await self._dendrite.query_for_spore(
            task_description=task,
            role=identity.role.qualified_name,
            max_items=self._max_items,
        )

        # Build the Spore
        spore = Spore(
            target_role=identity.role.qualified_name,
            target_task_summary=task,
            mission_id=mission_id,
            lessons=[e.summary or e.content[:100] for e in grouped.get("lesson", [])],
            patterns=[e.summary or e.content[:100] for e in grouped.get("pattern", [])],
            anti_patterns=[e.summary or e.content[:100] for e in grouped.get("failure", [])],
            strategies=[e.summary or e.content[:100] for e in grouped.get("strategy", [])],
            relevant_engram_ids=[
                e.id for engrams in grouped.values() for e in engrams
            ],
        )

        # Spawn the agent with the spore
        handle = await self._gateway.spawn_agent(
            identity=identity,
            spore=spore,
            task=task,
            mission_id=mission_id,
        )

        spore.target_agent_id = handle.id
        logger.info(
            f"Bootstrapped agent {handle.id} ({identity.role.qualified_name}) "
            f"with spore: {len(spore.lessons)} lessons, {len(spore.patterns)} patterns, "
            f"{len(spore.anti_patterns)} anti-patterns"
        )

        return handle, spore
