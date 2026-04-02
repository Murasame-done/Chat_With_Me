from __future__ import annotations

import copy
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.dependencies import build_container
from backend.app.main import create_app
from tests.live_support import drop_collections, ensure_langsmith_project, make_live_settings, purge_redis


def _live_enabled() -> bool:
    return os.getenv("RUN_LIVE") == "1"


@pytest.fixture(scope="session")
def live_settings(tmp_path_factory) -> Settings:
    if not _live_enabled():
        pytest.skip("Set RUN_LIVE=1 to execute live infrastructure tests.")
    runtime_root = tmp_path_factory.mktemp("live_runtime")
    settings = make_live_settings(runtime_root, suffix=uuid4().hex[:8])
    ensure_langsmith_project(settings)
    purge_redis(settings)
    drop_collections(settings)
    yield settings
    purge_redis(settings)
    drop_collections(settings)


@pytest.fixture(scope="session")
def live_container(live_settings: Settings):
    return build_container(settings=live_settings)


@pytest.fixture()
def live_app(live_container):
    return create_app(container=live_container)


@pytest.fixture()
def live_client(live_app):
    return TestClient(live_app)
