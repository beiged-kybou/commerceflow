"""Builds the web application.

Run locally with: ``uvicorn commerceflow.main:app``
"""

from pathlib import Path

from fastapi import FastAPI
from prometheus_client import REGISTRY

from commerceflow.api import health
from commerceflow.api.errors import register_error_handlers
from commerceflow.api.middleware import RequestContextMiddleware
from commerceflow.api.v1 import router as v1_router
from commerceflow.core.config import get_settings
from commerceflow.core.logging import configure_logging
from commerceflow.observability.database_collector import DatabaseCollector

# The built web interface. Absent during backend tests and `npm run dev`.
WEB_BUILD_DIRECTORY = Path("web/dist")


def enable_metrics(app: FastAPI) -> None:
    """Expose /metrics, including the figures read from the database."""
    REGISTRY.register(DatabaseCollector())
    app.include_router(health.metrics_router)


def create_app() -> FastAPI:
    """Assemble routes, error handling and middleware."""
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="CommerceFlow API", version="1.0.0")
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(v1_router)
    if settings.metrics_enabled:
        enable_metrics(app)
    return app


app = create_app()
if WEB_BUILD_DIRECTORY.is_dir():
    app.frontend("/", directory=str(WEB_BUILD_DIRECTORY), fallback="index.html")
