import os

import pytest
from pydantic import ValidationError

from ai_quality.core.config import (
    FrameworkSettings,
    get_framework_settings,
)


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):

    for key in list(os.environ):
        if key.upper().startswith("QE_"):
            monkeypatch.delenv(
                key,
                raising=False,
            )

    get_framework_settings.cache_clear()

    yield

    get_framework_settings.cache_clear()


@pytest.mark.unit
class TestFrameworkConfiguration:
    def test_default_environment(self):

        settings = FrameworkSettings(_env_file=None)

        assert settings.environment == "local"

    def test_default_timeout(self):

        settings = FrameworkSettings(_env_file=None)

        assert settings.request_timeout == 30

    def test_default_retry_count(self):

        settings = FrameworkSettings(_env_file=None)

        assert settings.max_retries == 3

    def test_environment_variable_override(
        self,
        monkeypatch,
    ):

        monkeypatch.setenv(
            "QE_ENVIRONMENT",
            "qa",
        )

        settings = FrameworkSettings(_env_file=None)

        assert settings.environment == "qa"

    def test_invalid_environment(self):

        with pytest.raises(ValidationError):
            FrameworkSettings(
                environment="invalid",
                _env_file=None,
            )

    @pytest.mark.parametrize(
        "timeout",
        [0, -1, 301],
    )
    def test_invalid_timeout(self, timeout):

        with pytest.raises(ValidationError):
            FrameworkSettings(
                request_timeout=timeout,
                _env_file=None,
            )

    @pytest.mark.parametrize(
        "retries",
        [-1, 6],
    )
    def test_invalid_retry_count(self, retries):

        with pytest.raises(ValidationError):
            FrameworkSettings(
                max_retries=retries,
                _env_file=None,
            )

    @pytest.mark.parametrize(
        "threshold",
        [-0.1, 1.1],
    )
    def test_invalid_threshold(self, threshold):

        with pytest.raises(ValidationError):
            FrameworkSettings(
                faithfulness_threshold=threshold,
                _env_file=None,
            )

    def test_invalid_base_url(self):

        with pytest.raises(ValidationError):
            FrameworkSettings(
                base_url="invalid-url",
                _env_file=None,
            )

    def test_configuration_cache(self):

        first = get_framework_settings()
        second = get_framework_settings()

        assert first is second
