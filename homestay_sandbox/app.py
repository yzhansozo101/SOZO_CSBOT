from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError

from homestay_sandbox.config import get_settings
from homestay_sandbox.api_models import build_api_error_response
from homestay_sandbox.database import initialize_database
from homestay_sandbox.repositories import SandboxRepository
from homestay_sandbox.routers.api_v1 import router as api_v1_router
from homestay_sandbox.routers.html import router as html_router
from homestay_sandbox.services.trace import get_trace_id, trace_middleware

PACKAGE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "static"


def create_app() -> FastAPI:
    settings = get_settings()
    initialize_database(settings.database_path)

    app = FastAPI(title=settings.app_name)
    app.state.settings = settings
    app.state.repository = SandboxRepository(settings.database_path)
    app.state.templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    app.state.templates.env.filters["rmb"] = lambda cents: f"¥{cents // 100:,}"

    app.middleware("http")(trace_middleware)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.include_router(html_router)
    app.include_router(api_v1_router)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        trace_id = get_trace_id(request)
        if request.url.path.startswith("/api/v1"):
            return JSONResponse(
                status_code=exc.status_code,
                content=build_api_error_response(
                    code="not_found" if exc.status_code == 404 else "http_error",
                    message=str(exc.detail),
                    trace_id=trace_id,
                ).model_dump(),
            )
        return HTMLResponse(
            status_code=exc.status_code,
            content=(
                "<!doctype html><html><head><title>Homestay Support Sandbox</title>"
                "<meta charset='utf-8'></head><body>"
                "<main style='font-family:Georgia,serif;padding:3rem;'>"
                "<h1>Page unavailable</h1>"
                "<p>The demo page could not be found.</p>"
                "</main></body></html>"
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        trace_id = get_trace_id(request)
        if request.url.path.startswith("/api/v1"):
            return JSONResponse(
                status_code=422,
                content=build_api_error_response(
                    code="validation_error",
                    message="Request validation failed",
                    trace_id=trace_id,
                    details={"errors": exc.errors()},
                ).model_dump(),
            )
        return HTMLResponse(
            status_code=422,
            content=(
                "<!doctype html><html><head><title>Homestay Support Sandbox</title>"
                "<meta charset='utf-8'></head><body>"
                "<main style='font-family:Georgia,serif;padding:3rem;'>"
                "<h1>Request validation failed</h1>"
                "</main></body></html>"
            ),
        )

    return app
