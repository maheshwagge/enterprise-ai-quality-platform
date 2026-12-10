import pytest
from fastapi.testclient import TestClient

from banking_ai.core.config import get_settings


@pytest.mark.api
@pytest.mark.smoke
class TestHealthAPI:
    def test_health_status_code(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/health")

        assert response.status_code == 200

    def test_health_response_body(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/health")

        assert response.json()["status"] == "healthy"

    def test_health_service_name(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/health")

        assert response.json()["service"] == "banking-ai"

    def test_health_version(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/health")

        assert response.json()["version"] == get_settings().app_version

    def test_health_content_type(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/health")

        assert "application/json" in response.headers["content-type"]

    def test_invalid_endpoint(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.get("/invalid-endpoint")

        assert response.status_code == 404

    def test_unsupported_http_method(
        self,
        api_client: TestClient,
    ) -> None:

        response = api_client.post("/health")

        assert response.status_code == 405
