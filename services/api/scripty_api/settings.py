import logging
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_repo() -> Path:
    here = Path(__file__).resolve()
    for candidate in here.parents:
        if (candidate / "config" / "thresholds" / "default.yaml").is_file():
            return candidate
    return here.parents[3]


_REPO = _default_repo()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_REPO / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://scripty:scripty@localhost:5432/scripty"
    redis_url: str = "redis://localhost:6379/0"
    queue_backend: Literal["inline", "rq"] = "rq"
    runtime: Literal["cpu", "gpu"] = "cpu"
    auto_migrate: bool = False

    jwt_secret: str = ""
    jwt_ttl_seconds: int = 60 * 60 * 24 * 30
    cookie_domain: str | None = None
    cookie_secure: bool = False
    cookie_name: str = "scripty_session"

    app_url: str = "http://localhost:3000"
    site_url: str = "http://localhost:3000"
    api_url: str = "http://127.0.0.1:8000"
    review_base_url: str = "http://localhost:3000"
    cors_origins: str = ""

    email_backend: Literal["console", "smtp", "outbox"] = "console"
    email_from: str = "Scripty <hello@getscripty.tech>"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = True
    magic_link_ttl_seconds: int = 1200

    storage_backend: Literal["filesystem", "s3"] = "s3"
    storage_local_dir: str = "./var/storage"
    s3_endpoint: str = "http://localhost:9000"
    s3_public_endpoint: str | None = None
    s3_bucket: str = "scripty"
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "us-east-1"
    upload_url_ttl_seconds: int = 900
    max_upload_bytes: int = 2 * 1024 * 1024 * 1024

    sentry_dsn: str | None = None
    config_dir: str | None = None
    log_level: str = "INFO"

    @field_validator(
        "cookie_domain",
        "smtp_host",
        "smtp_username",
        "smtp_password",
        "sentry_dsn",
        "config_dir",
        "s3_public_endpoint",
        mode="before",
    )
    @classmethod
    def empty_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value

    def check_production(self) -> None:
        problems: list[str] = []
        if len(self.jwt_secret) < 32:
            problems.append("JWT_SECRET must be at least 32 characters")
        if self.email_backend != "smtp":
            problems.append("EMAIL_BACKEND must be smtp")
        if not self.smtp_host:
            problems.append("SMTP_HOST is required")
        if self.storage_backend != "s3":
            problems.append("STORAGE_BACKEND must be s3")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true")
        if not self.s3_access_key or not self.s3_secret_key:
            problems.append("S3 credentials are required")
        if problems:
            raise RuntimeError("Refusing to start in production: " + "; ".join(problems))

    def cors_list(self) -> list[str]:
        origins = [self.app_url, self.site_url, self.review_base_url]
        if self.environment == "development":
            origins.extend(["http://localhost:3000", "http://127.0.0.1:3000"])
        if self.cors_origins:
            origins.extend(part.strip() for part in self.cors_origins.split(",") if part.strip())
        unique: list[str] = []
        for origin in origins:
            trimmed = origin.rstrip("/")
            if trimmed and trimmed not in unique:
                unique.append(trimmed)
        return unique

    def resolved_config_dir(self) -> Path:
        if self.config_dir:
            return Path(self.config_dir)
        return _REPO / "config"

    def resolved_storage_dir(self) -> Path:
        path = Path(self.storage_local_dir)
        if not path.is_absolute():
            path = _REPO / path
        return path


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not settings.jwt_secret:
        if settings.environment == "production":
            raise RuntimeError("JWT_SECRET is required in production.")
        object.__setattr__(settings, "jwt_secret", secrets.token_hex(32))
        logging.getLogger("scripty").warning(
            "JWT_SECRET is unset; using an ephemeral secret. Sessions will not survive a restart."
        )
    if settings.environment == "production":
        settings.check_production()
    return settings


def include_dev_magic_link(settings: Settings) -> bool:
    """Return the raw sign-in URL only for a local development console mailer."""

    return settings.environment == "development" and settings.email_backend == "console"
