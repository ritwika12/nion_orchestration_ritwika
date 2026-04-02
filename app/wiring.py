"""Compose L1, three L2 coordinators, L3 function agents, and cross-cutting agents."""

from __future__ import annotations

import os

from nion.enums import CrossCuttingAgentId, L2Domain, L3AgentId, l3_agents_for_domain
from nion.l1_planner import HeuristicL1TaskPlanner, OpenAIL1TaskPlanner
from nion.layers.l1 import L1Orchestrator
from nion.layers.l2 import L2Coordinator
from nion.layers.l3 import FunctionCrossCuttingAgent, FunctionDomainL3Agent

from app.agents.l3_functions import make_cross_cutting_fn, make_domain_fn
from app.services.orchestration_service import OrchestrationService


def _task_planner():
    if os.environ.get("OPENAI_API_KEY"):
        return OpenAIL1TaskPlanner()
    return HeuristicL1TaskPlanner()


def build_cross_cutting_agents() -> dict[CrossCuttingAgentId, FunctionCrossCuttingAgent]:
    return {
        cid: FunctionCrossCuttingAgent(cid, make_cross_cutting_fn(cid))
        for cid in CrossCuttingAgentId
    }


def build_domain_l3_agents(domain: L2Domain) -> dict[L3AgentId, FunctionDomainL3Agent]:
    return {
        aid: FunctionDomainL3Agent(aid, make_domain_fn(aid))
        for aid in l3_agents_for_domain(domain)
    }


def domain_l3_registry() -> dict[L2Domain, frozenset[L3AgentId]]:
    return {d: frozenset(l3_agents_for_domain(d)) for d in L2Domain}


def build_l1_orchestrator() -> L1Orchestrator:
    cc = build_cross_cutting_agents()
    l2: dict[L2Domain, L2Coordinator] = {}
    for d in L2Domain:
        l2[d] = L2Coordinator(d, build_domain_l3_agents(d), cc)
    return L1Orchestrator(l2=l2, cross_cutting=cc, task_planner=_task_planner())


def build_orchestration_service() -> OrchestrationService:
    return OrchestrationService(
        l1=build_l1_orchestrator(),
        domain_l3_registered=domain_l3_registry(),
    )
