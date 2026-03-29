"""Core domain entities — the innermost ring of Clean Architecture.

These are pure data structures with minimal behaviour and ZERO external dependencies.
They represent the fundamental concepts of the colony mind.
"""

from core.entities.signal import Signal, SignalType
from core.entities.engram import Engram
from core.entities.synapse import Synapse
from core.entities.meta_tag import MetaTag, TagNode
from core.entities.spore import Spore
from core.entities.colony import ColonyState, AgentHandle
from core.entities.agent_identity import AgentIdentity, AgentRole, Capability
from core.entities.mission import Mission, MissionPhase, Hypothesis

__all__ = [
    "Signal",
    "SignalType",
    "Engram",
    "Synapse",
    "MetaTag",
    "TagNode",
    "Spore",
    "ColonyState",
    "AgentHandle",
    "AgentIdentity",
    "AgentRole",
    "Capability",
    "Mission",
    "MissionPhase",
    "Hypothesis",
]
