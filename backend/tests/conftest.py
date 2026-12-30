
import os

import pytest

from app.core.config import get_settings


@pytest.fixture(autouse=True)
def _force_mock_llm_in_tests(monkeypatch):
    """Ensure unit/API tests run deterministically offline regardless of local .env."""
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
    os.environ.pop("DEFAULT_LLM_PROVIDER", None)
