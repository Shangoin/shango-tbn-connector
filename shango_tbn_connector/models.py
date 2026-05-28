"""Data models for TBN API responses.

Confirmed against TBN API spec v1.0 (Burhan Yanbolu, 2026-05-28).
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AttestationResponse:
    """Response from TBN attest endpoint.

    Represents a cryptographic receipt proving an action was recorded
    and attested by TBN Protocol.

    Confirmed fields from TBN API spec v1.0:
        receipt_id: TBN-issued verification receipt ID
        attestation_id: UUID for the attestation record
        agent_id: Identifier of the AI agent
        decision: Shango's enforcement decision (ALLOWED|FLAGGED|BLOCKED)
        decision_hash: sha256 hash of the decision payload
        signature: Base64-encoded RSA-PSS-SHA256 signature
        signature_algorithm: Always "RSA-PSS-SHA256"
        timestamp: ISO8601 timestamp of attestation
        frameworks: Compliance frameworks attached (e.g., EU AI Act Art. 52)
        verification_url: Public URL to verify this receipt
        version: TBN API version
    """
    receipt_id: str
    attestation_id: str
    agent_id: str
    decision: str  # ALLOWED | FLAGGED | BLOCKED
    decision_hash: str
    signature: str
    signature_algorithm: str
    timestamp: str
    frameworks: list[str] = field(default_factory=list)
    verification_url: str = ""
    version: str = "2.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "attestation_id": self.attestation_id,
            "agent_id": self.agent_id,
            "decision": self.decision,
            "decision_hash": self.decision_hash,
            "signature": self.signature,
            "signature_algorithm": self.signature_algorithm,
            "timestamp": self.timestamp,
            "frameworks": self.frameworks,
            "verification_url": self.verification_url,
            "version": self.version,
        }

    @property
    def is_allowed(self) -> bool:
        return self.decision.upper() == "ALLOWED"

    @property
    def is_blocked(self) -> bool:
        return self.decision.upper() == "BLOCKED"

    @property
    def is_flagged(self) -> bool:
        return self.decision.upper() == "FLAGGED"


@dataclass(frozen=True)
class VerificationResponse:
    """Response from TBN verify endpoint.

    Proves an attestation receipt is valid, unmodified, and cryptographically
    signed by TBN Protocol.
    """
    receipt_id: str
    attestation_id: str
    agent_id: str
    decision: str
    decision_hash: str
    signature: str
    signature_algorithm: str
    timestamp: str
    verified_at: str
    valid: bool
    frameworks: list[str] = field(default_factory=list)
    verification_url: str = ""
    version: str = "2.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "attestation_id": self.attestation_id,
            "agent_id": self.agent_id,
            "decision": self.decision,
            "decision_hash": self.decision_hash,
            "signature": self.signature,
            "signature_algorithm": self.signature_algorithm,
            "timestamp": self.timestamp,
            "verified_at": self.verified_at,
            "valid": self.valid,
            "frameworks": self.frameworks,
            "verification_url": self.verification_url,
            "version": self.version,
        }


@dataclass(frozen=True)
class HealthStatus:
    """Response from TBN health endpoint."""
    status: str
    version: str
    uptime_seconds: int
    latency_ms: float

    @property
    def is_healthy(self) -> bool:
        return self.status.lower() == "healthy"
