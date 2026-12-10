import logging
import sys
from collections.abc import Mapping, MutableMapping
from typing import Any

import structlog


SENSITIVE_FIELDS = frozenset(
    {
        "password",
        "authorization",
        "api_key",
        "access_token",
        "refresh_token",
        "secret",
        "account_number",
        "card_number",
        "aadhaar",
        "pan_number",
        "email",
        "phone",
    }
)


def redact_sensitive_data(value: Any) -> Any:
    """Recursively redact known sensitive fields."""

    if isinstance(value, Mapping):
        return {
            key: (
                "[REDACTED]"
                if str(key).lower().replace("-", "_")
                in SENSITIVE_FIELDS
                else redact_sensitive_data(item)
            )
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            redact_sensitive_data(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return tuple(
            redact_sensitive_data(item)
            for item in value
        )

    return value


def redact_processor(
    logger: Any,
    method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Redact sensitive fields in structured log events."""

    return {
        key: (
            "[REDACTED]"
            if key.lower().replace("-", "_")
            in SENSITIVE_FIELDS
            else redact_sensitive_data(value)
        )
        for key, value in event_dict.items()
    }


def configure_logging(
    log_level: str = "INFO",
    json_logs: bool = True,
) -> None:
    """Configure application-wide structured logging."""

    level = getattr(logging, log_level.upper(), None)

    if not isinstance(level, int):
        raise ValueError(
            f"Invalid log level: {log_level}"
        )

    renderer = (
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer(
            colors=False
        )
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(
                fmt="iso",
                utc=True,
            ),
            redact_processor,
            renderer,
        ],
        wrapper_class=(
            structlog.make_filtering_bound_logger(level)
        ),
        logger_factory=structlog.PrintLoggerFactory(
            file=sys.stdout
        ),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str) -> Any:
    """Return a logger bound to a component name."""

    return structlog.get_logger().bind(
        component=name
    )