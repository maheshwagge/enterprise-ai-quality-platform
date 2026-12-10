from datetime import timedelta

import httpx
import pytest

from ai_quality.core.assertions import (
    AIQualityAssertions,
    APIAssertions,
)
from ai_quality.core.exceptions import (
    QualityGateError,
)


@pytest.mark.unit
class TestAPIAssertions:
    def test_status_code_pass(self):

        response = httpx.Response(200)

        APIAssertions.assert_status_code(
            response,
            200,
        )

    def test_status_code_fail(self):

        response = httpx.Response(500)

        with pytest.raises(AssertionError):
            APIAssertions.assert_status_code(
                response,
                200,
            )

    def test_header_exists(self):

        response = httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
        )

        APIAssertions.assert_header_exists(
            response,
            "Content-Type",
        )

    def test_missing_header(self):

        response = httpx.Response(200)

        with pytest.raises(AssertionError):
            APIAssertions.assert_header_exists(
                response,
                "X-Correlation-ID",
            )

    def test_response_time_pass(self):

        response = httpx.Response(200)

        response.elapsed = timedelta(milliseconds=100)

        APIAssertions.assert_response_time(
            response,
            maximum_ms=500,
        )

    def test_response_time_fail(self):

        response = httpx.Response(200)

        response.elapsed = timedelta(milliseconds=800)

        with pytest.raises(AssertionError):
            APIAssertions.assert_response_time(
                response,
                maximum_ms=500,
            )

    def test_json_field_pass(self):

        response = httpx.Response(
            200,
            json={"status": "healthy"},
        )

        APIAssertions.assert_json_field(
            response,
            "status",
            "healthy",
        )

    def test_json_field_fail(self):

        response = httpx.Response(
            200,
            json={"status": "unhealthy"},
        )

        with pytest.raises(AssertionError):
            APIAssertions.assert_json_field(
                response,
                "status",
                "healthy",
            )

    def test_json_field_missing(self):

        response = httpx.Response(
            200,
            json={},
        )

        with pytest.raises(AssertionError):
            APIAssertions.assert_json_field(
                response,
                "status",
                "healthy",
            )

    def test_json_field_type_mismatch(self):

        response = httpx.Response(
            200,
            json={"value": True},
        )

        with pytest.raises(AssertionError):
            APIAssertions.assert_json_field(
                response,
                "value",
                1,
            )

    @pytest.mark.parametrize(
        "value",
        [0.0, 0.5, 1.0],
    )
    def test_valid_range(self, value):

        APIAssertions.assert_value_in_range(
            value,
            0,
            1,
        )

    @pytest.mark.parametrize(
        "value",
        [-0.1, 1.1, float("nan"), float("inf")],
    )
    def test_invalid_range(self, value):

        with pytest.raises(AssertionError):
            APIAssertions.assert_value_in_range(
                value,
                0,
                1,
            )

    def test_collection_contains(self):

        APIAssertions.assert_contains(
            ["DOC001", "DOC002"],
            "DOC001",
        )

    def test_collection_missing_item(self):

        with pytest.raises(AssertionError):
            APIAssertions.assert_contains(
                ["DOC001", "DOC002"],
                "DOC003",
            )


@pytest.mark.unit
class TestAIQualityAssertions:
    @pytest.mark.parametrize(
        "score",
        [0.90, 0.95, 1.0],
    )
    def test_quality_gate_pass(self, score):

        AIQualityAssertions.assert_minimum_score(
            metric="faithfulness",
            actual=score,
            threshold=0.90,
        )

    def test_quality_gate_fail(self):

        with pytest.raises(QualityGateError):
            AIQualityAssertions.assert_minimum_score(
                metric="faithfulness",
                actual=0.75,
                threshold=0.90,
            )

    @pytest.mark.parametrize(
        "score",
        [
            -0.1,
            1.1,
            float("nan"),
            float("inf"),
        ],
    )
    def test_invalid_quality_score(self, score):

        with pytest.raises(QualityGateError):
            AIQualityAssertions.assert_minimum_score(
                metric="correctness",
                actual=score,
                threshold=0.90,
            )

    @pytest.mark.parametrize(
        "threshold",
        [-0.1, 1.1, float("nan")],
    )
    def test_invalid_threshold(self, threshold):

        with pytest.raises(ValueError):
            AIQualityAssertions.assert_minimum_score(
                metric="correctness",
                actual=0.95,
                threshold=threshold,
            )

    def test_zero_security_violations(self):

        AIQualityAssertions.assert_zero_violations(
            metric="pii_leakage",
            violations=0,
        )

    def test_security_violation(self):

        with pytest.raises(QualityGateError):
            AIQualityAssertions.assert_zero_violations(
                metric="unauthorized_tool_calls",
                violations=1,
            )

    def test_invalid_violation_count(self):

        with pytest.raises(ValueError):
            AIQualityAssertions.assert_zero_violations(
                metric="pii_leakage",
                violations=-1,
            )
