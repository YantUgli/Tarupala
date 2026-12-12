"""Runtime settings read from the environment (01 §5d)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

CONTAINER_SPEC_DIR = Path("/app/spec")
SPEC_MARKER = Path("contracts/openapi.yaml")


def default_spec_dir() -> Path:
    """`/app/spec` inside the image; otherwise the repo root found by walking up from this file (K39)."""
    if (CONTAINER_SPEC_DIR / SPEC_MARKER).is_file():
        return CONTAINER_SPEC_DIR
    for parent in Path(__file__).resolve().parents:
        if (parent / SPEC_MARKER).is_file():
            return parent
    raise RuntimeError("SPEC_DIR not set and no directory containing contracts/openapi.yaml was found")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    database_url: str = "postgresql+psycopg://tarupala:tarupala@localhost:5432/tarupala"
    app_env: Literal["dev", "demo", "prod"] = "dev"
    wa_sender: Literal["preview", "cloud", "openwa"] = "preview"
    openwa_base_url: str = "http://openwa:2785"
    openwa_api_key: str = ""
    openwa_session: str = "tarupala"
    openwa_timeout_s: float = 10.0
    reports_dir: Path = Path("/data/reports")
    spec_dir: Path = Field(default_factory=default_spec_dir)
    db_connect_timeout_s: int = 3
    # APP_ENV=demo only: E.164 numbers (comma separated) replacing the fixture recipients' numbers in order (K37).
    demo_recipient_phones: str = ""

    @property
    def demo_recipient_phone_list(self) -> list[str]:
        return [p.strip() for p in self.demo_recipient_phones.split(",") if p.strip()]

    @field_validator("spec_dir")
    @classmethod
    def _spec_dir_has_contract(cls, value: Path) -> Path:
        if not (value / SPEC_MARKER).is_file():
            raise ValueError(f"SPEC_DIR {value} does not contain {SPEC_MARKER}")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
