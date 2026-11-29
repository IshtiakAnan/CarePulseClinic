from typing import Callable

from app.domain.enums import AppointmentStatus, ClinicEventType, InvoiceStatus, PaymentMethod
from app.domain.exceptions import ConflictError, NotFoundError
from app.domain.schemas import InvoiceCreate, InvoiceOut, InvoicePayRequest
from app.patterns.adapter import (
    BkashGatewayAdapter,
    CardStripeGatewayAdapter,
    CashGatewayAdapter,
    PaymentGateway,
)
from app.patterns.observer import ClinicEvent, ClinicEventSubject
from app.patterns.strategy import InvoiceCalculator, resolve_billing_strategy
from app.repositories.interfaces import (
    AppointmentRepository,
    ConsultationRepository,
    DoctorRepository,
    InvoiceRepository,
    PatientRepository,
)


def default_gateway_resolver(method: PaymentMethod, payer_reference: str = "") -> PaymentGateway:
    """Resolve a PaymentMethod into its concrete PaymentGateway adapter."""
    if method == PaymentMethod.BKASH:
        msisdn = payer_reference.strip() or "01700000000"
        return BkashGatewayAdapter(msisdn=msisdn)
    if method == PaymentMethod.CARD:
        token = payer_reference.strip() or "tok_clinic_visa"
        return CardStripeGatewayAdapter(card_token=token)
    return CashGatewayAdapter()


class BillingService:
    """Module 4: Computes invoices via Strategy and settles payments via Adapter."""

    def __init__(
        self,
        invoice_repo: InvoiceRepository,
        appointment_repo: AppointmentRepository,
        consultation_repo: ConsultationRepository,
        patient_repo: PatientRepository,
        doctor_repo: DoctorRepository,
        event_bus: ClinicEventSubject,
        gateway_resolver: Callable[[PaymentMethod, str], PaymentGateway] = default_gateway_resolver,
    ) -> None:
        self._invoices = invoice_repo
        self._appointments = appointment_repo
        self._consultations = consultation_repo
        self._patients = patient_repo
        self._doctors = doctor_repo
        self._event_bus = event_bus
        self._gateway_resolver = gateway_resolver

    def generate_invoice(self, payload: InvoiceCreate) -> InvoiceOut:
        appt = self._appointments.get_by_id(payload.appointment_id)
        if appt is None:
            raise NotFoundError(f"Appointment #{payload.appointment_id} not found")
        if appt.status != AppointmentStatus.COMPLETED:
            raise ConflictError("Invoice can only be generated for completed appointments")
        if self._invoices.get_by_appointment(payload.appointment_id) is not None:
            raise ConflictError(
                f"Invoice already exists for appointment #{payload.appointment_id}"
            )

        doctor = self._doctors.get_by_id(appt.doctor_id)
        patient = self._patients.get_by_id(appt.patient_id)
        if doctor is None or patient is None:
            raise NotFoundError("Associated doctor or patient record not found")

        consultation = self._consultations.get_by_appointment(payload.appointment_id)
        medication_fee = consultation.medication_fee if consultation else 0.0

        strategy_code = payload.strategy_override or patient.tier.value
        strategy = resolve_billing_strategy(strategy_code)
        breakdown = InvoiceCalculator(strategy).compute(
            base_fee=doctor.consultation_fee,
            medication_fee=medication_fee,
        )

        return self._invoices.create(
            appointment_id=payload.appointment_id,
            strategy_used=breakdown.strategy_name,
            base_fee=breakdown.base_fee,
            medication_fee=breakdown.medication_fee,
            discount_amount=breakdown.discount_amount,
            insurance_covered=breakdown.insurance_covered,
            net_payable=breakdown.net_payable,
        )

    def pay_invoice(self, invoice_id: int, payload: InvoicePayRequest) -> InvoiceOut:
        invoice = self.get_invoice(invoice_id)
        if invoice.status == InvoiceStatus.PAID:
            raise ConflictError(f"Invoice #{invoice_id} is already paid")

        gateway = self._gateway_resolver(payload.method, payload.payer_reference)
        receipt = gateway.charge(invoice_id=invoice_id, amount_bdt=invoice.net_payable)

        paid = self._invoices.mark_paid(
            invoice_id=invoice_id,
            payment_method=receipt.provider,
            transaction_id=receipt.transaction_id,
        )

        appt = self._appointments.get_by_id(invoice.appointment_id)
        patient = self._patients.get_by_id(appt.patient_id) if appt else None
        self._event_bus.notify(
            ClinicEvent(
                event_type=ClinicEventType.INVOICE_PAID,
                entity_id=invoice_id,
                message=(
                    f"Invoice #{invoice_id} settled via {receipt.provider} "
                    f"({receipt.amount_bdt} BDT, trx={receipt.transaction_id})"
                ),
                recipient=patient.phone if patient else "clinic-audit",
            )
        )
        return paid

    def get_invoice(self, invoice_id: int) -> InvoiceOut:
        invoice = self._invoices.get_by_id(invoice_id)
        if invoice is None:
            raise NotFoundError(f"Invoice #{invoice_id} not found")
        return invoice

    def list_invoices(self) -> list[InvoiceOut]:
        return self._invoices.list_all()
