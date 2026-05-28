"""Shango TBN Connector — MIT-licensed integration layer for TBN Protocol.

Provides a clean Python client for TBN cryptographic attestation,
designed to integrate with Shango MID's governance engine.

Example:
    >>> from shango_tbn_connector import TBNClient
    >>> client = TBNClient(api_key="your-key", base_url="https://tbn.hardinai.co.uk")
    >>> response = client.attest({"agent_id": "agent-001", "action": "write"})
    >>> print(response.attestation_id)
"""

__version__ = "0.1.0"
__author__ = "Shango MID"
__license__ = "MIT"

from .client import TBNClient
from .models import AttestationResponse, VerificationResponse, HealthStatus
from .exceptions import (
    TBNError,
    TBNAuthError,
    TBNConnectionError,
    TBNValidationError,
    TBNTimeoutError,
)

__all__ = [
    "TBNClient",
    "AttestationResponse",
    "VerificationResponse",
    "HealthStatus",
    "TBNError",
    "TBNAuthError",
    "TBNConnectionError",
    "TBNValidationError",
    "TBNTimeoutError",
]
