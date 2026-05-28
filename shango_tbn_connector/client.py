"""TBN API Client — thin HTTP wrapper with error handling.

Confirmed against TBN API spec v1.0 (Burhan Yanbolu, 2026-05-28).

Design principle: The connector is plumbing, not policy.
All governance logic (CMA enforcement, BlackVault, etc.) stays in Shango's
proprietary engine. This client only handles auth + HTTP + parsing.
"""

import json
import time
from typing import Any
from urllib.parse import urljoin

import requests

from .exceptions import (
    TBNAuthError,
    TBNConnectionError,
    TBNError,
    TBNTimeoutError,
    TBNValidationError,
)
from .models import AttestationResponse, HealthStatus, VerificationResponse


class TBNClient:
    """Client for TBN Protocol cryptographic attestation.

    Args:
        api_key: TBN API key (e.g., "tbn_live_...").
        base_url: TBN API base URL. Defaults to production.
        timeout: Request timeout in seconds. Defaults to 10.
        max_retries: Number of retries on connection failure. Defaults to 3.

    Example:
        >>> client = TBNClient(api_key="tbn_live_...")
        >>> result = client.attest({"agent_id": "agent-001", "action": "write"})
        >>> print(result.receipt_id)
        >>> print(result.decision)  # ALLOWED | FLAGGED | BLOCKED
    """

    DEFAULT_BASE_URL = "https://tbn.hardinai.co.uk"
    DEFAULT_TIMEOUT = 10
    DEFAULT_MAX_RETRIES = 3

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ):
        if not api_key or not isinstance(api_key, str):
            raise ValueError("api_key is required and must be a string")

        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"shango-tbn-connector/{self._version}",
        })

    @property
    def _version(self) -> str:
        from . import __version__
        return __version__

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request with retry logic and error handling."""
        url = urljoin(self.base_url + "/", path.lstrip("/"))
        last_exception: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._session.request(
                    method=method,
                    url=url,
                    json=payload,
                    params=params,
                    timeout=self.timeout,
                )
                return self._handle_response(response)

            except requests.exceptions.Timeout as exc:
                last_exception = TBNTimeoutError(
                    f"Request timed out after {self.timeout}s (attempt {attempt}/{self.max_retries})"
                )
            except requests.exceptions.ConnectionError as exc:
                last_exception = TBNConnectionError(
                    f"Cannot connect to TBN API at {self.base_url} (attempt {attempt}/{self.max_retries})"
                )

            if attempt < self.max_retries:
                time.sleep(0.5 * attempt)  # Exponential backoff: 0.5s, 1s, 1.5s

        raise last_exception or TBNConnectionError("Unknown connection error")

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        """Parse response and raise appropriate exceptions on errors."""
        try:
            body = response.json() if response.content else {}
        except json.JSONDecodeError:
            body = {"raw": response.text}

        if response.status_code in (200, 201):
            return body

        message = body.get("message", body.get("error", response.reason))

        if response.status_code in (401, 403):
            raise TBNAuthError(message, status_code=response.status_code, response_body=body)
        elif response.status_code in (400, 404, 422):
            raise TBNValidationError(message, status_code=response.status_code, response_body=body)
        elif response.status_code >= 500:
            raise TBNConnectionError(message, status_code=response.status_code, response_body=body)
        else:
            raise TBNError(message, status_code=response.status_code, response_body=body)

    # ------------------------------------------------------------------
    # Public API — 3 endpoints (confirmed by Burhan 2026-05-28)
    # ------------------------------------------------------------------

    def attest(self, data: dict[str, Any]) -> AttestationResponse:
        """Create a cryptographic attestation for an action.

        Sends Shango's enforcement decision to TBN for cryptographic signing.
        TBN does not make the decision — it attests to the decision Shango made.

        Args:
            data: Action payload. Must include at minimum:
                - agent_id: Identifier of the AI agent
                - action: Description of the action being attested
                - decision: Shango's enforcement decision (ALLOWED|FLAGGED|BLOCKED)
                Additional fields are passed through as metadata.

        Returns:
            AttestationResponse with receipt_id, signature, decision proof, etc.

        Raises:
            TBNValidationError: If payload is malformed.
            TBNAuthError: If API key is invalid.
            TBNConnectionError: If TBN API is unreachable.
        """
        body = self._request("POST", "attest", payload=data)
        return AttestationResponse(
            receipt_id=body.get("receipt_id", ""),
            attestation_id=body.get("attestation_id", ""),
            agent_id=body.get("agent_id", data.get("agent_id", "")),
            decision=body.get("decision", ""),
            decision_hash=body.get("decision_hash", ""),
            signature=body.get("signature", ""),
            signature_algorithm=body.get("signature_algorithm", "RSA-PSS-SHA256"),
            timestamp=body.get("timestamp", ""),
            frameworks=body.get("frameworks", []),
            verification_url=body.get("verification_url", ""),
            version=body.get("version", "2.0"),
        )

    def verify(self, receipt_id: str) -> VerificationResponse:
        """Verify a previously created attestation receipt.

        Args:
            receipt_id: The receipt_id returned by attest().

        Returns:
            VerificationResponse with validity proof and metadata.

        Raises:
            TBNValidationError: If receipt_id is malformed or not found.
            TBNAuthError: If API key is invalid.
        """
        body = self._request("GET", f"verify/{receipt_id}")
        return VerificationResponse(
            receipt_id=body.get("receipt_id", receipt_id),
            attestation_id=body.get("attestation_id", ""),
            agent_id=body.get("agent_id", ""),
            decision=body.get("decision", ""),
            decision_hash=body.get("decision_hash", ""),
            signature=body.get("signature", ""),
            signature_algorithm=body.get("signature_algorithm", "RSA-PSS-SHA256"),
            timestamp=body.get("timestamp", ""),
            verified_at=body.get("verified_at", ""),
            valid=body.get("valid", False),
            frameworks=body.get("frameworks", []),
            verification_url=body.get("verification_url", ""),
            version=body.get("version", "2.0"),
        )

    def health(self) -> HealthStatus:
        """Check TBN API health and latency.

        Returns:
            HealthStatus with service state and performance metrics.

        Raises:
            TBNConnectionError: If TBN API is completely unreachable.
        """
        body = self._request("GET", "health")
        return HealthStatus(
            status=body.get("status", "unknown"),
            version=body.get("version", "unknown"),
            uptime_seconds=body.get("uptime_seconds", 0),
            latency_ms=body.get("latency_ms", 0.0),
        )

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    def __enter__(self) -> "TBNClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
