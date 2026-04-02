"""Orchestration HTTP routes."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.responses import FileResponse

from app.api.schemas import OrchestrateRequest, OrchestrateResponse
from app.dependencies import get_orchestration_service
from app.services.orchestration_service import OrchestrationService

router = APIRouter(tags=["orchestration"])

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


@router.get(
    "/test-cases",
    summary="Bundled assessment test cases (test_cases.json) for the UI",
)
def test_cases_file() -> FileResponse:
    path = _PROJECT_ROOT / "test_cases.json"
    return FileResponse(path, media_type="application/json; charset=utf-8")


@router.post(
    "/orchestrate",
    response_model=OrchestrateResponse,
    summary="Run L1 plan + L2/L3 execution; return formatted NION ORCHESTRATION MAP",
)
def orchestrate(
    body: OrchestrateRequest,
    svc: Annotated[OrchestrationService, Depends(get_orchestration_service)],
) -> OrchestrateResponse:
    text = svc.run(body.model_dump())
    return OrchestrateResponse(orchestration_map=text, message_id=body.message_id)


@router.post(
    "/orchestrate/raw",
    response_class=Response,
    summary="Same as /orchestrate but returns text/plain only",
)
def orchestrate_raw(
    body: OrchestrateRequest,
    svc: Annotated[OrchestrationService, Depends(get_orchestration_service)],
) -> Response:
    text = svc.run(body.model_dump())
    return Response(content=text, media_type="text/plain; charset=utf-8")
