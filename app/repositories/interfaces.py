from abc import ABC, abstractmethod

from app.domain.enums import AppointmentStatus, ChannelType, InvoiceStatus
from app.domain.schemas import (
    AppointmentCreate,
    AppointmentOut,
    ConsultationCreate,
    ConsultationOut,
    DoctorCreate,
    DoctorOut,
    DoctorUtilizationOut,
    InvoiceOut,
    NotificationOut,
    PatientCreate,
    PatientOut,
)


class PatientRepository(ABC):
    """Abstract persistence contract for Patient records."""

    @abstractmethod
    def create(self, payload: PatientCreate) -> PatientOut: ...

    @abstractmethod
    def get_by_id(self, patient_id: int) -> PatientOut | None: ...

    @abstractmethod
    def get_by_phone(self, phone: str) -> PatientOut | None: ...

    @abstractmethod
    def list_all(self, query: str | None = None) -> list[PatientOut]: ...


class DoctorRepository(ABC):
    """Abstract persistence contract for Doctor records."""

    @abstractmethod
    def create(self, payload: DoctorCreate) -> DoctorOut: ...

    @abstractmethod
    def get_by_id(self, doctor_id: int) -> DoctorOut | None: ...

    @abstractmethod
    def get_by_license(self, license_code: str) -> DoctorOut | None: ...

    @abstractmethod
    def list_all(self, specialization: str | None = None) -> list[DoctorOut]: ...


class AppointmentRepository(ABC):
    """Abstract persistence contract for Appointment scheduling."""

    @abstractmethod
    def create(self, payload: AppointmentCreate) -> AppointmentOut: ...

    @abstractmethod
    def get_by_id(self, appointment_id: int) -> AppointmentOut | None: ...

    @abstractmethod
    def find_active_slot(
        self, doctor_id: int, visit_date: str, time_slot: str
    ) -> AppointmentOut | None: ...

    @abstractmethod
    def count_active_for_doctor_on_date(self, doctor_id: int, visit_date: str) -> int: ...

    @abstractmethod
    def update_status(self, appointment_id: int, status: AppointmentStatus) -> AppointmentOut: ...

    @abstractmethod
    def list_all(self, status: AppointmentStatus | None = None) -> list[AppointmentOut]: ...


class ConsultationRepository(ABC):
    """Abstract persistence contract for clinical consultations."""

    @abstractmethod
    def create(self, payload: ConsultationCreate, medication_fee: float) -> ConsultationOut: ...

    @abstractmethod
    def get_by_appointment(self, appointment_id: int) -> ConsultationOut | None: ...

    @abstractmethod
    def list_all(self) -> list[ConsultationOut]: ...


class InvoiceRepository(ABC):
    """Abstract persistence contract for invoices and payments."""

    @abstractmethod
    def create(
        self,
        appointment_id: int,
        strategy_used: str,
        base_fee: float,
        medication_fee: float,
        discount_amount: float,
        insurance_covered: float,
        net_payable: float,
    ) -> InvoiceOut: ...

    @abstractmethod
    def get_by_id(self, invoice_id: int) -> InvoiceOut | None: ...

    @abstractmethod
    def get_by_appointment(self, appointment_id: int) -> InvoiceOut | None: ...

    @abstractmethod
    def mark_paid(
        self,
        invoice_id: int,
        payment_method: str,
        transaction_id: str,
        status: InvoiceStatus = InvoiceStatus.PAID,
    ) -> InvoiceOut: ...

    @abstractmethod
    def list_all(self) -> list[InvoiceOut]: ...


class NotificationRepository(ABC):
    """Abstract persistence contract for event notifications and audit logs."""

    @abstractmethod
    def create(
        self,
        event_type: str,
        entity_id: int,
        channel: ChannelType,
        recipient: str,
        message: str,
        external_ref: str,
    ) -> NotificationOut: ...

    @abstractmethod
    def list_all(self, limit: int = 50) -> list[NotificationOut]: ...


class AnalyticsRepository(ABC):
    """Abstract read-model contract for clinic operational metrics."""

    @abstractmethod
    def get_doctor_utilization(self) -> list[DoctorUtilizationOut]: ...
