from __future__ import annotations

import os
from typing import Optional

import requests

from .http import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, HttpClient
from .resources import TransactionsResource

DEFAULT_BASE_URL = "https://api.fraudshield.io/api/v1"


class Client:
    """Entry point for the FraudShield SDK.

    Example::

        from fraudshield import Client

        client = Client(api_key="fs_test_...", base_url="https://fraudshield.io/api/v1")
        result = client.transactions.analyze(
            user_id="U123", amount=50000, currency="NGN", device_id="dev_1",
        )
        if result.is_blocked:
            raise PaymentError("Declined")

    Args:
        api_key: Your FraudShield API key. Falls back to the
            ``FRAUDSHIELD_API_KEY`` environment variable if not passed.
        base_url: API base URL, including version prefix (e.g.
            ``".../api/v1"``). Defaults to the production endpoint; override
            for self-hosted / staging / ngrok tunnels during development.
        timeout: Per-request timeout in seconds.
        max_retries: Automatic retries for connection errors and 429/5xx
            responses, with exponential backoff.
        session: Optionally supply your own ``requests.Session`` (e.g. for
            custom connection pooling or test mocking).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        session: Optional[requests.Session] = None,
    ) -> None:
        api_key = api_key or os.environ.get("FRAUDSHIELD_API_KEY")
        if not api_key:
            raise ValueError(
                "An API key is required. Pass api_key=... or set the "
                "FRAUDSHIELD_API_KEY environment variable."
            )

        self._http = HttpClient(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
            session=session,
        )

        self.transactions = TransactionsResource(self._http)

    def __repr__(self) -> str:
        return f"Client(base_url={self._http.base_url!r})"
