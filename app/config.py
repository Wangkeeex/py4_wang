"""Paths and settings of the application."""

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = BASE_DIR / "app"
DEFAULT_DATABASE_URL = f"sqlite:///{(BASE_DIR / 'kanban.db').as_posix()}"


@dataclass(frozen=True)
class Settings:
    database_url: str


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
    )


settings = load_settings()
