"""
LLMProvider — Interface for LLM calls used by the colony mind itself.

The LCM Crystallizer needs an LLM to summarise and compress signals
into engrams. The Taxonomy Builder needs an LLM to name MetaTags.
The Mycelium orchestrator needs an LLM to reason about missions.

This is NOT the LLM that agents use for their tasks — that's handled
by the AgentGateway. This is the colony's own "inner voice."

Implementations:
- OpenClawLLMProvider: Routes through OpenClaw gateway
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    """Abstract interface for the colony mind's own LLM usage."""

    @abstractmethod
    async def complete(
        self,
        system_prompt: str,
        user_message: str,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> str:
        """Get a completion from the LLM."""
        ...

    @abstractmethod
    async def complete_json(
        self,
        system_prompt: str,
        user_message: str,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Get a structured JSON completion from the LLM."""
        ...
