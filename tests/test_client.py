"""Tests for shango_tbn_connector.

Confirmed against TBN API spec v1.0 (Burhan Yanbolu, 2026-05-28).
Run with: pytest tests/ -v
"""

import json
from unittest.mock import MagicMock, patch

import pytest
import requests

from shango_tbn_connector import (
    TBNClient,
    TBNAuthError,
    TBNConnectionError,
    TBNTimeoutError,
    TBNValidationError,
)


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def client():
    """Return a TBNClient with test credentials."""
    return TBNClient(api_key="tbn_test_12345", base_url="https://test.tbn.local")


@pytest.fixture
def mock_response():
    """Factory for mock requests.Response objects."""
    def _make(status_code=200, json_data=None, content=None):
            # Support 201 CREATED for attest endpoint
        resp = MagicMock(spec=requests.Response)
        resp.status_code = status_code
        resp.content = True
        resp.reason = "OK"
        if json_data is not None:
            resp.json.return_value = json_data
        if content is not None:
            resp.content = content
            resp.json.side_effect = json.JSONDecodeError("test", "", 0)
        return resp
    return _make


# ------------------------------------------------------------------
# Sample TBN API Response (confirmed spec v1.0)
# ------------------------------------------------------------------

def sample_attestation_response():
    """Return a mock attestation response matching TBN API spec v1.0."""
    return {
        "receipt_id": "tbn_vr_a1b2c3d4e5f6",
        "attestation_id": "550e8400-e29b-41d4-a716-446655440000",
        "agent_id": "salesforce-agent-001",
        "decision": "BLOCKED",
        "decision_hash": "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "signature": "base64encodedsignature==",
        "signature_algorithm": "RSA-PSS-SHA256",
        "timestamp": "2026-05-28T10:00:00Z",
        "frameworks": ["EU AI Act Art. 52", "UK GDPR Art. 22"],
        "verification_url": "https://tbn.hardinai.co.uk/api/verify/receipt/tbn_vr_a1b2c3d4e5f6",
        "version": "2.0",
    }


def sample_verification_response():
    """Return a mock verification response matching TBN API spec v1.0."""
    return {
        "receipt_id": "tbn_vr_a1b2c3d4e5f6",
        "attestation_id": "550e8400-e29b-41d4-a716-446655440000",
        "agent_id": "salesforce-agent-001",
        "decision": "BLOCKED",
        "decision_hash": "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "signature": "base64encodedsignature==",
        "signature_algorithm": "RSA-PSS-SHA256",
        "timestamp": "2026-05-28T10:00:00Z",
        "verified_at": "2026-05-28T10:01:00Z",
        "valid": True,
        "frameworks": ["EU AI Act Art. 52", "UK GDPR Art. 22"],
        "verification_url": "https://tbn.hardinai.co.uk/api/verify/receipt/tbn_vr_a1b2c3d4e5f6",
        "version": "2.0",
    }


# ------------------------------------------------------------------
# Constructor Tests
# ------------------------------------------------------------------

class TestConstructor:
    def test_valid_api_key(self):
        c = TBNClient(api_key="valid_key")
        assert c.api_key == "valid_key"
        assert c.base_url == "https://tbn.hardinai.co.uk"
        assert c.timeout == 10
        assert c.max_retries == 3

    def test_custom_base_url(self):
        c = TBNClient(api_key="k", base_url="https://custom.tbn.io/")
        assert c.base_url == "https://custom.tbn.io"

    def test_missing_api_key_raises(self):
        with pytest.raises(ValueError, match="api_key is required"):
            TBNClient(api_key="")

    def test_session_headers_set(self):
        c = TBNClient(api_key="test_key")
        assert c._session.headers["Authorization"] == "Bearer test_key"
        assert c._session.headers["Content-Type"] == "application/json"


# ------------------------------------------------------------------
# Attest Tests
# ------------------------------------------------------------------

class TestAttest:
    def test_success(self, client, mock_response):
        resp = mock_response(json_data=sample_attestation_response())

        with patch.object(client._session, "request", return_value=resp):
            result = client.attest({
                "agent_id": "salesforce-agent-001",
                "action": "update_contact",
                "decision": "BLOCKED",
            })

        assert result.receipt_id == "tbn_vr_a1b2c3d4e5f6"
        assert result.attestation_id == "550e8400-e29b-41d4-a716-446655440000"
        assert result.agent_id == "salesforce-agent-001"
        assert result.decision == "BLOCKED"
        assert result.decision_hash.startswith("sha256:")
        assert result.signature == "base64encodedsignature=="
        assert result.signature_algorithm == "RSA-PSS-SHA256"
        assert result.timestamp == "2026-05-28T10:00:00Z"
        assert "EU AI Act Art. 52" in result.frameworks
        assert result.verification_url == "https://tbn.hardinai.co.uk/api/verify/receipt/tbn_vr_a1b2c3d4e5f6"
        assert result.version == "2.0"

    def test_decision_properties(self, client, mock_response):
        resp = mock_response(json_data=sample_attestation_response())

        with patch.object(client._session, "request", return_value=resp):
            result = client.attest({"agent_id": "a", "action": "w", "decision": "BLOCKED"})

        assert result.is_blocked is True
        assert result.is_allowed is False
        assert result.is_flagged is False

    def test_validation_error(self, client, mock_response):
        resp = mock_response(status_code=422, json_data={
            "message": "Missing required field: agent_id",
            "error": "validation_failed",
        })

        with patch.object(client._session, "request", return_value=resp):
            with pytest.raises(TBNValidationError) as exc:
                client.attest({})

        assert exc.value.status_code == 422
        assert "agent_id" in str(exc.value)

    def test_auth_error(self, client, mock_response):
        resp = mock_response(status_code=401, json_data={"message": "Invalid API key"})

        with patch.object(client._session, "request", return_value=resp):
            with pytest.raises(TBNAuthError):
                client.attest({"agent_id": "a", "action": "w", "decision": "ALLOWED"})


# ------------------------------------------------------------------
# Verify Tests
# ------------------------------------------------------------------

class TestVerify:
    def test_success(self, client, mock_response):
        resp = mock_response(json_data=sample_verification_response())

        with patch.object(client._session, "request", return_value=resp):
            result = client.verify("tbn_vr_a1b2c3d4e5f6")

        assert result.receipt_id == "tbn_vr_a1b2c3d4e5f6"
        assert result.valid is True
        assert result.verified_at == "2026-05-28T10:01:00Z"
        assert result.decision == "BLOCKED"
        assert result.signature_algorithm == "RSA-PSS-SHA256"

    def test_not_found(self, client, mock_response):
        resp = mock_response(status_code=404, json_data={"message": "Receipt not found"})

        with patch.object(client._session, "request", return_value=resp):
            with pytest.raises(TBNValidationError):
                client.verify("tbn_vr_missing")


# ------------------------------------------------------------------
# Health Tests
# ------------------------------------------------------------------

class TestHealth:
    def test_healthy(self, client, mock_response):
        resp = mock_response(json_data={
            "status": "healthy",
            "version": "2.0",
            "uptime_seconds": 86400,
            "latency_ms": 12.5,
        })

        with patch.object(client._session, "request", return_value=resp):
            result = client.health()

        assert result.is_healthy is True
        assert result.version == "2.0"
        assert result.latency_ms == 12.5

    def test_unhealthy(self, client, mock_response):
        resp = mock_response(json_data={
            "status": "degraded",
            "version": "2.0",
            "uptime_seconds": 100,
            "latency_ms": 5000.0,
        })

        with patch.object(client._session, "request", return_value=resp):
            result = client.health()

        assert result.is_healthy is False


# ------------------------------------------------------------------
# Connection & Retry Tests
# ------------------------------------------------------------------

class TestConnection:
    def test_timeout_with_retry(self, client):
        """Should retry on timeout and eventually raise TBNTimeoutError."""
        with patch.object(
            client._session, "request",
            side_effect=requests.exceptions.Timeout("Connection timed out")
        ):
            with pytest.raises(TBNTimeoutError) as exc:
                client.attest({"agent_id": "a", "action": "w", "decision": "ALLOWED"})

        assert "timed out" in str(exc.value).lower()

    def test_connection_error_with_retry(self, client):
        """Should retry on connection error and eventually raise TBNConnectionError."""
        with patch.object(
            client._session, "request",
            side_effect=requests.exceptions.ConnectionError("No route to host")
        ):
            with pytest.raises(TBNConnectionError) as exc:
                client.attest({"agent_id": "a", "action": "w", "decision": "ALLOWED"})

        assert "cannot connect" in str(exc.value).lower()

    def test_retry_then_success(self, client, mock_response):
        """Should succeed on retry after initial failure."""
        good = mock_response(json_data=sample_attestation_response())

        call_count = 0
        def _side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise requests.exceptions.ConnectionError("fail")
            return good

        with patch.object(client._session, "request", side_effect=_side_effect):
            result = client.attest({"agent_id": "a", "action": "w", "decision": "ALLOWED"})

        assert result.receipt_id == "tbn_vr_a1b2c3d4e5f6"
        assert call_count == 2  # Failed once, retried, succeeded


# ------------------------------------------------------------------
# Context Manager Tests
# ------------------------------------------------------------------

class TestContextManager:
    def test_with_statement(self):
        with TBNClient(api_key="test") as c:
            assert c.api_key == "test"

    def test_close(self):
        c = TBNClient(api_key="test")
        c.close()
