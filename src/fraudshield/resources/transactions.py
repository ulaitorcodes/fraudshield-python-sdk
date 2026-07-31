from __future__ import annotations

from typing import Any, Dict, Optional

from ..http import HttpClient
from ..models import Transaction


class TransactionsResource:
    """Access via ``client.transactions``."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def analyze(
        self,
        *,
        user_id: str,
        amount: float,
        currency: str,
        device_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        location: Optional[str] = None,
        recipient_id: Optional[str] = None,
        merchant_id: Optional[str] = None,      
        transaction_type: Optional[str] = None, 
        idempotency_key: Optional[str] = None,
        **extra: Any,
    ) -> Transaction:
        """Analyze a transaction for fraud risk.
        Maps to ``POST /analyze``. Extra keyword arguments are passed through
        as additional JSON fields, so new API parameters work without an SDK
        update.
        """
        payload: Dict[str, Any] = {
            "user_id": user_id,
            "amount": amount,
            "currency": currency,
            "device_id": device_id,
            "ip_address": ip_address,
            "location": location,
            "recipient_id": recipient_id,
            **extra,
        }
        # Drop None values so we don't send explicit nulls for fields the
        # caller didn't set (unless they passed them via **extra explicitly).
        payload = {k: v for k, v in payload.items() if v is not None}

        data = self._http.request(
            "POST",
            "/analyze",
            json=payload,
            idempotency_key=idempotency_key,
        )
        return Transaction(data)
