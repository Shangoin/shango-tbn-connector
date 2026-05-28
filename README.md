# Shango TBN Connector

**Enterprise runtime governance for Salesforce & ServiceNow AI.**

This package provides a clean Python integration between [Shango MID](https://shango.in) and the [TBN Protocol](https://hardinai.co.uk) — cryptographic attestation infrastructure for AI agents.

Shango MID is the **proprietary enforcement layer**. TBN Protocol is the **open cryptographic infrastructure**. This connector is the MIT-licensed bridge between them.

```
┌─────────────────────────────────────────────┐
│  Shango MID — Proprietary Enforcement       │
│  (Governance Engine, BlackVault, Dashboard) │
└────────────────┬────────────────────────────┘
                 │  shango-tbn-connector (MIT)
                 │  Auth + Attest + Verify + Health
                 ▼
┌─────────────────────────────────────────────┐
│  TBN Protocol — Open Infrastructure (AGPL)  │
│  (Cryptographic Receipts, Attestation)      │
└─────────────────────────────────────────────┘
```

## Installation

```bash
pip install shango-tbn-connector
```

TBN Protocol is installed automatically as a dependency:
```bash
# Equivalent — both packages install
pip install shango-tbn-connector tbn-protocol
```

## Quick Start

```python
from shango_tbn_connector import TBNClient

# Initialise client with your TBN API key
client = TBNClient(api_key="tbn_live_...")

# 1. Attest — Create a cryptographic receipt for an action
# Shango enforces (ALLOWED|FLAGGED|BLOCKED). TBN attests and signs.
response = client.attest({
    "agent_id": "salesforce-agent-001",
    "action": "update_contact",
    "decision": "BLOCKED",  # Shango's enforcement decision
    "payload": {"contact_id": "003...", "field": "email"},
})
print(response.receipt_id)       # e.g., "tbn_vr_a1b2c3..."
print(response.decision)         # "BLOCKED"
print(response.signature)        # Cryptographic proof
print(response.frameworks)       # ["EU AI Act Art. 52", "UK GDPR Art. 22"]

# 2. Verify — Prove the receipt is valid and unmodified
proof = client.verify(response.receipt_id)
print(proof.valid)               # True
print(proof.decision_hash)       # sha256:...

# 3. Health — Check TBN API status
status = client.health()
print(status.is_healthy)         # True
print(status.latency_ms)         # e.g., 2.7
```

## Usage with Context Manager

```python
from shango_tbn_connector import TBNClient

with TBNClient(api_key="tbn_live_...") as client:
    response = client.attest({"agent_id": "agent-001", "action": "write"})
    # Session auto-closes on exit
```

## Error Handling

```python
from shango_tbn_connector import (
    TBNClient,
    TBNAuthError,
    TBNValidationError,
    TBNConnectionError,
    TBNTimeoutError,
)

client = TBNClient(api_key="tbn_live_...")

try:
    result = client.attest({"agent_id": "agent-001", "action": "write"})
except TBNAuthError:
    # Invalid API key — check credentials
    pass
except TBNValidationError as e:
    # Bad payload — e.response_body has details
    print(e.response_body)
except TBNConnectionError:
    # TBN API unreachable — check network or use fallback
    pass
except TBNTimeoutError:
    # Request timed out — retry or degrade gracefully
    pass
```

## Configuration

```python
from shango_tbn_connector import TBNClient

client = TBNClient(
    api_key="tbn_live_...",              # Required
    base_url="https://tbn.hardinai.co.uk",  # Optional (default: production)
    timeout=10,                           # Optional (default: 10s)
    max_retries=3,                        # Optional (default: 3)
)
```

## Retry Behaviour

The connector automatically retries on:
- **Connection errors** (DNS, network, TBN down)
- **Timeouts**

Retry strategy: exponential backoff (0.5s, 1s, 1.5s).

It does **not** retry on:
- **Auth errors** (401, 403) — your key is wrong
- **Validation errors** (400, 422) — your payload is wrong

## Architecture

This connector follows a strict design principle:

> **The connector is plumbing. The engine is the product.**

- `TBNClient` is a thin HTTP wrapper — no governance logic
- All enforcement (CMA layers, BlackVault, policy evaluation) lives in Shango's proprietary engine
- If a competitor reads this code, they learn nothing about Shango's enforcement model

## Enterprise Licensing

This connector is MIT-licensed and free to use. For production governance enforcement, contact [team@shango.in](mailto:team@shango.in).

| Layer | License | Owner |
|-------|---------|-------|
| TBN Protocol | AGPL-3.0 | Hardin AI Solutions |
| This Connector | MIT | Shango MID |
| Shango Engine | Proprietary | Shango MID |

## Support

- **TBN Protocol questions:** [info@hardinai.co.uk](mailto:info@hardinai.co.uk)
- **Shango MID licensing:** [team@shango.in](mailto:team@shango.in)
- **Connector issues:** Open a GitHub issue (when repo is public)

## Changelog

### 0.1.0 (2026-05-28)
- MVP release: Auth + Attest + Verify + Health
- Retry with exponential backoff
- Comprehensive error handling
- Full test coverage
