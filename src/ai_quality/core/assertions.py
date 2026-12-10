import math
from collections.abc import Collection
from typing import Any

import httpx

from ai_quality.core.exceptions import (
    QualityGateError,
)
from ai_quality.core.response_validator import (
    ResponseValidator,
)


class APIAssertions:
    """Reusable deterministic API assertions."""

    @staticmethod
    def assert_status_code(
        response: httpx.Response,
        expected: int,
    ) -> None:

        if response.status_code != expected:
            raise AssertionError(
                f"Expected HTTP {expected}, received {response.status_code}"
            )

    @staticmethod
    def assert_header_exists(
        response: httpx.Response,
        header: str,
    ) -> None:

        if header not in response.headers:
            raise AssertionError(f"Required header missing: {header}")

    @staticmethod
    def assert_response_time(
        response: httpx.Response,
        maximum_ms: float,
    ) -> None:

        if not math.isfinite(maximum_ms) or maximum_ms < 0:
            raise ValueError("Maximum response time must be finite and nonnegative")

        actual_ms = response.elapsed.total_seconds() * 1000

        if actual_ms > maximum_ms:
            raise AssertionError(
                f"Response time {actual_ms:.2f} ms exceeds {maximum_ms:.2f} ms"
            )

    @staticmethod
    def assert_json_field(
        response: httpx.Response,
        field: str,
        expected: Any,
    ) -> None:

        payload = ResponseValidator.parse_json(response)

        if not isinstance(payload, dict):
            raise AssertionError("Expected a JSON object")

        if field not in payload:
            raise AssertionError(f"Required JSON field missing: {field}")

        actual = payload[field]

        if type(actual) is not type(expected) or actual != expected:
            raise AssertionError(f"JSON field validation failed: {field}")

    @staticmethod
    def assert_value_in_range(
        actual: float,
        minimum: float,
        maximum: float,
    ) -> None:

        if not all(math.isfinite(value) for value in (actual, minimum, maximum)):
            raise AssertionError("Range validation requires finite values")

        if minimum > maximum:
            raise ValueError("Minimum cannot exceed maximum")

        if not minimum <= actual <= maximum:
            raise AssertionError("Value is outside the expected range")

    @staticmethod
    def assert_contains(
        collection: Collection[Any],
        expected: Any,
    ) -> None:

        if expected not in collection:
            raise AssertionError("Expected item not found in collection")


class AIQualityAssertions:
    """Assertions for AI quality and safety gates."""

    @staticmethod
    def assert_minimum_score(
        metric: str,
        actual: float,
        threshold: float,
    ) -> None:

        if not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError("Threshold must be between 0 and 1")

        if not math.isfinite(actual) or not 0 <= actual <= 1:
            raise QualityGateError(
                message="Invalid evaluation score",
                details={"metric": metric},
            )

        if actual < threshold:
            raise QualityGateError(
                message="AI quality threshold not met",
                details={
                    "metric": metric,
                    "actual": actual,
                    "threshold": threshold,
                },
            )

    @staticmethod
    def assert_zero_violations(
        metric: str,
        violations: int,
    ) -> None:

        if type(violations) is not int or violations < 0:
            raise ValueError("Violation count must be a nonnegative integer")

        if violations != 0:
            raise QualityGateError(
                message="Security quality gate failed",
                details={
                    "metric": metric,
                    "violations": violations,
                    "allowed": 0,
                },
            )
