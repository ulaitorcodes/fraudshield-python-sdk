"""Internal HTTP transport. Not part of the public API surface."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests

from .exceptions import APIConnectionError, error_for_status

DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class HttpClient:
    """Thin wrapper around ``requests.Session`` shared by all resources."""

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        *,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        session: Optional[requests.Session] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = session or requests.Session()
        self._extra_headers = extra_headers or {}

    def _headers(self, *, idempotency_key: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "fraudshield-python/0.1.0",
        }
        headers.update(self._extra_headers)
        
        if self.api_key:
            headers["Authorization"] = f"Api-Key {self.api_key}"

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        return headers

    def request(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = self._headers(idempotency_key=idempotency_key)

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    json=json,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(_backoff_delay(attempt))
                    continue
                raise APIConnectionError(f"Failed to reach {url}: {exc}") from exc

            if response.status_code < 400:
                if not response.content:
                    return {}
                return response.json()

            if response.status_code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                retry_after = _parse_retry_after(response.headers.get("Retry-After"))
                time.sleep(retry_after if retry_after is not None else _backoff_delay(attempt))
                continue

            raise _build_error(response)

        # Unreachable, but keeps type checkers happy.
        raise APIConnectionError(str(last_exc) if last_exc else "request failed")


def _backoff_delay(attempt: int) -> float:
    return min(2 ** attempt * 0.5, 8.0)


def _parse_retry_after(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _build_error(response: requests.Response):
    request_id = response.headers.get("X-Request-Id")
    retry_after = _parse_retry_after(response.headers.get("Retry-After"))
    try:
        body = response.json()
        message = body.get("message") or body.get("error") or response.text
    except ValueError:
        body = response.text
        message = body or f"HTTP {response.status_code}"

    return error_for_status(
        response.status_code,
        str(message),
        response_body=body,
        request_id=request_id,
        retry_after=retry_after,
    )
