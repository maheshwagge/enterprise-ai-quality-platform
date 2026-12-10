from typing import Any

from ai_quality.core.logger import (
    redact_sensitive_data,
)


class FrameworkError(Exception):
    """Base exception for the automation framework."""

    default_code = "FRAMEWORK_ERROR"

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:

        super().__init__(message)

        self.message = message

        self.error_code = error_code or self.default_code

        self.details = redact_sensitive_data(details or {})

    def to_dict(self) -> dict[str, Any]:

        return {
            "error_type": self.__class__.__name__,
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class ConfigurationError(FrameworkError):
    default_code = "CONFIGURATION_ERROR"


class APIClientError(FrameworkError):
    default_code = "API_CLIENT_ERROR"


class APITimeoutError(APIClientError):
    default_code = "API_TIMEOUT"


class APIResponseError(APIClientError):
    default_code = "API_RESPONSE_ERROR"


class DataValidationError(FrameworkError):
    default_code = "DATA_VALIDATION_ERROR"


class EvaluationError(FrameworkError):
    default_code = "EVALUATION_ERROR"


class LLMEvaluationError(EvaluationError):
    default_code = "LLM_EVALUATION_ERROR"


class RAGEvaluationError(EvaluationError):
    default_code = "RAG_EVALUATION_ERROR"


class AgentEvaluationError(EvaluationError):
    default_code = "AGENT_EVALUATION_ERROR"


class SecurityViolationError(FrameworkError):
    default_code = "SECURITY_VIOLATION"


class QualityGateError(FrameworkError):
    default_code = "QUALITY_GATE_FAILURE"
