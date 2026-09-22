"""Generic transport for Nexus REST endpoints."""

import asyncio
from collections.abc import Collection, Mapping
from dataclasses import dataclass
import logging
import ssl
from typing import Any, NoReturn
import time
from urllib.parse import urlsplit

from asgiref.sync import async_to_sync
from azure.core.exceptions import AzureError
import httpx

from mda_workflows.services.config import MdmaConfig


logger = logging.getLogger(__name__)

DEFAULT_REQUEST_TIMEOUT_SECONDS = 5
DEFAULT_TOTAL_TIMEOUT_SECONDS = 15
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1
RETRYABLE_NETWORK_ERRORS = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.ReadError,
    httpx.ReadTimeout,
)


class NexusRestClientError(Exception):
    """Raised when a Nexus REST request cannot produce valid JSON."""


@dataclass(frozen=True)
class NexusJsonResponse:
    """A JSON response with the upstream HTTP status required by domain gateways."""

    status_code: int
    payload: Any


class NexusRestClient:
    """Perform authenticated Nexus REST requests with bounded retries."""

    def __init__(
        self,
        base_url: str,
        headers: Mapping[str, str],
        verify: bool | str,
        timeout: float = DEFAULT_REQUEST_TIMEOUT_SECONDS,
        total_timeout: float = DEFAULT_TOTAL_TIMEOUT_SECONDS,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_delay: float = DEFAULT_RETRY_DELAY_SECONDS,
    ) -> None:
        if not 0 < timeout <= DEFAULT_REQUEST_TIMEOUT_SECONDS:
            raise ValueError(
                f'timeout must be between 0 and {DEFAULT_REQUEST_TIMEOUT_SECONDS}.'
            )
        if not 0 < total_timeout <= DEFAULT_TOTAL_TIMEOUT_SECONDS:
            raise ValueError(
                f'total_timeout must be between 0 and {DEFAULT_TOTAL_TIMEOUT_SECONDS}.'
            )
        if not 1 <= max_retries <= DEFAULT_MAX_RETRIES:
            raise ValueError(
                f'max_retries must be between 1 and {DEFAULT_MAX_RETRIES}.'
            )
        if not 0 <= retry_delay <= DEFAULT_RETRY_DELAY_SECONDS:
            raise ValueError(
                f'retry_delay must be between 0 and {DEFAULT_RETRY_DELAY_SECONDS}.'
            )

        self._base_url = base_url.rstrip('/')
        self._headers = dict(headers)
        self._verify = verify
        self._timeout = timeout
        self._total_timeout = total_timeout
        self._max_retries = max_retries
        self._retry_delay = retry_delay

    def get_json(
        self,
        path: str,
        params: Mapping[str, Any] | None = None,
        accepted_status_codes: Collection[int] = (),
    ) -> NexusJsonResponse:
        return async_to_sync(self._request_json)(
            'GET',
            path,
            params=params,
            accepted_status_codes=accepted_status_codes,
        )

    def post_json(self, path: str, payload: Any) -> NexusJsonResponse:
        return async_to_sync(self._request_json)('POST', path, json=payload)

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        accepted_status_codes: Collection[int] = (),
    ) -> NexusJsonResponse:
        logged_path = urlsplit(path).path
        try:
            return await asyncio.wait_for(
                self._request_json_with_client(
                    method,
                    path,
                    logged_path,
                    params=params,
                    json=json,
                    accepted_status_codes=accepted_status_codes,
                ),
                timeout=self._total_timeout,
            )
        except asyncio.TimeoutError:
            self._raise_timeout_error(method, logged_path, 0)
        except OSError as error:
            self._raise_request_error(
                'Nexus REST client initialization failed',
                method,
                logged_path,
                0,
                error,
            )

    async def _request_json_with_client(
        self,
        method: str,
        path: str,
        logged_path: str,
        *,
        params: Mapping[str, Any] | None,
        json: Any,
        accepted_status_codes: Collection[int],
    ) -> NexusJsonResponse:
        async with httpx.AsyncClient(verify=self._verify) as client:
            response, attempt = await self._request_with_retries(
                client,
                method,
                path,
                logged_path,
                params=params,
                json=json,
                accepted_status_codes=accepted_status_codes,
            )
        return NexusJsonResponse(
            status_code=response.status_code,
            payload=self._decode_json(response, method, logged_path, attempt),
        )

    async def _request_with_retries(
        self,
        client: httpx.AsyncClient,
        method: str,
        path: str,
        logged_path: str,
        *,
        params: Mapping[str, Any] | None,
        json: Any,
        accepted_status_codes: Collection[int],
    ) -> tuple[httpx.Response, int]:
        url = f'{self._base_url}/{path.lstrip("/")}'
        deadline = time.monotonic() + self._total_timeout
        for attempt in range(self._max_retries):
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                self._raise_timeout_error(method, logged_path, attempt)

            request_error: Exception | None = None
            try:
                response = await self._send_request(
                    client,
                    method,
                    url,
                    params=params,
                    json=json,
                    timeout=min(self._timeout, remaining_time),
                    accepted_status_codes=accepted_status_codes,
                )
            except (httpx.HTTPStatusError, httpx.RequestError) as error:
                request_error = error
                should_retry = self._should_retry(method, error)
            except OSError as error:
                request_error = error
                should_retry = False

            if request_error is not None:
                if not should_retry or attempt == self._max_retries - 1:
                    self._raise_request_error(
                        'Nexus REST request failed',
                        method,
                        logged_path,
                        attempt,
                        request_error,
                    )

                remaining_time = deadline - time.monotonic()
                if remaining_time <= self._retry_delay:
                    self._raise_request_error(
                        'Nexus REST retry budget exhausted',
                        method,
                        logged_path,
                        attempt,
                        request_error,
                    )
                logger.warning(
                    'Retrying Nexus REST request: method=%s path=%s next_attempt=%d/%d '
                    'status_code=%s error_type=%s',
                    method,
                    logged_path,
                    attempt + 2,
                    self._max_retries,
                    self._get_error_status_code(request_error),
                    type(request_error).__name__,
                )
                await asyncio.sleep(self._retry_delay)
                continue

            return response, attempt

        raise AssertionError('Nexus REST retry loop ended without a response.')

    async def _send_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None,
        json: Any,
        timeout: float,
        accepted_status_codes: Collection[int],
    ) -> httpx.Response:
        response = await client.request(
            method=method,
            url=url,
            params=params,
            json=json,
            headers=self._headers,
            timeout=timeout,
        )
        if response.status_code not in accepted_status_codes:
            response.raise_for_status()
        return response

    @staticmethod
    def _should_retry(
        method: str,
        error: httpx.HTTPStatusError | httpx.RequestError,
    ) -> bool:
        if method != 'GET':
            return False
        if isinstance(error, httpx.HTTPStatusError):
            return (
                error.response.status_code == 429
                or 500 <= error.response.status_code < 600
            )
        return (
            isinstance(error, RETRYABLE_NETWORK_ERRORS)
            and not NexusRestClient._has_tls_error(error)
        )

    @staticmethod
    def _has_tls_error(error: Exception) -> bool:
        current_error: BaseException | None = error
        while current_error is not None:
            if isinstance(current_error, ssl.SSLError):
                return True
            next_error = current_error.__cause__ or current_error.__context__
            if next_error is current_error:
                break
            current_error = next_error
        return False

    def _raise_request_error(
        self,
        message: str,
        method: str,
        logged_path: str,
        attempt: int,
        error: Exception,
    ) -> NoReturn:
        logger.error(
            '%s: method=%s path=%s attempt=%d/%d status_code=%s error_type=%s',
            message,
            method,
            logged_path,
            attempt + 1,
            self._max_retries,
            self._get_error_status_code(error),
            type(error).__name__,
            exc_info=(type(error), error, error.__traceback__),
        )
        raise NexusRestClientError('Nexus REST request failed.') from error

    def _decode_json(
        self,
        response: httpx.Response,
        method: str,
        logged_path: str,
        attempt: int,
    ) -> Any:
        try:
            payload = response.json()
        except ValueError as error:
            logger.error(
                'Nexus REST returned invalid JSON: method=%s path=%s status_code=%s '
                'attempt=%d/%d error_type=%s',
                method,
                logged_path,
                response.status_code,
                attempt + 1,
                self._max_retries,
                type(error).__name__,
                exc_info=True,
            )
            raise NexusRestClientError('Nexus returned invalid JSON.') from error
        return payload

    def _raise_timeout_error(
        self,
        method: str,
        logged_path: str,
        attempt: int,
        status_code: int | None = None,
    ) -> NoReturn:
        logger.error(
            'Nexus REST request timed out: method=%s path=%s attempt=%d/%d '
            'status_code=%s error_type=%s',
            method,
            logged_path,
            attempt + 1,
            self._max_retries,
            status_code,
            'RequestDeadlineExceeded',
        )
        raise NexusRestClientError('Nexus REST request timed out.')

    @staticmethod
    def _get_error_status_code(error: Exception) -> int | None:
        response = getattr(error, 'response', None)
        return getattr(response, 'status_code', None)


def create_nexus_rest_client() -> NexusRestClient:
    """Build a secure client for the Nexus environment of this deployment."""
    try:
        mdma_config = MdmaConfig.get_instance(download_cert=False)
        environment = mdma_config.environment
        token = mdma_config.labvantage_rest_token
    except (AttributeError, AzureError, KeyError, TypeError, ValueError) as error:
        logger.error(
            'Nexus client configuration is unavailable: error_type=%s',
            type(error).__name__,
            exc_info=True,
        )
        raise NexusRestClientError('Nexus client configuration is unavailable.') from error

    if not all(
        isinstance(value, str) and value
        for value in (environment, token)
    ):
        logger.error('Nexus client configuration is incomplete.')
        raise NexusRestClientError('Nexus client configuration is unavailable.')

    return NexusRestClient(
        base_url=f'https://{environment}/labvantage/rest/',
        headers={
            'authorization': f'Token {token}',
        },
        verify=True,
    )
