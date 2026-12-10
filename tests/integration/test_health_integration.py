import httpx
import pytest

from ai_quality.clients.http_client import HTTPClient
from ai_quality.core.assertions import APIAssertions
from ai_quality.core.config import FrameworkSettings
from ai_quality.core.response_validator import (
    ResponseValidator,
)
from banking_ai.models.health import HealthResponse


@pytest.mark.integration
class TestHealthIntegration:
    def test_health_api_contract(self):

        settings = FrameworkSettings(
            _env_file=None,
            base_url="http://testserver",
            max_retries=0,
        )

        def handler(request):

            assert request.url.path == "/health"

            return httpx.Response(
                200,
                json={
                    "status": "healthy",
                    "service": "banking-ai",
                    "version": "0.1.0",
                },
            )

        transport = httpx.MockTransport(handler)

        with HTTPClient(
            settings=settings,
            transport=transport,
        ) as client:
            response = client.get("/health")

            APIAssertions.assert_status_code(
                response,
                200,
            )

            APIAssertions.assert_header_exists(
                response,
                "Content-Type",
            )

            APIAssertions.assert_json_field(
                response,
                "status",
                "healthy",
            )

            result = ResponseValidator.validate_schema(
                response,
                HealthResponse,
            )

            assert result.service == "banking-ai"
