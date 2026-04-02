"""FastAPI dependency providers."""

from __future__ import annotations

from functools import lru_cache

from app.services.orchestration_service import OrchestrationService
from app.wiring import build_orchestration_service


@lru_cache
def get_orchestration_service() -> OrchestrationService:
    """Singleton orchestration service (wires L1/L2/L3 once per process)."""
    return build_orchestration_service()
