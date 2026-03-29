"""
AgentIdentity — Describes what an agent IS, not what it's doing.

This is the static identity (role, capabilities, model preference)
that is assigned when an agent is spawned. It comes from the
agency-agent registry and the model assignment matrix.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Capability(str, Enum):
    TEXT = "text"
    VISION = "vision"
    CODE = "code"
    REASONING = "reasoning"
    TOOLS = "tools"
    SEARCH = "search"
    CREATIVE = "creative"
    ANALYSIS = "analysis"


@dataclass(frozen=True, slots=True)
class AgentRole:
    """A role from the agency-agent registry."""

    department: str
    name: str
    description: str = ""
    required_capabilities: tuple[Capability, ...] = ()

    @property
    def qualified_name(self) -> str:
        return f"{self.department}/{self.name}"


@dataclass(slots=True)
class AgentIdentity:
    """Complete identity for an agent instance."""

    role: AgentRole
    model_id: str = ""
    persona_prompt: str = ""  # Loaded from registry role .md file
    capabilities: list[Capability] = field(default_factory=list)
    context_window: int = 0
    max_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role.qualified_name,
            "model_id": self.model_id,
            "capabilities": [c.value for c in self.capabilities],
            "context_window": self.context_window,
        }
