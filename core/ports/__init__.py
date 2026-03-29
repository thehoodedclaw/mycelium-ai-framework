"""Ports — Abstract interfaces defining boundaries between layers.

These are the contracts that adapters must fulfill.
The core domain NEVER imports from adapters. It only knows these interfaces.
This is the Dependency Inversion Principle (the D in SOLID) at work.
"""

from core.ports.signal_bus import SignalBus
from core.ports.vector_store import VectorStore
from core.ports.memory_store import MemoryStore
from core.ports.agent_gateway import AgentGateway
from core.ports.embedding_provider import EmbeddingProvider
from core.ports.llm_provider import LLMProvider

__all__ = [
    "SignalBus",
    "VectorStore",
    "MemoryStore",
    "AgentGateway",
    "EmbeddingProvider",
    "LLMProvider",
]
