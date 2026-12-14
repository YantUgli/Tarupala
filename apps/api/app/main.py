"""FastAPI application. Routers live under /api/v1 (contract `servers`)."""

from fastapi import Depends, FastAPI

from app.logging_setup import setup_logging
from app.problems import install_problem_handlers
from app.routers import auth, dashboard, demo, field, follow_up, health, ingest, master_data, reports, system
from app.routers.deps import API_PREFIX, require_access


def create_app() -> FastAPI:
    app = FastAPI(
        title="Tarupala API",
        version="1.0.2",
        docs_url=f"{API_PREFIX}/docs",
        openapi_url=f"{API_PREFIX}/openapi.json",
        redoc_url=None,
        # Role guard on every route (K33): roles come from the contract's x-roles of the matched operation.
        dependencies=[Depends(require_access)],
    )
    install_problem_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(master_data.router, prefix=API_PREFIX)
    app.include_router(ingest.router, prefix=API_PREFIX)
    app.include_router(demo.router, prefix=API_PREFIX)
    app.include_router(dashboard.router, prefix=API_PREFIX)
    app.include_router(field.router, prefix=API_PREFIX)
    app.include_router(reports.router, prefix=API_PREFIX)
    app.include_router(follow_up.router, prefix=API_PREFIX)
    app.include_router(system.router, prefix=API_PREFIX)
    return app


setup_logging()
app = create_app()
