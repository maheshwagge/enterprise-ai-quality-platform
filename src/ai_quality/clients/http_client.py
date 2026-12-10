import time
from collections.abc import Callable, Mapping
from types import TracebackType
from typing import Any
from uuid import uuid4

import httpx

from ai_quality.core.config import (
    FrameworkSettings,
    get_framework_settings,
)
from ai_quality.core.exceptions import (
    APIClientError,
    APIResponseError,
    APITimeoutError,
)
from ai_quality.core.logger import get_logger


class HTTPClient:
    """Reusable synchronous HTTP automation client."""

    RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})

    RETRYABLE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

    def __init__(
        self,
        settings: FrameworkSettings | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:

        self.settings = settings or get_framework_settings()

        self.logger = get_logger("http_client")
        self._sleep = sleep

        self._client = httpx.Client(
            base_url=str(self.settings.base_url),
            timeout=self.settings.request_timeout,
            verify=self.settings.verify_ssl,
            transport=transport,
            follow_redirects=False,
            trust_env=False,
            headers={
                "Accept": "application/json",
                "User-Agent": "enterprise-ai-quality/0.1.0",
            },
        )

    def set_bearer_token(self, token: str) -> None:
        """Configure authentication for this client."""

        self._client.headers["Authorization"] = f"Bearer {token}"

    def clear_authentication(self) -> None:

        self._client.headers.pop(
            "Authorization",
            None,
        )

    def _validate_endpoint(
        self,
        endpoint: str,
    ) -> None:

        url = httpx.URL(endpoint)

        if (
            url.scheme
            or url.host
            or not endpoint.startswith("/")
            or endpoint.startswith("//")
            or "\\" in endpoint
        ):
            raise APIClientError("Only relative API endpoints are allowed")

    def _get_retry_delay(
        self,
        attempt: int,
        response: httpx.Response | None = None,
    ) -> float:
        """Calculate exponential backoff delay."""

        delay: float = (
            self.settings.retry_delay
            * float(2 ** attempt)
        )

        if response is not None:
            retry_after = response.headers.get(
                "Retry-After"
            )

            if retry_after is not None:
                try:
                    delay = max(
                        delay,
                        float(retry_after),
                    )
                except ValueError:
                    pass

        return max(0.0, delay)

    def request(
        self,
        method: str,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        headers: Mapping[str, str] | None = None,
        raise_for_status: bool = False,
    ) -> httpx.Response:

        self._validate_endpoint(endpoint)

        method = method.upper()

        request_headers = httpx.Headers(headers or {})

        request_headers.setdefault(
            "X-Correlation-ID",
            str(uuid4()),
        )

        correlation_id = request_headers["X-Correlation-ID"]

        retries = self.settings.max_retries if method in self.RETRYABLE_METHODS else 0

        for attempt in range(retries + 1):
            start_time = time.perf_counter()

            self.logger.info(
                "http_request_started",
                method=method,
                correlation_id=correlation_id,
                attempt=attempt + 1,
            )

            try:
                response = self._client.request(
                    method=method,
                    url=endpoint,
                    params=params,
                    json=json,
                    headers=request_headers,
                )

            except httpx.TimeoutException as exc:
                if attempt < retries:
                    self._sleep(self._get_retry_delay(attempt))
                    continue

                raise APITimeoutError(
                    "HTTP request timed out",
                    details={
                        "method": method,
                        "correlation_id": correlation_id,
                        "attempts": attempt + 1,
                    },
                ) from exc

            except httpx.RequestError as exc:
                if attempt < retries and isinstance(
                    exc,
                    (
                        httpx.ConnectError,
                        httpx.ReadError,
                    ),
                ):
                    self._sleep(self._get_retry_delay(attempt))
                    continue

                raise APIClientError(
                    "HTTP transport failure",
                    details={
                        "method": method,
                        "correlation_id": correlation_id,
                        "exception_type": type(exc).__name__,
                    },
                ) from exc

            duration_ms = (time.perf_counter() - start_time) * 1000

            self.logger.info(
                "http_request_completed",
                method=method,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
                correlation_id=correlation_id,
                attempt=attempt + 1,
            )

            if (
                response.status_code in self.RETRYABLE_STATUS_CODES
                and attempt < retries
            ):
                delay = self._get_retry_delay(
                    attempt,
                    response,
                )

                # Avoid waiting indefinitely on a server.
                # Return the response if its requested
                # delay exceeds our retry budget.
                if delay <= 60:
                    self.logger.warning(
                        "http_request_retry",
                        status_code=response.status_code,
                        retry_delay=delay,
                        correlation_id=correlation_id,
                    )

                    response.close()
                    self._sleep(delay)
                    continue

            if raise_for_status:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError:
                    raise APIResponseError(
                        "Unexpected HTTP response status",
                        details={
                            "status_code": response.status_code,
                            "correlation_id": correlation_id,
                        },
                    ) from None

            return response

        raise APIClientError("HTTP request attempts exhausted")

    def get(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return self.request("GET", endpoint, **kwargs)

    def post(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return self.request("POST", endpoint, **kwargs)

    def put(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return self.request("PUT", endpoint, **kwargs)

    def patch(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return self.request("PATCH", endpoint, **kwargs)

    def delete(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return self.request("DELETE", endpoint, **kwargs)

    def close(self) -> None:

        self._client.close()

    def __enter__(self) -> "HTTPClient":

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:

        self.close()
