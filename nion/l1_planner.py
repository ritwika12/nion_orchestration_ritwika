"""LLM-backed planning: map an inbound message to L1 tasks (L2 / cross-cutting only)."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from typing import Any, Protocol, runtime_checkable

from nion.enums import CrossCuttingAgentId, L2Domain
from nion.errors import L1AnalysisError
from nion.l1_types import InboundMessage, L1PlanTask, resolve_plan_target


@runtime_checkable
class L1TaskPlanner(Protocol):
    """Produces L1 plan tasks using an LLM (or test double)."""

    def plan(
        self,
        message: InboundMessage,
        *,
        available_l2: frozenset[L2Domain],
        available_cc: frozenset[CrossCuttingAgentId],
    ) -> list[L1PlanTask]:
        ...


_SYSTEM_PROMPT = """You are the L1 orchestration planner for Nion (AI program manager).

From the user's message, identify:
- Action items, commitments, or follow-ups
- Risks, issues, or decisions (or need to track them)
- Questions, status requests, or communication needs
- Whether project/stakeholder context is likely needed before answering
- Whether outputs should be validated before delivery

Output ONLY valid JSON with this shape (no markdown):
{
  "tasks": [
    {
      "task_id": "TASK-001",
      "target": "<exactly one target string from the allowed list below>",
      "purpose": "short imperative description of why this task exists",
      "depends_on": ["TASK-000"]
    }
  ]
}

Rules:
- Use task_id like TASK-001, TASK-002, incrementing. First tasks may use empty depends_on [].
- If task B needs results from tasks A1, A2, list their task_ids in depends_on.
- Assign each task to exactly ONE target from the allowed list.

Target semantics (pick the best fit):
- TRACKING_EXECUTION: extract/track action items, risks, issues, decisions; status of work items.
- COMMUNICATION_COLLABORATION: answer questions, Q&A, reports, messaging, meeting/minutes-style content.
- LEARNING_IMPROVEMENT: user is giving explicit instructions, SOPs, or rules to remember.
- knowledge_retrieval: need database/project/stakeholder/historical context (cross-cutting).
- evaluation: validate tone, completeness, or accuracy before delivery (cross-cutting).

Keep tasks minimal but complete for the message. If the message is ambiguous, still propose reasonable tasks (e.g. clarify via COMMUNICATION_COLLABORATION plus knowledge_retrieval).
"""


def _allowed_targets_json(
    available_l2: frozenset[L2Domain], available_cc: frozenset[CrossCuttingAgentId]
) -> str:
    parts = [d.value for d in sorted(available_l2, key=lambda x: x.value)]
    parts += [c.value for c in sorted(available_cc, key=lambda x: x.value)]
    return json.dumps(parts)


def _extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    if not text:
        raise L1AnalysisError("Empty LLM response")
    # Allow optional ```json fences
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", text)
    if fence:
        text = fence.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise L1AnalysisError(f"Invalid JSON from LLM: {e}") from e
    if not isinstance(data, dict):
        raise L1AnalysisError("LLM JSON root must be an object")
    return data


def parse_llm_tasks_to_plan(
    data: dict[str, Any],
    *,
    available_l2: frozenset[L2Domain],
    available_cc: frozenset[CrossCuttingAgentId],
) -> list[L1PlanTask]:
    raw_tasks = data.get("tasks")
    if not isinstance(raw_tasks, list):
        raise L1AnalysisError('Expected "tasks" array in LLM JSON')
    out: list[L1PlanTask] = []
    seen_ids: set[str] = set()
    for i, item in enumerate(raw_tasks):
        if not isinstance(item, Mapping):
            continue
        tid = str(item.get("task_id") or f"TASK-{i + 1:03d}").strip()
        if tid in seen_ids:
            tid = f"{tid}-dup-{i}"
        seen_ids.add(tid)
        purpose = str(item.get("purpose") or "").strip() or "Unspecified purpose"
        target_raw = str(item.get("target") or "").strip()
        resolved = resolve_plan_target(target_raw)
        if resolved is None:
            continue
        if isinstance(resolved, L2Domain) and resolved not in available_l2:
            continue
        if isinstance(resolved, CrossCuttingAgentId) and resolved not in available_cc:
            continue
        dep_raw = item.get("depends_on")
        deps: list[str] = []
        if isinstance(dep_raw, list):
            for x in dep_raw:
                deps.append(str(x).strip())
        elif dep_raw is not None:
            deps.append(str(dep_raw).strip())
        out.append(
            L1PlanTask(
                task_id=tid,
                target=resolved,
                purpose=purpose,
                depends_on=tuple(d for d in deps if d),
            )
        )
    return out


class OpenAIL1TaskPlanner:
    """
    Calls OpenAI Chat Completions with JSON-oriented output and maps to `L1PlanTask`.

    Requires: `pip install openai`, env `OPENAI_API_KEY`. Optional: `OPENAI_MODEL` (default `gpt-4o-mini`).
    """

    def __init__(self, *, model: str | None = None, api_key: str | None = None) -> None:
        self._model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")

    def plan(
        self,
        message: InboundMessage,
        *,
        available_l2: frozenset[L2Domain],
        available_cc: frozenset[CrossCuttingAgentId],
    ) -> list[L1PlanTask]:
        if not self._api_key:
            raise L1AnalysisError(
                "OPENAI_API_KEY is not set (or pass api_key= to OpenAIL1TaskPlanner)"
            )
        try:
            from openai import OpenAI
        except ImportError as e:
            raise L1AnalysisError(
                "The 'openai' package is required for OpenAIL1TaskPlanner. "
                "Install with: pip install openai"
            ) from e

        client = OpenAI(api_key=self._api_key)
        allowed = _allowed_targets_json(available_l2, available_cc)
        user_blob = {
            "message_id": message.message_id,
            "source": message.source,
            "sender": {"name": message.sender_name, "role": message.sender_role},
            "content": message.content,
            "project": message.project,
            "allowed_targets": json.loads(allowed),
        }
        user_prompt = (
            "Allowed target strings (use exact spelling):\n"
            f"{allowed}\n\n"
            "Message to analyze (JSON):\n"
            f"{json.dumps(user_blob, ensure_ascii=False)}"
        )

        resp = client.chat.completions.create(
            model=self._model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        choice = resp.choices[0].message.content
        if not choice:
            raise L1AnalysisError("Empty message content from OpenAI")
        data = _extract_json_object(choice)
        tasks = parse_llm_tasks_to_plan(
            data, available_l2=available_l2, available_cc=available_cc
        )
        if not tasks:
            raise L1AnalysisError(
                "LLM returned no usable tasks for registered L2/cross-cutting targets"
            )
        return tasks


class HeuristicL1TaskPlanner:
    """
    Rule-based L1 planner (no LLM). Suitable for local/dev when no API key is set.

    Produces a small task list with linear dependencies where helpful.
    """

    def plan(
        self,
        message: InboundMessage,
        *,
        available_l2: frozenset[L2Domain],
        available_cc: frozenset[CrossCuttingAgentId],
    ) -> list[L1PlanTask]:
        content = (message.content or "").lower()
        purpose_hints = content
        tasks: list[L1PlanTask] = []
        n = 1

        def next_id() -> str:
            nonlocal n
            tid = f"TASK-{n:03d}"
            n += 1
            return tid

        last_ids: list[str] = []

        def append_task(
            target: L2Domain | CrossCuttingAgentId, purpose: str
        ) -> None:
            nonlocal last_ids
            if isinstance(target, L2Domain) and target not in available_l2:
                return
            if isinstance(target, CrossCuttingAgentId) and target not in available_cc:
                return
            tid = next_id()
            deps = tuple(last_ids)
            tasks.append(L1PlanTask(tid, target, purpose, deps))
            last_ids = [tid]

        want_knowledge = any(
            x in content
            for x in (
                "?",
                "what",
                "status",
                "when",
                "who",
                "why",
                "how",
                "context",
                "project",
            )
        )
        if want_knowledge and CrossCuttingAgentId.KNOWLEDGE_RETRIEVAL in available_cc:
            append_task(
                CrossCuttingAgentId.KNOWLEDGE_RETRIEVAL,
                "Retrieve project and stakeholder context",
            )

        tracking_hit = any(
            k in purpose_hints
            for k in (
                "action",
                "risk",
                "issue",
                "decision",
                "block",
                "deadline",
                "track",
                "escalat",
            )
        )
        if tracking_hit and L2Domain.TRACKING_EXECUTION in available_l2:
            append_task(
                L2Domain.TRACKING_EXECUTION,
                "Extract and track execution items (actions, risks, issues, decisions)",
            )

        comm_hit = (
            "?" in message.content
            or any(k in content for k in ("email", "slack", "report", "respond", "answer"))
            or "meeting" in content
        )
        if comm_hit and L2Domain.COMMUNICATION_COLLABORATION in available_l2:
            append_task(
                L2Domain.COMMUNICATION_COLLABORATION,
                "Collaboration: Q&A, reporting, or delivery as needed",
            )

        learn_hit = any(
            k in content for k in ("always", "must", "sop", "rule", "instruction", "from now")
        )
        if learn_hit and L2Domain.LEARNING_IMPROVEMENT in available_l2:
            append_task(
                L2Domain.LEARNING_IMPROVEMENT,
                "Capture explicit instructions or process updates",
            )

        if CrossCuttingAgentId.EVALUATION in available_cc and len(tasks) > 0:
            append_task(
                CrossCuttingAgentId.EVALUATION,
                "Evaluate outputs for completeness and tone before delivery",
            )

        if not tasks:
            if L2Domain.COMMUNICATION_COLLABORATION in available_l2:
                append_task(
                    L2Domain.COMMUNICATION_COLLABORATION,
                    "Process inbound message and respond appropriately",
                )
            elif L2Domain.TRACKING_EXECUTION in available_l2:
                append_task(
                    L2Domain.TRACKING_EXECUTION,
                    "Analyze message for trackable items",
                )

        return tasks
