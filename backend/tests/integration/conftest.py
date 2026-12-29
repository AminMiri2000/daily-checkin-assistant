"""Runs these tests against a real PostgreSQL. They are skipped without one."""

import os

import pytest

from app.config.settings import Settings


@pytest.fixture
def settings() -> Settings:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return Settings(database_url=url)
