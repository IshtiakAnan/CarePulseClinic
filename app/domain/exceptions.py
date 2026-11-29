class DomainError(Exception):
    """Base exception for CarePulse clinic domain rule violations."""

    status_code: int = 400


class ValidationError(DomainError):
    """Raised when input arguments violate domain validation rules."""

    status_code = 400


class NotFoundError(DomainError):
    """Raised when a requested domain aggregate does not exist."""

    status_code = 404


class ConflictError(DomainError):
    """Raised on conflicting state transitions or duplicate bookings/records."""

    status_code = 409


class PaymentFailedError(DomainError):
    """Raised when an external payment gateway rejects a charge attempt."""

    status_code = 402
