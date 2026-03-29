"""
Mycelium — Autonomous Reasoning Brain

NOT a task delegator. A REASONER.

Receives abstract GOALS. Reasons about how to achieve them.
Consults memory. Generates hypotheses. Delegates exploration.
Learns from results. Gets smarter over time.

Mimics natural mycelium:
- Receives environmental signals (goals)
- Routes resources through the network (delegates)
- Strengthens successful paths (memory reinforcement)
- Decays failed paths (memory decay)
- Adapts to new conditions (hypothesis generation)
"""

import json
import yaml
import logging
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from core.memory import Memory, MemoryCategory

logger = logging.getLogger(__name__)

FRAMEWORK_ROOT = Path(__file__).parent.parent


class Goal:
    """An abstract objective. Not a task — a direction."""

    def __init__(self, description: str, priority: float = 1.0):
        self.id = str(uuid.uuid4())[:8]
        self.description = description
        self.priority = priority
        self.status = "active"
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.hypotheses: List[Dict[str, Any]] = []
        self.attempts: List[Dict[str, Any]] = []
        self.learnings: List[str] = []
        self.confidence = 0.0

    def add_hypothesis(self, hypothesis: str, reasoning: str) -> str:
        h_id = str(uuid.uuid4())[:8]
        self.hypotheses.append(
            {
                "id": h_id,
                "hypothesis": hypothesis,
                "reasoning": reasoning,
                "status": "untested",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        return h_id

    def record_attempt(self, approach: str, result: str, success: bool) -> None:
        self.attempts.append(
            {
                "approach": approach,
                "result": result,
                "success": success,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        if self.attempts:
            successes = sum(1 for a in self.attempts if a["success"])
            self.confidence = successes / len(self.attempts)

    def add_learning(self, learning: str) -> None:
        self.learnings.append(learning)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "confidence": self.confidence,
            "created_at": self.created_at,
            "hypotheses_count": len(self.hypotheses),
            "attempts_count": len(self.attempts),
            "learnings_count": len(self.learnings),
        }


class StreamOfConsciousness:
    """
    Watchable stream of what the mycelium is thinking.

    Every reasoning step, every memory access, every hypothesis,
    every decision is logged here. You can watch it think.
    """

    def __init__(self):
        self.entries: List[Dict[str, Any]] = []
        self._listeners: List[Any] = []

    def think(self, thought: str, context: Dict[str, Any] = None) -> None:
        entry = {
            "type": "thought",
            "content": thought,
            "context": context or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[THINK] {thought}")

    def remember(self, what: str, category: str = "") -> None:
        entry = {
            "type": "memory_access",
            "content": what,
            "category": category,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[MEMORY] {what}")

    def hypothesize(self, hypothesis: str, reasoning: str = "") -> None:
        entry = {
            "type": "hypothesis",
            "content": hypothesis,
            "reasoning": reasoning,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[HYPOTHESIZE] {hypothesis}")

    def decide(self, decision: str, reason: str = "") -> None:
        entry = {
            "type": "decision",
            "content": decision,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[DECIDE] {decision}: {reason}")

    def explore(self, what: str) -> None:
        entry = {
            "type": "exploration",
            "content": what,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[EXPLORE] {what}")

    def observe(self, observation: str) -> None:
        entry = {
            "type": "observation",
            "content": observation,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.entries.append(entry)
        logger.info(f"[OBSERVE] {observation}")

    def get_recent(self, count: int = 20) -> List[Dict[str, Any]]:
        return self.entries[-count:]

    def get_full_log(self) -> List[Dict[str, Any]]:
        return self.entries.copy()


class Mycelium:
    """
    The autonomous reasoning brain.

    Receives goals. Reasons about how to achieve them.
    Consults memory. Generates hypotheses. Delegates exploration.
    Learns from results. Gets smarter over time.

    NEVER executes side-effects itself.
    NEVER receives concrete tasks — only abstract goals.
    """

    def __init__(self, config_root: Path = None):
        self.config_root = config_root or FRAMEWORK_ROOT
        self.memory = Memory()
        self.consciousness = StreamOfConsciousness()
        self.models = self._load_config("config/models.yaml")
        self.rules = self._load_config("config/rules.yaml")
        self.registry = self._load_registry()

        # State
        self.active_goals: Dict[str, Goal] = {}
        self.threads: Dict[str, Dict[str, Any]] = {}
        self.connections: Dict[str, Dict[str, Any]] = {}
        self._request_queue: List[Dict[str, Any]] = []

        # Restore goals from memory
        self._restore_goals_from_memory()

        self.consciousness.think(
            f"Mycelium initialized with {len(self.memory.entries)} memories",
            {"memory_count": len(self.memory.entries)},
        )

    def _load_config(self, path: str) -> Dict:
        config_path = self.config_root / path
        if config_path.exists():
            with open(config_path) as f:
                return yaml.safe_load(f)
        return {}

    def _load_registry(self) -> Dict:
        roles = {}
        roles_dir = self.config_root / "registry" / "roles"
        if not roles_dir.exists():
            return roles
        for dept_dir in roles_dir.iterdir():
            if dept_dir.is_dir():
                dept = dept_dir.name
                roles[dept] = []
                for role_file in dept_dir.glob("*.md"):
                    roles[dept].append(role_file.stem)
        return roles

    def _restore_goals_from_memory(self) -> None:
        goal_memories = self.memory.get_active_goals()
        for gm in goal_memories:
            goal = Goal(gm.content)
            goal.status = gm.metadata.get("status", "active")
            self.active_goals[goal.id] = goal

    def receive_goal(
        self, goal_description: str, prompt: str = "", priority: float = 1.0
    ) -> Goal:
        """
        Receive a new abstract goal with optional prompt.

        The goal is a direction ("generate revenue"). Not a task.
        The prompt frames context without prescribing action.
        """
        goal = Goal(goal_description, priority)
        if prompt:
            goal.add_learning(f"Prompt context: {prompt}")
        self.active_goals[goal.id] = goal

        self.memory.remember_goal(goal_description, status="active")
        self.register_thread(goal.id, {"type": "goal", "description": goal_description})

        self.consciousness.think(
            f"New goal received: {goal_description}",
            {"goal_id": goal.id, "prompt": prompt[:100] if prompt else "none"},
        )

        return goal

    def reason(self, goal: Goal) -> List[Dict[str, Any]]:
        """
        Reason about how to achieve a goal.

        1. Consult memory for relevant patterns, past attempts, lessons
        2. Generate hypotheses from what we know
        3. Return hypotheses for Scout to explore
        """
        self.consciousness.think(f"Reasoning about goal: {goal.description}")

        # Consult memory
        tags = self._extract_tags(goal.description)
        self.consciousness.remember(f"Searching memory with tags: {tags[:5]}", "recall")

        relevant_memories = self.memory.recall(tags=tags, min_confidence=0.2, limit=20)

        patterns = [
            m for m in relevant_memories if m.category == MemoryCategory.PATTERN
        ]
        lessons = [m for m in relevant_memories if m.category == MemoryCategory.LESSON]
        opportunities = [
            m for m in relevant_memories if m.category == MemoryCategory.OPPORTUNITY
        ]
        failures = [
            m for m in relevant_memories if m.category == MemoryCategory.FAILURE
        ]

        self.consciousness.observe(
            f"Memory returned: {len(patterns)} patterns, {len(lessons)} lessons, "
            f"{len(opportunities)} opportunities, {len(failures)} failures"
        )

        hypotheses = []

        # Generate from opportunities we've discovered
        for opp in opportunities[:3]:
            h_id = goal.add_hypothesis(
                f"Explore known opportunity: {opp.content[:80]}",
                f"Memory suggests this exists (confidence: {opp.confidence:.2f})",
            )
            hypotheses.append(
                {"id": h_id, "source": "memory_opportunity", "content": opp.content}
            )

        # Generate from patterns we've recognized
        for pattern in patterns[:2]:
            h_id = goal.add_hypothesis(
                f"Apply known pattern: {pattern.content[:80]}",
                f"Observed {pattern.reinforced_count} times",
            )
            hypotheses.append(
                {"id": h_id, "source": "memory_pattern", "content": pattern.content}
            )

        # Learn from failures
        for failure in failures[:2]:
            h_id = goal.add_hypothesis(
                f"Avoid known failure: {failure.content[:80]}",
                f"This failed before — try different approach",
            )
            hypotheses.append(
                {"id": h_id, "source": "memory_failure", "content": failure.content}
            )

        # Always have an exploration hypothesis
        if not hypotheses or goal.confidence < 0.5:
            h_id = goal.add_hypothesis(
                "Explore uncharted territory",
                "Need new data — current knowledge insufficient",
            )
            hypotheses.append({"id": h_id, "source": "exploration"})

        for h in hypotheses:
            self.consciousness.hypothesize(h["content"][:80], f"source: {h['source']}")

        self.consciousness.decide(
            f"Generated {len(hypotheses)} hypotheses",
            f"Confidence: {goal.confidence:.2f}",
        )

        return hypotheses

    def evaluate_exploration(self, goal: Goal, findings: List[Dict[str, Any]]) -> None:
        """Evaluate Scout's findings. Store in memory. Update confidence."""
        for finding in findings:
            ftype = finding.get("type", "unknown")
            content = finding.get("description", finding.get("content", ""))

            if ftype == "opportunity":
                self.memory.remember_opportunity(content, tags=finding.get("tags", []))
                goal.add_learning(f"Discovered opportunity: {content[:60]}")
                self.consciousness.observe(f"New opportunity stored: {content[:60]}")

            elif ftype == "pattern":
                self.memory.remember_pattern(
                    content, evidence=finding.get("evidence", "")
                )
                self.consciousness.observe(f"New pattern stored: {content[:60]}")

            elif ftype == "lesson":
                self.memory.remember_lesson(content)
                self.consciousness.observe(f"New lesson stored: {content[:60]}")

            elif ftype == "failure":
                self.memory.remember_failure(content)
                self.consciousness.observe(f"Failure stored: {content[:60]}")

        if findings:
            self.consciousness.think(
                f"Evaluated {len(findings)} findings from exploration"
            )

    def decide_action(self, goal: Goal) -> Dict[str, Any]:
        """Decide next action based on confidence."""
        if goal.confidence < 0.3:
            decision = {
                "action": "explore",
                "reason": "Low confidence — need more information",
            }
        elif goal.confidence < 0.7:
            decision = {
                "action": "test",
                "reason": "Moderate confidence — test hypothesis",
            }
        else:
            decision = {
                "action": "execute",
                "reason": "High confidence — execute proven approach",
            }

        self.consciousness.decide(decision["action"], decision["reason"])
        return decision

    def get_model_for_task(self, task_type: str) -> str:
        matrix = self.models.get("task_matrix", {})
        task = matrix.get(task_type, matrix.get("research"))
        if task:
            return task.get("primary", "xiaomi/mimo-v2-omni:free")
        return "xiaomi/mimo-v2-omni:free"

    def find_agent_role(self, capability: str) -> Optional[Dict]:
        for dept, roles in self.registry.items():
            for role in roles:
                if capability.lower() in role.lower():
                    return {"department": dept, "role": role}
        return None

    def register_thread(self, thread_id: str, metadata: Dict[str, Any]) -> None:
        self.threads[thread_id] = {
            "id": thread_id,
            "registered_at": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata,
            "status": "active",
            "last_activity": datetime.now(timezone.utc).isoformat(),
        }

    def register_connection(
        self, conn_id: str, conn_type: str, metadata: Dict = None
    ) -> None:
        self.connections[conn_id] = {
            "id": conn_id,
            "type": conn_type,
            "registered_at": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
            "status": "connected",
            "last_heartbeat": datetime.now(timezone.utc).isoformat(),
        }

    def queue_request(self, request: Dict[str, Any]) -> str:
        request_id = str(uuid.uuid4())[:8]
        request["id"] = request_id
        request["queued_at"] = datetime.now(timezone.utc).isoformat()
        request["status"] = "queued"
        self._request_queue.append(request)
        return request_id

    def get_pending_requests(self) -> List[Dict[str, Any]]:
        return [r for r in self._request_queue if r.get("status") == "queued"]

    def dispatch_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        for req in self._request_queue:
            if req["id"] == request_id:
                req["status"] = "dispatched"
                req["dispatched_at"] = datetime.now(timezone.utc).isoformat()
                return req
        return None

    def get_thread_health(self) -> Dict[str, Any]:
        active = sum(1 for t in self.threads.values() if t["status"] == "active")
        conns = sum(1 for c in self.connections.values() if c["status"] == "connected")
        pending = len(self.get_pending_requests())
        return {
            "active_threads": active,
            "total_threads": len(self.threads),
            "active_connections": conns,
            "pending_requests": pending,
            "active_goals": len(self.active_goals),
            "healthy": pending < 100 and active > 0,
        }

    def get_colony_status(self) -> Dict[str, Any]:
        return {
            "mycelium": {
                "status": "active",
                "model": self.get_model_for_task("reasoning"),
                "active_goals": len(self.active_goals),
            },
            "memory": self.memory.get_stats(),
            "threads": self.get_thread_health(),
            "consciousness_entries": len(self.consciousness.entries),
        }

    def get_stream_of_consciousness(self, count: int = 20) -> List[Dict[str, Any]]:
        """Get recent stream of consciousness entries — watch it think."""
        return self.consciousness.get_recent(count)

    def _extract_tags(self, text: str) -> List[str]:
        words = text.lower().split()
        stop = {
            "the",
            "a",
            "an",
            "is",
            "are",
            "was",
            "were",
            "to",
            "of",
            "and",
            "in",
            "for",
            "on",
            "with",
        }
        return [w for w in words if len(w) > 3 and w not in stop][:10]

    def persist(self) -> None:
        self.memory.save()
