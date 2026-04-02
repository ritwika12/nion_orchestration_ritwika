"""L1 orchestrator — sees L2 coordinators and cross-cutting agents only."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Mapping

from nion.enums import CrossCuttingAgentId, L2Domain
from nion.errors import NionOrchestrationError, UnknownAgentError
from nion.l1_planner import L1TaskPlanner
from nion.l1_types import InboundMessage, L1PlanTask, inbound_message_from_mapping
from nion.layers.l3 import AgentResult, CrossCuttingAgent

if TYPE_CHECKING:
    from nion.layers.l2 import L2Coordinator

# L1 must not import L3AgentId or DomainL3Agent for runtime use — no direct L3 domain access.


class L1Orchestrator:
    """
    Top-level orchestration layer.

    Visibility (enforced by API surface):
    - May delegate work to `L2Coordinator` instances by `L2Domain`.
    - May invoke `CrossCuttingAgent` instances (knowledge_retrieval, evaluation).
    - Does not accept, store, or expose domain `L3AgentId` or `DomainL3Agent`.
    """

    def __init__(
        self,
        l2: Mapping[L2Domain, L2Coordinator],
        cross_cutting: Mapping[CrossCuttingAgentId, CrossCuttingAgent],
        *,
        task_planner: L1TaskPlanner | None = None,
    ) -> None:
        self._l2 = dict(l2)
        self._cross_cutting = dict(cross_cutting)
        self._task_planner = task_planner

    def delegate_to_l2(self, domain: L2Domain) -> L2Coordinator:
        """Return the L2 coordinator for a domain (L1's only path to domain work)."""
        coord = self._l2.get(domain)
        if coord is None:
            raise UnknownAgentError(f"No L2 coordinator registered for domain {domain!r}")
        return coord

    def invoke_cross_cutting(
        self, agent_id: CrossCuttingAgentId, payload: Mapping[str, Any]
    ) -> AgentResult:
        """Invoke a cross-cutting agent directly from L1."""
        agent = self._cross_cutting.get(agent_id)
        if agent is None:
            raise UnknownAgentError(f"Cross-cutting agent {agent_id!r} not registered")
        return agent.run(payload)

    @property
    def l2_domains(self) -> frozenset[L2Domain]:
        return frozenset(self._l2.keys())

    @property
    def cross_cutting_ids(self) -> frozenset[CrossCuttingAgentId]:
        return frozenset(self._cross_cutting.keys())

    def analyze_message(self, message: Mapping[str, Any]) -> list[L1PlanTask]:
        """
        Parse orchestration JSON, call the LLM planner, and return L1 tasks.

        Each task targets an L2 domain or a cross-cutting agent only (never domain L3).
        Requires ``task_planner`` (e.g. ``OpenAIL1TaskPlanner``) at construction.
        """
        if self._task_planner is None:
            raise NionOrchestrationError(
                "analyze_message requires task_planner=... when constructing L1Orchestrator"
            )
        inbound: InboundMessage = inbound_message_from_mapping(message)
        return self._task_planner.plan(
            inbound,
            available_l2=self.l2_domains,
            available_cc=self.cross_cutting_ids,
        )
