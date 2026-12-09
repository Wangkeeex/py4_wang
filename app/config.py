"""Paths and settings of the application, read from environment variables."""

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = BASE_DIR / "app"
DEFAULT_DATABASE_URL = f"sqlite:///{(BASE_DIR / 'kanban.db').as_posix()}"


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    secure_cookies: bool


def load_settings() -> Settings:
    """Read the settings.

    SECRET_KEY signs the session cookie. Without it a random key is made
    at every start, which only logs everybody out after a restart.
    Cookies are sent over HTTPS only when SECURE_COOKIES=1, or on Render,
    which sets RENDER for every service.
    """
    secure = os.getenv("SECURE_COOKIES", "1" if os.getenv("RENDER") else "")
    return Settings(
        database_url=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
        secret_key=os.getenv("SECRET_KEY") or secrets.token_urlsafe(32),
        secure_cookies=secure == "1",
    )


settings = load_settings()
