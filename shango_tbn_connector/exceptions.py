"""Custom exceptions for Shango TBN Connector."""


class TBNError(Exception):
    """Base exception for all TBN connector errors."""

    def __init__(self, message: str, status_code: int | None = None, response_body: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_body = response_body or {}

    def __str__(self) -> str:
        if self.status_code:
            return f"[HTTP {self.status_code}] {self.message}"
        return self.message


class TBNAuthError(TBNError):
    """Raised when authentication fails (401, 403)."""
    pass


class TBNConnectionError(TBNError):
    """Raised when the TBN API is unreachable."""
    pass


class TBNValidationError(TBNError):
    """Raised when the request payload is invalid (400, 422)."""
    pass


class TBNTimeoutError(TBNError):
    """Raised when a request exceeds the configured timeout."""
    pass
