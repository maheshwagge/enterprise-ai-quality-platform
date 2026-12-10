from unittest.mock import Mock

import httpx
import pytest

from ai_quality.clients.http_client import HTTPClient
from ai_quality.core.config import FrameworkSettings
from ai_quality.core.exceptions import (
    APIClientError,
    APIResponseError,
    APITimeoutError,
)


@pytest.fixture
def settings():

    return FrameworkSettings(
        _env_file=None,
        base_url="http://testserver",
        max_retries=2,
        retry_delay=1,
    )


@pytest.fixture
def mock_sleep():

    return Mock()


@pytest.mark.unit
class TestHTTPClient:
    @pytest.mark.parametrize(
        "method",
        ["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    def test_http_methods(
        self,
        settings,
        method,
    ):

        def handler(request):

            assert request.method == method

            return httpx.Response(
                200,
                json={"status": "success"},
            )

        transport = httpx.MockTransport(handler)

        with HTTPClient(
            settings=settings,
            transport=transport,
        ) as client:
            operation = getattr(
                client,
                method.lower(),
            )

            response = operation("/test")

        assert response.status_code == 200

    def test_response_json(self, settings):

        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={"balance": 25000},
            )
        )

        with HTTPClient(
            settings=settings,
            transport=transport,
        ) as client:
            response = client.get("/balance")

        assert response.json()["balance"] == 25000

    def test_query_parameters(self, settings):

        def handler(request):

            assert request.url.params["limit"] == "10"

            return httpx.Response(200)

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
        ) as client:
            client.get(
                "/transactions",
                params={"limit": 10},
            )

    def test_bearer_authentication(self, settings):

        def handler(request):

            assert request.headers["Authorization"] == "Bearer dummy-token"

            return httpx.Response(200)

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
        ) as client:
            client.set_bearer_token("dummy-token")
            client.get("/accounts")

    def test_clear_authentication(self, settings):

        def handler(request):

            assert "Authorization" not in request.headers

            return httpx.Response(200)

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
        ) as client:
            client.set_bearer_token("dummy-token")
            client.clear_authentication()
            client.get("/health")

    def test_correlation_id(self, settings):

        def handler(request):

            assert request.headers.get("X-Correlation-ID")

            return httpx.Response(200)

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
        ) as client:
            client.get("/health")

    def test_custom_correlation_id(self, settings):

        def handler(request):

            assert request.headers["X-Correlation-ID"] == "test-correlation-001"

            return httpx.Response(200)

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
        ) as client:
            client.get(
                "/health",
                headers={"X-Correlation-ID": "test-correlation-001"},
            )

    @pytest.mark.parametrize(
        "status_code",
        [408, 429, 500, 502, 503, 504],
    )
    def test_retryable_status_codes(
        self,
        settings,
        mock_sleep,
        status_code,
    ):

        responses = iter(
            [
                httpx.Response(status_code),
                httpx.Response(200),
            ]
        )

        transport = httpx.MockTransport(lambda request: next(responses))

        with HTTPClient(
            settings=settings,
            transport=transport,
            sleep=mock_sleep,
        ) as client:
            response = client.get("/health")

        assert response.status_code == 200

        mock_sleep.assert_called_once_with(1)

    def test_exponential_backoff(
        self,
        settings,
        mock_sleep,
    ):

        transport = httpx.MockTransport(lambda request: httpx.Response(503))

        with HTTPClient(
            settings=settings,
            transport=transport,
            sleep=mock_sleep,
        ) as client:
            response = client.get("/health")

        assert response.status_code == 503

        assert [call.args[0] for call in mock_sleep.call_args_list] == [1, 2]

    def test_retry_after_header(
        self,
        settings,
        mock_sleep,
    ):

        responses = iter(
            [
                httpx.Response(
                    429,
                    headers={"Retry-After": "5"},
                ),
                httpx.Response(200),
            ]
        )

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(lambda request: next(responses)),
            sleep=mock_sleep,
        ) as client:
            response = client.get("/health")

        assert response.status_code == 200

        mock_sleep.assert_called_once_with(5)

    @pytest.mark.parametrize(
        "method",
        ["POST", "PUT", "PATCH", "DELETE"],
    )
    def test_write_operations_not_retried(
        self,
        settings,
        mock_sleep,
        method,
    ):

        handler = Mock(return_value=httpx.Response(503))

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
            sleep=mock_sleep,
        ) as client:
            response = client.request(
                method,
                "/transactions",
            )

        assert response.status_code == 503

        assert handler.call_count == 1

        mock_sleep.assert_not_called()

    @pytest.mark.parametrize(
        "status_code",
        [400, 401, 403, 404, 422],
    )
    def test_non_retryable_errors(
        self,
        settings,
        mock_sleep,
        status_code,
    ):

        handler = Mock(return_value=httpx.Response(status_code))

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
            sleep=mock_sleep,
        ) as client:
            response = client.get("/accounts")

        assert response.status_code == status_code

        assert handler.call_count == 1

        mock_sleep.assert_not_called()

    def test_timeout_exception(
        self,
        settings,
        mock_sleep,
    ):

        def handler(request):

            raise httpx.ReadTimeout(
                "Simulated timeout",
                request=request,
            )

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
            sleep=mock_sleep,
        ) as client:
            with pytest.raises(APITimeoutError):
                client.get("/health")

        assert mock_sleep.call_count == 2

    def test_network_exception(
        self,
        settings,
        mock_sleep,
    ):

        def handler(request):

            raise httpx.ConnectError(
                "Simulated connection failure",
                request=request,
            )

        with HTTPClient(
            settings=settings,
            transport=httpx.MockTransport(handler),
            sleep=mock_sleep,
        ) as client:
            with pytest.raises(APIClientError):
                client.get("/health")

    def test_raise_for_status(self, settings):

        transport = httpx.MockTransport(lambda request: httpx.Response(404))

        with HTTPClient(
            settings=settings,
            transport=transport,
        ) as client:
            with pytest.raises(APIResponseError):
                client.get(
                    "/unknown",
                    raise_for_status=True,
                )

    @pytest.mark.parametrize(
        "endpoint",
        [
            "https://external.example.com/api",
            "//external.example.com/api",
            "health",
            "/\\external.example.com",
        ],
    )
    def test_invalid_endpoint(
        self,
        settings,
        endpoint,
    ):

        with HTTPClient(
            settings=settings,
        ) as client:
            with pytest.raises(APIClientError):
                client.get(endpoint)
