import pytest

from ai_quality.core.exceptions import (
    AgentEvaluationError,
    APIClientError,
    APIResponseError,
    APITimeoutError,
    ConfigurationError,
    DataValidationError,
    EvaluationError,
    FrameworkError,
    LLMEvaluationError,
    QualityGateError,
    RAGEvaluationError,
    SecurityViolationError,
)


@pytest.mark.unit
class TestFrameworkExceptions:
    @pytest.mark.parametrize(
        "exception_class, expected_code",
        [
            (FrameworkError, "FRAMEWORK_ERROR"),
            (ConfigurationError, "CONFIGURATION_ERROR"),
            (APIClientError, "API_CLIENT_ERROR"),
            (APITimeoutError, "API_TIMEOUT"),
            (APIResponseError, "API_RESPONSE_ERROR"),
            (DataValidationError, "DATA_VALIDATION_ERROR"),
            (EvaluationError, "EVALUATION_ERROR"),
            (LLMEvaluationError, "LLM_EVALUATION_ERROR"),
            (RAGEvaluationError, "RAG_EVALUATION_ERROR"),
            (AgentEvaluationError, "AGENT_EVALUATION_ERROR"),
            (SecurityViolationError, "SECURITY_VIOLATION"),
            (QualityGateError, "QUALITY_GATE_FAILURE"),
        ],
    )
    def test_default_error_codes(
        self,
        exception_class,
        expected_code,
    ):

        error = exception_class("Test failure")

        assert error.error_code == expected_code

    def test_exception_message(self):

        error = FrameworkError("Test failure")

        assert str(error) == "Test failure"

    def test_custom_error_code(self):

        error = FrameworkError(
            "Custom failure",
            error_code="CUSTOM_ERROR",
        )

        assert error.error_code == "CUSTOM_ERROR"

    def test_exception_serialization(self):

        error = APIClientError(
            "Request failed",
            details={"status_code": 500},
        )

        result = error.to_dict()

        assert result["error_type"] == "APIClientError"
        assert result["details"]["status_code"] == 500

    def test_exception_inheritance(self):

        assert issubclass(
            APITimeoutError,
            APIClientError,
        )

        assert issubclass(
            APIClientError,
            FrameworkError,
        )

    def test_exception_catching(self):

        with pytest.raises(FrameworkError):
            raise RAGEvaluationError("Retrieval evaluation failed")

    def test_sensitive_details_redaction(self):

        error = APIClientError(
            "Authentication failed",
            details={"api_key": "dummy_secret"},
        )

        assert error.details["api_key"] == "[REDACTED]"
