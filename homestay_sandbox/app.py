from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from typing import Optional

from homestay_sandbox.config import get_settings
from homestay_sandbox.api_models import build_api_error_response
from homestay_sandbox.database import initialize_database
from homestay_sandbox.repositories import SandboxRepository
from homestay_sandbox.routers.api_v1 import router as api_v1_router
from homestay_sandbox.routers.html import router as html_router
from homestay_sandbox.services.action_simulator import ActionSimulator
from homestay_sandbox.services.reply_engine import ReplyEngine
from homestay_sandbox.services.scenario_service import ScenarioService
from homestay_sandbox.services.slack_service import SlackMessageHandler
from homestay_sandbox.services.trace import get_trace_id, trace_middleware

try:
    from slack_bolt import App as SlackApp
    from slack_bolt.adapter.fastapi import SlackRequestHandler
except Exception:  # pragma: no cover - keeps app import-safe if Slack Bolt is absent
    SlackApp = None
    SlackRequestHandler = None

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
    mount_slack(app, settings)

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


def mount_slack(app: FastAPI, settings) -> None:
    if not settings.slack_bot_token or not settings.slack_signing_secret:
        return
    if SlackApp is None or SlackRequestHandler is None:
        return

    slack_app = SlackApp(
        token=settings.slack_bot_token,
        signing_secret=settings.slack_signing_secret,
        token_verification_enabled=False,
    )
    slack_handler = SlackRequestHandler(slack_app)
    scenario_service = ScenarioService(app.state.repository, ActionSimulator())
    reply_engine = ReplyEngine(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
    )
    message_handler = SlackMessageHandler(
        scenario_service=scenario_service,
        reply_engine=reply_engine,
    )

    @slack_app.event("message")
    def handle_message_events(body, say):
        event = body.get("event", {})
        if event.get("subtype"):
            return
        reply = message_handler.handle_event(
            slack_identity=event.get("user", ""),
            text=event.get("text", ""),
            event_key=_slack_event_key(body, event),
        )
        if reply:
            say(reply)

    @app.post("/slack/events")
    async def slack_events(request: Request):
        return await slack_handler.handle(request)


def _slack_event_key(body, event) -> Optional[str]:
    event_id = body.get("event_id")
    if event_id:
        return str(event_id)

    channel = event.get("channel")
    user = event.get("user")
    ts = event.get("ts")
    text = event.get("text")
    if channel and user and ts and text is not None:
        return "{0}:{1}:{2}:{3}".format(channel, user, ts, text)
    return None
