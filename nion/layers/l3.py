"""L3 execution layer — domain agents and cross-cutting agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Mapping

from nion.enums import CrossCuttingAgentId, L3AgentId


@dataclass(frozen=True)
class AgentResult:
    """Structured output from an L3 (or cross-cutting) agent run."""

    status: str
    lines: tuple[str, ...]


class BaseTaskAgent(ABC):
    """Shared execution contract; not a visibility boundary by itself."""

    @abstractmethod
    def run(self, payload: Mapping[str, Any]) -> AgentResult:
        """Execute the task and return a result snapshot."""


class DomainL3Agent(BaseTaskAgent):
    """
    Domain-scoped L3 agent.

    Must only be invoked by the owning L2 coordinator (or tests).
    L1 must never receive a reference to this type.
    """

    def __init__(self, agent_id: L3AgentId) -> None:
        self._id = agent_id

    @property
    def agent_id(self) -> L3AgentId:
        return self._id


class CrossCuttingAgent(BaseTaskAgent):
    """
    Cross-cutting agent (e.g. knowledge_retrieval, evaluation).

    Callable from L1 and from L2; distinct from domain L3 agents in visibility rules.
    """

    def __init__(self, agent_id: CrossCuttingAgentId) -> None:
        self._id = agent_id

    @property
    def agent_id(self) -> CrossCuttingAgentId:
        return self._id


class FunctionDomainL3Agent(DomainL3Agent):
    """Domain L3 agent backed by a plain Python callable (no heavy frameworks)."""

    def __init__(
        self,
        agent_id: L3AgentId,
        fn: Callable[[Mapping[str, Any]], AgentResult],
    ) -> None:
        super().__init__(agent_id)
        self._fn = fn

    def run(self, payload: Mapping[str, Any]) -> AgentResult:
        return self._fn(payload)


class FunctionCrossCuttingAgent(CrossCuttingAgent):
    """Cross-cutting agent backed by a plain Python callable."""

    def __init__(
        self,
        agent_id: CrossCuttingAgentId,
        fn: Callable[[Mapping[str, Any]], AgentResult],
    ) -> None:
        super().__init__(agent_id)
        self._fn = fn

    def run(self, payload: Mapping[str, Any]) -> AgentResult:
        return self._fn(payload)
