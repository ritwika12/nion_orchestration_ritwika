"""Compose L1 planning + execution + orchestration map formatting."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nion.enums import L2Domain, L3AgentId
from nion.l1_types import inbound_message_from_mapping
from nion.layers.l1 import L1Orchestrator
from nion.orchestration_map import OrchestrationReport, format_nion_orchestration_map

from app.services.execution_service import execute_plan


class OrchestrationService:
    """Application service: JSON in → orchestration map text out."""

    def __init__(
        self,
        l1: L1Orchestrator,
        domain_l3_registered: Mapping[L2Domain, frozenset[L3AgentId]],
    ) -> None:
        self._l1 = l1
        self._domain_l3_registered = dict(domain_l3_registered)

    def run(self, message: Mapping[str, Any]) -> str:
        inbound = inbound_message_from_mapping(message)
        plan = self._l1.analyze_message(message)
        execution = execute_plan(
            self._l1,
            plan,
            inbound,
            domain_l3_registered=self._domain_l3_registered,
        )
        report = OrchestrationReport(
            message=inbound,
            l1_plan=tuple(plan),
            execution=execution,
        )
        return format_nion_orchestration_map(report)
