"""L2 coordinator — sees domain L3 agents and cross-cutting agents only for its domain + shared cross-cutting."""

from __future__ import annotations

from typing import Any, Mapping

from nion.enums import CrossCuttingAgentId, L2Domain, L3AgentId, l3_agents_for_domain
from nion.errors import UnknownAgentError, VisibilityViolationError
from nion.layers.l3 import AgentResult, CrossCuttingAgent, DomainL3Agent


class L2Coordinator:
    """
    Coordinates L3 agents for a single L2 domain.

    Visibility:
    - May invoke only L3 agents registered for this domain.
    - May invoke cross-cutting agents supplied at construction.
    - Does not expose other L2 domains' L3 agents.
    """

    def __init__(
        self,
        domain: L2Domain,
        domain_l3: Mapping[L3AgentId, DomainL3Agent],
        cross_cutting: Mapping[CrossCuttingAgentId, CrossCuttingAgent],
    ) -> None:
        self._domain = domain
        self._cross_cutting = dict(cross_cutting)
        allowed = l3_agents_for_domain(domain)
        for aid, agent in domain_l3.items():
            if aid not in allowed:
                raise VisibilityViolationError(
                    f"L3 agent {aid!r} is not allowed under L2 domain {domain!r}"
                )
            if agent.agent_id != aid:
                raise ValueError("DomainL3Agent.agent_id must match map key")
        self._domain_l3 = dict(domain_l3)

    @property
    def domain(self) -> L2Domain:
        return self._domain

    def run_domain_l3(self, agent_id: L3AgentId, payload: Mapping[str, Any]) -> AgentResult:
        if agent_id not in l3_agents_for_domain(self._domain):
            raise VisibilityViolationError(
                f"L2 {self._domain!r} cannot run domain L3 {agent_id!r}"
            )
        agent = self._domain_l3.get(agent_id)
        if agent is None:
            raise UnknownAgentError(f"No domain L3 agent {agent_id!r} for {self._domain!r}")
        return agent.run(payload)

    def run_cross_cutting(
        self, agent_id: CrossCuttingAgentId, payload: Mapping[str, Any]
    ) -> AgentResult:
        agent = self._cross_cutting.get(agent_id)
        if agent is None:
            raise UnknownAgentError(f"Cross-cutting agent {agent_id!r} not available")
        return agent.run(payload)
