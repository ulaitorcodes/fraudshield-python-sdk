"""Lightweight response models.

These wrap the raw JSON dict returned by the API so callers get both:
  - attribute access for every field the API returns (``result.risk_score``)
  - a few computed convenience properties (``result.is_blocked``)

They intentionally do *not* use a heavy validation library (pydantic, etc.)
so the SDK stays dependency-light and forward-compatible: new fields added
by the API show up automatically without an SDK release.
"""

from __future__ import annotations

from typing import Any, Dict


class Model:
    """Base class wrapping an API JSON object with attribute access."""

    def __init__(self, data: Dict[str, Any]) -> None:
        object.__setattr__(self, "_data", data)

    def __getattr__(self, name: str) -> Any:
        # Only called when normal attribute lookup fails.
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(
                f"{self.__class__.__name__!r} object has no attribute {name!r}"
            ) from None

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        return dict(self._data)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self._data!r})"


class Transaction(Model):
    """Response from ``client.transactions.analyze(...)``.

    Matches the live API shape, e.g.::

        {
            "id": "...", "user_id": "1", "amount": "5000.00", "currency": "USD",
            "risk_score": 0, "label": "low", "decision": "allow",
            "status": "approved", "decision_context": {...}, ...
        }
    """

    @property
    def is_blocked(self) -> bool:
        """True if the transaction was declined.

        The API uses ``decision`` (e.g. "allow" / "block" / "review") and a
        parallel ``status`` field (e.g. "approved" / "blocked" / "pending").
        Treated as blocked if either explicitly says so; adjust here if the
        API's actual decision vocabulary differs.
        """
        decision = (self._data.get("decision") or "").lower()
        status = (self._data.get("status") or "").lower()
        return decision in ("block", "blocked", "deny", "denied") or status in ("blocked", "declined", "denied")

    @property
    def is_review(self) -> bool:
        """True if the transaction was flagged for manual review."""
        decision = (self._data.get("decision") or "").lower()
        status = (self._data.get("status") or "").lower()
        return decision == "review" or status in ("review", "pending_review", "flagged")

    @property
    def triggered_rules(self):
        return self._data.get("decision_context", {}).get("triggered_rules", [])
