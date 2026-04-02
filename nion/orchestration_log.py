"""Structured logs for formatting the NION ORCHESTRATION MAP output."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union

from nion.enums import CrossCuttingAgentId, L2Domain, L3AgentId
from nion.l1_types import L1PlanTask


@dataclass(frozen=True)
class L3RunLog:
    """One L3 execution under an L2 branch."""

    sub_task_id: str
    agent: str
    status: str = "COMPLETED"
    output_lines: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_l3_agent(
        cls,
        sub_task_id: str,
        agent_id: L3AgentId,
        *,
        status: str = "COMPLETED",
        output_lines: tuple[str, ...] = (),
    ) -> L3RunLog:
        return cls(
            sub_task_id=sub_task_id,
            agent=agent_id.value,
            status=status,
            output_lines=output_lines,
        )


@dataclass(frozen=True)
class L2ExecutionLog:
    """L2 coordinator execution: one L1 task id, domain, and ordered L3 runs."""

    l1_task_id: str
    domain: L2Domain
    l3_runs: tuple[L3RunLog, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class CrossCuttingRunLog:
    """Cross-cutting agent invoked from L1 (or shown at L1 plan level)."""

    l1_task_id: str
    agent: str
    status: str = "COMPLETED"
    output_lines: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_cross_cutting(
        cls,
        l1_task_id: str,
        agent_id: CrossCuttingAgentId,
        *,
        status: str = "COMPLETED",
        output_lines: tuple[str, ...] = (),
    ) -> CrossCuttingRunLog:
        return cls(
            l1_task_id=l1_task_id,
            agent=agent_id.value,
            status=status,
            output_lines=output_lines,
        )


ExecutionLogEntry = Union[L2ExecutionLog, CrossCuttingRunLog]
