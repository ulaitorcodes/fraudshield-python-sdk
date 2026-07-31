"""Exception hierarchy for the FraudShield SDK.

All exceptions raised by the SDK inherit from ``FraudShieldError`` so callers
can catch broadly or narrowly as needed::

    try:
        client.transactions.analyze(...)
    except fraudshield.AuthenticationError:
        ...
    except fraudshield.FraudShieldError as e:
        ...
"""

from __future__ import annotations

from typing import Any, Optional


class FraudShieldError(Exception):
    """Base class for all FraudShield SDK errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        response_body: Any = None,
        request_id: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_body = response_body
        self.request_id = request_id

    def __str__(self) -> str:
        parts = [self.message]
        if self.status_code is not None:
            parts.append(f"(status_code={self.status_code})")
        if self.request_id:
            parts.append(f"(request_id={self.request_id})")
        return " ".join(parts)


class AuthenticationError(FraudShieldError):
    """Raised on 401 responses — invalid or missing API key / token."""


class PermissionDeniedError(FraudShieldError):
    """Raised on 403 responses — authenticated but not authorized."""


class NotFoundError(FraudShieldError):
    """Raised on 404 responses."""


class ValidationError(FraudShieldError):
    """Raised on 400/422 responses — the request payload was rejected."""


class RateLimitError(FraudShieldError):
    """Raised on 429 responses."""

    def __init__(self, *args: Any, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.retry_after = retry_after


class APIError(FraudShieldError):
    """Raised on 5xx responses or other unexpected server errors."""


class APIConnectionError(FraudShieldError):
    """Raised when the request could not reach the server at all
    (DNS failure, connection refused, timeout, etc.)."""


def error_for_status(status_code: int, message: str, *, response_body: Any = None,
                      request_id: Optional[str] = None, retry_after: Optional[float] = None) -> FraudShieldError:
    """Map an HTTP status code to the appropriate typed exception."""
    if status_code == 401:
        return AuthenticationError(message, status_code=status_code, response_body=response_body, request_id=request_id)
    if status_code == 403:
        return PermissionDeniedError(message, status_code=status_code, response_body=response_body, request_id=request_id)
    if status_code == 404:
        return NotFoundError(message, status_code=status_code, response_body=response_body, request_id=request_id)
    if status_code in (400, 422):
        return ValidationError(message, status_code=status_code, response_body=response_body, request_id=request_id)
    if status_code == 429:
        return RateLimitError(message, status_code=status_code, response_body=response_body,
                               request_id=request_id, retry_after=retry_after)
    if status_code >= 500:
        return APIError(message, status_code=status_code, response_body=response_body, request_id=request_id)
    return FraudShieldError(message, status_code=status_code, response_body=response_body, request_id=request_id)
