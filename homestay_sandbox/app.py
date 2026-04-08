from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from homestay_sandbox.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    @app.get("/discover", response_class=HTMLResponse)
    def discover() -> str:
        return "<html><body><h1>Homestay Support Sandbox</h1></body></html>"

    return app
