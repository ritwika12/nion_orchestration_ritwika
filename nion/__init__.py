"""
Nion Orchestration Engine — layered orchestration with enforced visibility.

L1 may only interact with L2 coordinators and cross-cutting agents.
L2 coordinates domain L3 agents plus cross-cutting agents.
"""

from nion.enums import CrossCuttingAgentId, L2Domain, L3AgentId
from nion.errors import L1AnalysisError
from nion.l1_planner import L1TaskPlanner, OpenAIL1TaskPlanner
from nion.l1_types import InboundMessage, L1PlanTask
from nion.layers.l1 import L1Orchestrator
from nion.layers.l2 import L2Coordinator
from nion.layers.l3 import CrossCuttingAgent, DomainL3Agent
from nion.orchestration_log import (
    CrossCuttingRunLog,
    L2ExecutionLog,
    L3RunLog,
)
from nion.orchestration_map import (
    OrchestrationReport,
    format_nion_orchestration_map,
    print_nion_orchestration_map,
)

__all__ = [
    "CrossCuttingAgent",
    "CrossCuttingAgentId",
    "DomainL3Agent",
    "InboundMessage",
    "L1AnalysisError",
    "L1Orchestrator",
    "L1PlanTask",
    "L1TaskPlanner",
    "L2Coordinator",
    "L2Domain",
    "L3AgentId",
    "OpenAIL1TaskPlanner",
    "OrchestrationReport",
    "CrossCuttingRunLog",
    "L2ExecutionLog",
    "L3RunLog",
    "format_nion_orchestration_map",
    "print_nion_orchestration_map",
]
