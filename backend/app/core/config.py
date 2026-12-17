"""Application settings, loaded from environment variables and backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ directory, so .env and the SQLite file are found no matter where the app is started from.
BACKEND_DIR = Path(__file__).resolve().parents[2]

_SQLITE_PREFIX = "sqlite:///"


class Settings(BaseSettings):
    app_name: str = "WinterCare AI API"
    app_version: str = "0.1.0"
    environment: str = "development"
    database_url: str = "sqlite:///./wintercare.db"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Required: signs login tokens. No default on purpose, so a missing secret fails loudly.
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = Field(default=480, ge=5, le=60 * 24 * 7)

    # Where the AI engine runs. "local": in this process. "lambda": the AWS Lambda function
    # served by `sam local start-api` (aws/README.md); if it cannot be used, the backend falls
    # back to the in-process engine and reports it.
    ai_engine: Literal["local", "lambda"] = "local"
    ai_lambda_url: str = "http://127.0.0.1:3000"
    ai_lambda_timeout_seconds: float = Field(default=10, gt=0, le=60)

    # Cold-Wave Radar forecasts (app/services/weather.py). "live": Open-Meteo's free forecast
    # API (no key, non-commercial use, data under CC BY 4.0), with typical January lows as the
    # fallback. "demo": the bundled demo cold-wave scenario, labelled as such. "off": no forecast.
    weather: Literal["live", "demo", "off"] = "off"
    weather_api_url: str = "https://api.open-meteo.com/v1/forecast"
    weather_timeout_seconds: float = Field(default=8, gt=0, le=30)
    weather_cache_minutes: int = Field(default=60, ge=1, le=24 * 60)

    # The nightly cold-wave watch (app/services/watch.py). The scheduled AWS Lambda function
    # (aws/watch_handler.py) reads its input from /api/internal/watch-input and posts the report
    # back, sending this token. Unset: those two endpoints are switched off (404); admins can
    # still run the watch from the dashboard.
    watch_token: str | None = Field(default=None, min_length=32)

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("secret_key")
    @classmethod
    def secret_key_is_not_placeholder(cls, value: str) -> str:
        if value.startswith("replace-me"):
            raise ValueError("SECRET_KEY is still the placeholder from .env.example - generate a real one.")
        return value

    @field_validator("watch_token", mode="before")
    @classmethod
    def blank_watch_token_is_unset(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def sqlalchemy_database_url(self) -> str:
        """DATABASE_URL with relative SQLite paths resolved against backend/."""
        url = self.database_url
        if url.startswith(_SQLITE_PREFIX) and ":memory:" not in url:
            path = Path(url.removeprefix(_SQLITE_PREFIX))
            if not path.is_absolute():
                return _SQLITE_PREFIX + (BACKEND_DIR / path).resolve().as_posix()
        return url


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (read once per process)."""
    return Settings()
