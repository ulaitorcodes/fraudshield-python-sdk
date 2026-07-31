import pytest

import fraudshield
from tests.conftest import BASE_URL

ALLOWED_RESPONSE = {
    "id": "e8574fdf-e94b-4279-90d5-23764d864816",
    "user_id": "1",
    "amount": "5000.00",
    "currency": "USD",
    "device_id": None,
    "ip_address": None,
    "location": "unknown",
    "recipient_id": None,
    "risk_score": 0,
    "label": "low",
    "decision": "allow",
    "status": "approved",
    "created_at": "2026-07-30T19:37:31.056718Z",
    "decision_context": {
        "triggered_rules": [],
        "high_severity_rules": [],
        "forced_block": False,
        "rule_details": [],
    },
    "ip_intelligence": None,
    "recipient_risk": None,
    "explanation": None,
}

BLOCKED_RESPONSE = {
    **ALLOWED_RESPONSE,
    "id": "f0000000-e94b-4279-90d5-23764d864817",
    "risk_score": 92,
    "label": "high",
    "decision": "block",
    "status": "blocked",
    "decision_context": {
        "triggered_rules": ["velocity_check", "device_mismatch"],
        "high_severity_rules": ["device_mismatch"],
        "forced_block": True,
        "rule_details": [],
    },
}


def test_analyze_sends_correct_request_and_parses_response(mock_api, client):
    mock_api.post(f"{BASE_URL}/analyze", json=ALLOWED_RESPONSE, status_code=200)

    result = client.transactions.analyze(
        user_id="1", amount=5000.00, currency="USD",
    )

    assert result.id == ALLOWED_RESPONSE["id"]
    assert result.risk_score == 0
    assert result.decision == "allow"
    assert result.is_blocked is False

    sent = mock_api.last_request
    assert sent.headers["Api-Key"] == "fs_test_123"
    assert sent.json() == {"user_id": "1", "amount": 5000.00, "currency": "USD"}


def test_analyze_omits_none_fields_from_payload(mock_api, client):
    mock_api.post(f"{BASE_URL}/analyze", json=ALLOWED_RESPONSE, status_code=200)

    client.transactions.analyze(
        user_id="1", amount=5000.00, currency="USD", device_id=None,
    )

    assert "device_id" not in mock_api.last_request.json()


def test_analyze_passthrough_extra_fields(mock_api, client):
    mock_api.post(f"{BASE_URL}/analyze", json=ALLOWED_RESPONSE, status_code=200)

    client.transactions.analyze(
        user_id="1", amount=5000.00, currency="USD", merchant_category="electronics",
    )

    assert mock_api.last_request.json()["merchant_category"] == "electronics"


def test_is_blocked_true_when_decision_is_block(mock_api, client):
    mock_api.post(f"{BASE_URL}/analyze", json=BLOCKED_RESPONSE, status_code=200)

    result = client.transactions.analyze(user_id="1", amount=50000, currency="NGN")

    assert result.is_blocked is True
    assert "velocity_check" in result.triggered_rules


def test_analyze_401_raises_authentication_error(mock_api, client):
    mock_api.post(
        f"{BASE_URL}/analyze",
        json={"error": "invalid api key"},
        status_code=401,
    )

    with pytest.raises(fraudshield.AuthenticationError):
        client.transactions.analyze(user_id="1", amount=100, currency="USD")


def test_analyze_422_raises_validation_error(mock_api, client):
    mock_api.post(
        f"{BASE_URL}/analyze",
        json={"error": "amount must be positive"},
        status_code=422,
    )

    with pytest.raises(fraudshield.ValidationError):
        client.transactions.analyze(user_id="1", amount=-5, currency="USD")


def test_analyze_500_raises_api_error_after_retries(mock_api):
    from fraudshield import Client

    c = Client(api_key="fs_test_123", base_url=BASE_URL, max_retries=1)
    mock_api.post(f"{BASE_URL}/analyze", json={"error": "boom"}, status_code=500)

    with pytest.raises(fraudshield.APIError):
        c.transactions.analyze(user_id="1", amount=100, currency="USD")

    # initial attempt + 1 retry
    assert mock_api.call_count == 2


def test_idempotency_key_is_sent_as_header(mock_api, client):
    mock_api.post(f"{BASE_URL}/analyze", json=ALLOWED_RESPONSE, status_code=200)

    client.transactions.analyze(
        user_id="1", amount=100, currency="USD", idempotency_key="req-abc-123",
    )

    assert mock_api.last_request.headers["Idempotency-Key"] == "req-abc-123"
