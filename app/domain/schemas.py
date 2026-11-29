from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    AppointmentStatus,
    InvoiceStatus,
    PatientTier,
    PaymentMethod,
)


class ErrorResponse(BaseModel):
    """Standard OpenAPI error envelope returned for 4xx/5xx responses."""

    detail: str = Field(..., examples=["Doctor slot 10:30 on 2026-12-01 is already booked"])
    error_code: str = Field(..., examples=["CONFLICT_ERROR"])


class PatientCreate(BaseModel):
    """Payload to register a new clinic patient."""

    full_name: str = Field(..., min_length=2, max_length=120, examples=["Rahim Uddin"])
    phone: str = Field(
        ...,
        min_length=11,
        max_length=20,
        pattern=r"^[0-9+\-\s]+$",
        examples=["01711223344"],
    )
    age: int = Field(..., ge=0, le=120, examples=[65])
    tier: PatientTier = Field(default=PatientTier.REGULAR, examples=[PatientTier.SENIOR])
    email: str = Field(default="", max_length=120, examples=["rahim@example.com"])


class PatientOut(BaseModel):
    """Persisted patient record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str
    age: int
    tier: PatientTier
    email: str
    created_at: str


class DoctorCreate(BaseModel):
    """Payload to register a clinic physician."""

    full_name: str = Field(..., min_length=2, max_length=120, examples=["Dr. Nadia Islam"])
    specialization: str = Field(..., min_length=2, max_length=80, examples=["Cardiology"])
    license_code: str = Field(..., min_length=3, max_length=40, examples=["BMDC-44210"])
    consultation_fee: float = Field(..., gt=0, le=50000, examples=[1000.0])
    daily_capacity: int = Field(default=12, ge=1, le=50, examples=[12])


class DoctorOut(BaseModel):
    """Persisted doctor record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    specialization: str
    license_code: str
    consultation_fee: float
    daily_capacity: int
    created_at: str


class AppointmentCreate(BaseModel):
    """Payload to schedule a clinic appointment."""

    patient_id: int = Field(..., ge=1, examples=[1])
    doctor_id: int = Field(..., ge=1, examples=[1])
    visit_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", examples=["2026-12-01"])
    time_slot: str = Field(..., pattern=r"^\d{2}:\d{2}$", examples=["10:30"])
    reason: str = Field(default="General checkup", min_length=2, max_length=250)


class AppointmentOut(BaseModel):
    """Persisted appointment with joined patient and doctor summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    patient_name: str = ""
    doctor_name: str = ""
    visit_date: str
    time_slot: str
    reason: str
    status: AppointmentStatus
    created_at: str


class PrescriptionItem(BaseModel):
    """Single medication line recorded during a consultation."""

    medicine_name: str = Field(..., min_length=1, max_length=100, examples=["Atorvastatin 10mg"])
    dosage: str = Field(..., min_length=1, max_length=80, examples=["0+0+1 for 30 days"])
    cost: float = Field(..., ge=0, examples=[250.0])


class ConsultationCreate(BaseModel):
    """Payload to record physician diagnosis and prescriptions for a scheduled appointment."""

    appointment_id: int = Field(..., ge=1, examples=[1])
    vitals: str = Field(default="BP 120/80, Pulse 74", max_length=200)
    diagnosis: str = Field(..., min_length=3, max_length=500, examples=["Mild hypertension"])
    prescriptions: list[PrescriptionItem] = Field(default_factory=list)


class ConsultationOut(BaseModel):
    """Persisted clinical consultation summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int
    vitals: str
    diagnosis: str
    prescriptions: list[PrescriptionItem]
    medication_fee: float
    created_at: str


class InvoiceCreate(BaseModel):
    """Payload to generate an invoice using an explicit or patient-tier billing strategy."""

    appointment_id: int = Field(..., ge=1, examples=[1])
    strategy_override: str | None = Field(
        default=None,
        description="Optional billing strategy override: STANDARD, SENIOR, INSURED, FOLLOW_UP",
        examples=["SENIOR"],
    )


class InvoicePayRequest(BaseModel):
    """Payload to settle an unpaid invoice via a PaymentGateway adapter."""

    method: PaymentMethod = Field(..., examples=[PaymentMethod.BKASH])
    payer_reference: str = Field(default="01700000000", max_length=60)


class InvoiceOut(BaseModel):
    """Persisted invoice and settlement details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int
    patient_name: str = ""
    strategy_used: str
    base_fee: float
    medication_fee: float
    discount_amount: float
    insurance_covered: float
    net_payable: float
    status: InvoiceStatus
    payment_method: str | None = None
    transaction_id: str | None = None
    created_at: str
    paid_at: str | None = None


class NotificationOut(BaseModel):
    """Persisted notification and audit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    entity_id: int
    channel: str
    recipient: str
    message: str
    external_ref: str
    created_at: str


class DoctorUtilizationOut(BaseModel):
    """Aggregated visit and revenue metrics per doctor."""

    doctor_id: int
    doctor_name: str
    specialization: str
    total_appointments: int
    completed_appointments: int


class AnalyticsSummaryOut(BaseModel):
    """Operational KPI summary across all clinic modules."""

    total_patients: int
    total_doctors: int
    total_appointments: int
    scheduled_appointments: int
    completed_appointments: int
    cancelled_appointments: int
    total_billed_bdt: float
    total_collected_bdt: float
    outstanding_bdt: float
    doctor_utilization: list[DoctorUtilizationOut]
