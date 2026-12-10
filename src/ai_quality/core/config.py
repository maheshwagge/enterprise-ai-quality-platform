from functools import lru_cache
from typing import Literal

from pydantic import Field, HttpUrl
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class FrameworkSettings(BaseSettings):
    """Configuration for the AI quality framework."""

    environment: Literal[
        "local",
        "qa",
        "staging",
        "ci",
    ] = "local"

    base_url: HttpUrl = HttpUrl("http://127.0.0.1:8000")

    request_timeout: float = Field(
        default=30.0,
        gt=0,
        le=300,
    )

    max_retries: int = Field(
        default=3,
        ge=0,
        le=5,
    )

    retry_delay: float = Field(
        default=1.0,
        ge=0,
        le=60,
    )

    verify_ssl: bool = True

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    json_logs: bool = True

    parallel_workers: int = Field(
        default=2,
        ge=1,
        le=16,
    )

    reports_directory: str = "reports"

    test_data_directory: str = "evaluation_data"

    correctness_threshold: float = Field(
        default=0.90,
        ge=0,
        le=1,
    )

    faithfulness_threshold: float = Field(
        default=0.90,
        ge=0,
        le=1,
    )

    relevance_threshold: float = Field(
        default=0.85,
        ge=0,
        le=1,
    )

    task_completion_threshold: float = Field(
        default=0.90,
        ge=0,
        le=1,
    )

    model_config = SettingsConfigDict(
        env_prefix="QE_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_framework_settings() -> FrameworkSettings:

    return FrameworkSettings()
