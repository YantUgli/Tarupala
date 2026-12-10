"""FastAPI application. Routers live under /api/v1 (contract `servers`)."""

from fastapi import FastAPI

from app.logging_setup import setup_logging
from app.problems import install_problem_handlers
from app.routers import health

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Tarupala API",
        version="1.0.0",
        docs_url=f"{API_PREFIX}/docs",
        openapi_url=f"{API_PREFIX}/openapi.json",
        redoc_url=None,
    )
    install_problem_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    return app


setup_logging()
app = create_app()
