from enum import Enum


class PatientTier(str, Enum):
    """Patient eligibility tier determining default billing discount strategy."""

    REGULAR = "REGULAR"
    SENIOR = "SENIOR"
    INSURED = "INSURED"


class AppointmentStatus(str, Enum):
    """Lifecycle states of a scheduled outpatient clinic appointment."""

    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PaymentMethod(str, Enum):
    """Supported payment settlement providers wrapped by PaymentGateway adapters."""

    BKASH = "BKASH"
    CARD = "CARD"
    CASH = "CASH"


class InvoiceStatus(str, Enum):
    """Payment settlement status of a generated clinic invoice."""

    UNPAID = "UNPAID"
    PAID = "PAID"


class ChannelType(str, Enum):
    """Notification delivery channel identifiers for Factory Method instantiation."""

    EMAIL = "EMAIL"
    SMS = "SMS"
    AUDIT_LOG = "AUDIT_LOG"


class ClinicEventType(str, Enum):
    """Domain events published on the Observer event bus."""

    APPOINTMENT_BOOKED = "APPOINTMENT_BOOKED"
    APPOINTMENT_CANCELLED = "APPOINTMENT_CANCELLED"
    CONSULTATION_COMPLETED = "CONSULTATION_COMPLETED"
    INVOICE_PAID = "INVOICE_PAID"
