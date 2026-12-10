"""Shared fixtures. Tests use a real PostgreSQL 16:
- TEST_DATABASE_URL if set (e.g. the compose dev db), otherwise
- a throwaway container started with testcontainers (needs Docker).
"""

import os
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.db import get_session
from app.main import create_app
from app.routers.deps import get_now
from app.services.seed import load_master_data
from app.spec import load_demo_fixture

API_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        yield url
        return
    from testcontainers.postgres import PostgresContainer

    with PostgresContainer("postgres:16", driver="psycopg") as pg:
        yield pg.get_connection_url()


def alembic_config(url: str) -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.attributes["database_url"] = url
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(scope="session")
def migrated_url(database_url: str) -> str:
    command.upgrade(alembic_config(database_url), "head")
    return database_url


@pytest.fixture(scope="session")
def engine(migrated_url: str) -> Iterator[Engine]:
    eng = create_engine(migrated_url, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture
def scratch_db_url(database_url: str) -> Iterator[str]:
    """An empty database of its own, for tests that migrate up and down."""
    name = "tarupala_scratch"
    admin = create_engine(database_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {name}"))
        conn.execute(text(f"CREATE DATABASE {name}"))
    yield make_url(database_url).set(database=name).render_as_string(hide_password=False)
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
    admin.dispose()


def make_client(engine: Engine, app: FastAPI | None = None) -> TestClient:
    app = app or create_app()
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def _session() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = _session
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(engine: Engine) -> TestClient:
    return make_client(engine)


# ---------- A02: fake clock, seeded demo cooperative, signed-in clients ----------

T = datetime(2026, 12, 16, 8, 55, tzinfo=ZoneInfo("Asia/Jakarta"))  # contract examples are computed for this T
COOP_ID = "c0000000-0000-4000-8000-000000000001"
OTHER_COOP_ID = "c0000000-0000-4000-8000-0000000000ff"  # never exists
ACCOUNTS = {  # fixtures/README.md §7
    "tarupala_admin": ("+6281200000001", "admin-peragaan"),
    "manager": ("+6281200000002", "pengurus-peragaan"),
    "ics_officer": ("+6281200000003", "ics-peragaan"),
    "field_officer": ("+6281200000004", "petugas-peragaan"),
}


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now = self.now + delta


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T)


@pytest.fixture
def seeded(engine: Engine) -> None:
    """Demo master data loaded at T (idempotent, so every test can ask for it)."""
    with sessionmaker(bind=engine)() as session, session.begin():
        load_master_data(session, load_demo_fixture(), T, Settings(app_env="dev"))


@pytest.fixture
def api(engine: Engine, clock: FakeClock, seeded: None) -> TestClient:
    """Client on the seeded database with the fake clock."""
    app = create_app()
    app.dependency_overrides[get_now] = clock
    return make_client(engine, app)


def sign_in(client: TestClient, role: str) -> httpx.Response:
    phone, password = ACCOUNTS[role]
    response = client.post("/api/v1/auth/login", json={"phone_e164": phone, "password": password})
    assert response.status_code == 200, response.text
    return response
