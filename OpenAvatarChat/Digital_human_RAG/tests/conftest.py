"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.support import build_test_container

PYTEST_TEMP_DIR = Path(__file__).resolve().parents[1] / "backend" / ".runtime" / "pytest_tmp"
PYTEST_TEMP_DIR.mkdir(parents=True, exist_ok=True)

from backend.app.main import create_app


@pytest.fixture()
def app(tmp_path):
    return create_app(container=build_test_container(tmp_path))


@pytest.fixture()
def client(app):
    return TestClient(app)
