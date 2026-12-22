from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


def runtime_url(raw: str) -> URL:
    try:
        url = make_url(raw)
    except (ArgumentError, ValueError):
        raise ValueError("Invalid runtime database configuration.") from None
    if (
        url.drivername not in {"postgresql", "postgres", "postgresql+psycopg"}
        or url.host != "127.0.0.1"
        or url.port != 5433
        or url.database not in {"music_dna_dev", "music_dna_m1_test"}
        or url.username != "music_dna_runtime"
        or not url.password
        or dict(url.query) not in ({}, {"schema": "public"})
    ):
        raise ValueError("M1 requires a local project database and the runtime role.")
    # Prisma's schema parameter is not a libpq connection option.
    return url.set(drivername="postgresql+psycopg").difference_update_query(["schema"])


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore", hide_input_in_errors=True)

    database_url: SecretStr
    api_port: int = Field(default=3001, ge=1, le=65535)
    log_level: Literal["debug", "info", "warn", "error"] = "info"

    @field_validator("api_port", mode="before")
    @classmethod
    def validate_port_syntax(cls, value: object) -> object:
        if type(value) is int or isinstance(value, str) and value.isascii() and value.isdecimal():
            return value
        raise ValueError("API_PORT must be a decimal integer.")

    @field_validator("database_url")
    @classmethod
    def validate_runtime_url(cls, value: SecretStr) -> SecretStr:
        runtime_url(value.get_secret_value())
        return value

    def sqlalchemy_url(self) -> URL:
        return runtime_url(self.database_url.get_secret_value())


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError:
        raise RuntimeError("Invalid API configuration.") from None
