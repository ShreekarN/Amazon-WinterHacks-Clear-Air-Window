from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.clock import freeze
from app.config import reset_settings_cache
from app.data_access import reset_repository


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db = tmp_path / "test.db"
    monkeypatch.setenv("DATA_MODE", "demo")
    monkeypatch.setenv("STORAGE_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(db))
    monkeypatch.setenv("DEMO_REFERENCE_TIME", "2026-12-17T08:00:00+00:00")
    reset_settings_cache()
    reset_repository()
    freeze(datetime(2026, 12, 17, 8, 0, tzinfo=UTC))
    yield
    freeze(None)
    reset_repository()
    reset_settings_cache()
