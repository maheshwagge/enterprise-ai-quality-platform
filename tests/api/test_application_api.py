import pytest
from fastapi.testclient import TestClient


@pytest.mark.api
@pytest.mark.parametrize(
    "endpoint, expected_status",
    [
        ("/", 200),
        ("/health", 200),
        ("/docs", 200),
        ("/openapi.json", 200),
        ("/unknown", 404),
    ],
)
def test_application_endpoints(
    api_client: TestClient,
    endpoint: str,
    expected_status: int,
) -> None:

    response = api_client.get(endpoint)

    assert response.status_code == expected_status
