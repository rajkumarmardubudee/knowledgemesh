from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from knowledgemesh.core.config import Settings
from knowledgemesh.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        environment="test",
        telemetry_enabled=False,
        metrics_enabled=False,
        auth_enabled=False,
    )


@pytest.fixture
def client(test_settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(test_settings)) as test_client:
        yield test_client


@pytest.fixture
def app_client(test_settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(test_settings)) as test_client:
        yield test_client
