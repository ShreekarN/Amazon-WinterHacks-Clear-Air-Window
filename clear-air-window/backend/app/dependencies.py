from __future__ import annotations

from app.config import Settings, get_settings
from app.data_access import get_repository


def settings_dep() -> Settings:
    return get_settings()


def repository_dep():
    return get_repository()
