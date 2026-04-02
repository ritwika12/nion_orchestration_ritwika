"""FastAPI entrypoint — thin transport layer over domain + application services."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as orchestration_router

_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Nion Orchestration API",
        version="0.1.0",
        description=(
            "L1 plans only; L2 coordinates domain L3; cross-cutting via L1. "
            "No direct L1→L3 calls."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def root_redirect() -> RedirectResponse:
        return RedirectResponse(url="/ui/")

    app.include_router(orchestration_router, prefix="/v1")

    if _STATIC_DIR.is_dir():
        app.mount(
            "/ui",
            StaticFiles(directory=str(_STATIC_DIR), html=True),
            name="ui",
        )

    return app


app = create_app()
