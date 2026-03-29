"""
AgentGateway — Interface for spawning, managing, and communicating with agents.

This is the bridge between the colony mind and the actual running agents.
The Mycelium orchestrator uses this to spawn Dynamic Ants, send them
instructions (with Spore bootstrapping), and receive their results.

Implementations:
- OpenClawGatewayAdapter: Uses OpenClaw sessions API
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.entities.agent_identity import AgentIdentity
from core.entities.colony import AgentHandle
from core.entities.spore import Spore


class AgentGateway(ABC):
    """Abstract interface for agent lifecycle management."""

    @abstractmethod
    async def spawn_agent(
        self,
        identity: AgentIdentity,
        spore: Spore,
        task: str,
        mission_id: str | None = None,
    ) -> AgentHandle:
        """
        Spawn a new agent with the given identity and spore context.

        The spore's briefing is injected into the agent's system prompt
        so it starts with colony knowledge.
        """
        ...

    @abstractmethod
    async def send_to_agent(self, agent_id: str, message: str) -> str:
        """Send a message to a running agent and get the response."""
        ...

    @abstractmethod
    async def terminate_agent(self, agent_id: str) -> None:
        """Terminate a running agent."""
        ...

    @abstractmethod
    async def get_agent_status(self, agent_id: str) -> AgentHandle | None:
        """Get current status of an agent."""
        ...

    @abstractmethod
    async def list_active_agents(self) -> list[AgentHandle]:
        """List all currently active agents."""
        ...
