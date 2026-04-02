"""Format L1 / L2 / L3 execution logs as the NION ORCHESTRATION MAP (assessment_rules.md)."""

from __future__ import annotations

from dataclasses import dataclass

from nion.enums import CrossCuttingAgentId, L2Domain
from nion.l1_types import InboundMessage, L1PlanTask
from nion.orchestration_log import CrossCuttingRunLog, ExecutionLogEntry, L2ExecutionLog

MAP_WIDTH = 70
MAP_SEPARATOR = "=" * MAP_WIDTH


@dataclass(frozen=True)
class OrchestrationReport:
    """Everything needed to render the orchestration map."""

    message: InboundMessage
    l1_plan: tuple[L1PlanTask, ...]
    execution: tuple[ExecutionLogEntry, ...]


def _l1_plan_line(task: L1PlanTask) -> str:
    if isinstance(task.target, L2Domain):
        return f"[{task.task_id}] L2:{task.target.value}"
    return f"[{task.task_id}] L3:{task.target.value}"


def _format_l1_plan(tasks: tuple[L1PlanTask, ...]) -> str:
    blocks: list[str] = []
    for t in tasks:
        lines = [_l1_plan_line(t), f"Purpose: {t.purpose}"]
        if t.depends_on:
            lines.append(f"Depends On: {', '.join(t.depends_on)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _format_l2_block(entry: L2ExecutionLog) -> str:
    parts: list[str] = [f"[{entry.l1_task_id}] L2:{entry.domain.value}"]
    if not entry.l3_runs:
        return "\n".join(parts)
    for run in entry.l3_runs:
        parts.append(f" └─▶ [{run.sub_task_id}] L3:{run.agent}")
        parts.append("")
        parts.append(f"Status: {run.status}")
        parts.append("Output:")
        for line in run.output_lines:
            parts.append(f"• {line}")
    return "\n".join(parts).rstrip()


def _format_cross_cutting(entry: CrossCuttingRunLog) -> str:
    parts = [
        f"[{entry.l1_task_id}] L3:{entry.agent} (Cross-Cutting)",
        "",
        f"Status: {entry.status}",
        "Output:",
    ]
    for line in entry.output_lines:
        parts.append(f"• {line}")
    return "\n".join(parts).rstrip()


def _format_execution(entries: tuple[ExecutionLogEntry, ...]) -> str:
    blocks: list[str] = []
    for e in entries:
        if isinstance(e, L2ExecutionLog):
            blocks.append(_format_l2_block(e))
        else:
            blocks.append(_format_cross_cutting(e))
    return "\n\n".join(blocks)


def _project_line(project: str | None) -> str:
    if project is None:
        return "Project: null"
    return f"Project: {project}"


def format_nion_orchestration_map(report: OrchestrationReport) -> str:
    """
    Build the full NION ORCHESTRATION MAP string (assessment expected output).

    Uses 70-column ``=`` separators, L1 plan with ``[TASK] L2:`` / ``[TASK] L3:`` lines,
    L2/L3 execution with `` └─▶ `` tree lines, and cross-cutting blocks with
    ``(Cross-Cutting)``.
    """
    header = (
        f"{MAP_SEPARATOR}\n"
        f"NION ORCHESTRATION MAP\n"
        f"{MAP_SEPARATOR}\n"
        f"\n"
        f"Message: {report.message.message_id}\n"
        f"From: {report.message.sender_name} ({report.message.sender_role})\n"
        f"{_project_line(report.message.project)}\n"
        f"\n"
        f"{MAP_SEPARATOR}\n"
        f"L1 PLAN\n"
        f"{MAP_SEPARATOR}\n"
        f"\n"
        f"{_format_l1_plan(report.l1_plan)}\n"
        f"\n"
        f"{MAP_SEPARATOR}\n"
        f"L2/L3 EXECUTION\n"
        f"{MAP_SEPARATOR}\n"
        f"\n"
        f"{_format_execution(report.execution)}\n"
        f"\n"
        f"{MAP_SEPARATOR}\n"
    )
    return header


def print_nion_orchestration_map(report: OrchestrationReport) -> None:
    """Print ``format_nion_orchestration_map(report)`` to stdout with no extra newline."""
    print(format_nion_orchestration_map(report), end="")
