from unittest.mock import Mock

import pytest

from app.domain.enums import (
    AppointmentStatus,
    ClinicEventType,
    InvoiceStatus,
    PatientTier,
    PaymentMethod,
)
from app.domain.exceptions import ConflictError, PaymentFailedError
from app.domain.schemas import (
    AppointmentOut,
    ConsultationOut,
    DoctorOut,
    InvoiceCreate,
    InvoiceOut,
    InvoicePayRequest,
    PatientOut,
)
from app.patterns.adapter import PaymentGateway, PaymentReceipt
from app.patterns.observer import ClinicEventSubject
from app.repositories.interfaces import (
    AppointmentRepository,
    ConsultationRepository,
    DoctorRepository,
    InvoiceRepository,
    PatientRepository,
)
from app.services.billing_service import BillingService


def _build_billing_mocks():
    inv_repo = Mock(spec=InvoiceRepository)
    appt_repo = Mock(spec=AppointmentRepository)
    consult_repo = Mock(spec=ConsultationRepository)
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    bus = Mock(spec=ClinicEventSubject)
    gateway = Mock(spec=PaymentGateway)

    service = BillingService(
        invoice_repo=inv_repo,
        appointment_repo=appt_repo,
        consultation_repo=consult_repo,
        patient_repo=patient_repo,
        doctor_repo=doctor_repo,
        event_bus=bus,
        gateway_resolver=lambda _method, _ref="": gateway,
    )
    return service, inv_repo, appt_repo, consult_repo, patient_repo, doctor_repo, bus, gateway


@pytest.mark.unit
def test_generate_invoice_uses_patient_senior_tier_strategy():
    service, inv_repo, appt_repo, consult_repo, patient_repo, doctor_repo, _, _ = (
        _build_billing_mocks()
    )

    appt_repo.get_by_id.return_value = AppointmentOut(
        id=1,
        patient_id=1,
        doctor_id=1,
        visit_date="2026-12-01",
        time_slot="10:30",
        reason="Checkup",
        status=AppointmentStatus.COMPLETED,
        created_at="2026-11-29T00:00:00+00:00",
    )
    inv_repo.get_by_appointment.return_value = None
    doctor_repo.get_by_id.return_value = DoctorOut(
        id=1,
        full_name="Dr. Nadia",
        specialization="Cardiology",
        license_code="BMDC-44210",
        consultation_fee=1000.0,
        daily_capacity=12,
        created_at="2026-11-29T00:00:00+00:00",
    )
    patient_repo.get_by_id.return_value = PatientOut(
        id=1,
        full_name="Rahim",
        phone="01711223344",
        age=66,
        tier=PatientTier.SENIOR,
        email="",
        created_at="2026-11-29T00:00:00+00:00",
    )
    consult_repo.get_by_appointment.return_value = ConsultationOut(
        id=1,
        appointment_id=1,
        vitals="Normal",
        diagnosis="Stable",
        prescriptions=[],
        medication_fee=200.0,
        created_at="2026-11-29T00:00:00+00:00",
    )
    inv_repo.create.return_value = InvoiceOut(
        id=10,
        appointment_id=1,
        patient_name="Rahim",
        strategy_used="SENIOR_DISCOUNT",
        base_fee=1000.0,
        medication_fee=200.0,
        discount_amount=200.0,
        insurance_covered=0.0,
        net_payable=1000.0,
        status=InvoiceStatus.UNPAID,
        created_at="2026-11-29T00:00:00+00:00",
    )

    invoice = service.generate_invoice(InvoiceCreate(appointment_id=1))
    assert invoice.strategy_used == "SENIOR_DISCOUNT"
    assert invoice.net_payable == 1000.0
    inv_repo.create.assert_called_once_with(
        appointment_id=1,
        strategy_used="SENIOR_DISCOUNT",
        base_fee=1000.0,
        medication_fee=200.0,
        discount_amount=200.0,
        insurance_covered=0.0,
        net_payable=1000.0,
    )


@pytest.mark.unit
def test_pay_invoice_delegates_to_mocked_gateway_and_emits_event():
    service, inv_repo, appt_repo, _, patient_repo, _, bus, gateway = _build_billing_mocks()

    inv_repo.get_by_id.return_value = InvoiceOut(
        id=10,
        appointment_id=1,
        patient_name="Rahim",
        strategy_used="SENIOR_DISCOUNT",
        base_fee=1000.0,
        medication_fee=200.0,
        discount_amount=200.0,
        insurance_covered=0.0,
        net_payable=1000.0,
        status=InvoiceStatus.UNPAID,
        created_at="2026-11-29T00:00:00+00:00",
    )
    gateway.charge.return_value = PaymentReceipt(
        provider="BKASH",
        transaction_id="BKA-MOCK-01",
        amount_bdt=1000.0,
        status="SUCCESS",
        raw_reference="INV-10",
    )
    inv_repo.mark_paid.return_value = InvoiceOut(
        id=10,
        appointment_id=1,
        patient_name="Rahim",
        strategy_used="SENIOR_DISCOUNT",
        base_fee=1000.0,
        medication_fee=200.0,
        discount_amount=200.0,
        insurance_covered=0.0,
        net_payable=1000.0,
        status=InvoiceStatus.PAID,
        payment_method="BKASH",
        transaction_id="BKA-MOCK-01",
        created_at="2026-11-29T00:00:00+00:00",
        paid_at="2026-11-29T00:01:00+00:00",
    )
    appt_repo.get_by_id.return_value = AppointmentOut(
        id=1,
        patient_id=1,
        doctor_id=1,
        visit_date="2026-12-01",
        time_slot="10:30",
        reason="Checkup",
        status=AppointmentStatus.COMPLETED,
        created_at="2026-11-29T00:00:00+00:00",
    )
    patient_repo.get_by_id.return_value = PatientOut(
        id=1,
        full_name="Rahim",
        phone="01711223344",
        age=66,
        tier=PatientTier.SENIOR,
        email="",
        created_at="2026-11-29T00:00:00+00:00",
    )

    paid = service.pay_invoice(
        10, InvoicePayRequest(method=PaymentMethod.BKASH, payer_reference="01711223344")
    )
    assert paid.status == InvoiceStatus.PAID
    gateway.charge.assert_called_once_with(invoice_id=10, amount_bdt=1000.0)
    bus.notify.assert_called_once()
    assert bus.notify.call_args[0][0].event_type == ClinicEventType.INVOICE_PAID


@pytest.mark.unit
def test_pay_invoice_does_not_mark_paid_if_gateway_fails_or_already_paid():
    service, inv_repo, _, _, _, _, _, gateway = _build_billing_mocks()

    inv_repo.get_by_id.return_value = InvoiceOut(
        id=10,
        appointment_id=1,
        strategy_used="STANDARD",
        base_fee=500.0,
        medication_fee=0.0,
        discount_amount=0.0,
        insurance_covered=0.0,
        net_payable=500.0,
        status=InvoiceStatus.UNPAID,
        created_at="2026-11-29T00:00:00+00:00",
    )
    gateway.charge.side_effect = PaymentFailedError("Gateway timeout")

    with pytest.raises(PaymentFailedError, match="Gateway timeout"):
        service.pay_invoice(10, InvoicePayRequest(method=PaymentMethod.CARD))
    inv_repo.mark_paid.assert_not_called()

    inv_repo.get_by_id.return_value = InvoiceOut(
        id=10,
        appointment_id=1,
        strategy_used="STANDARD",
        base_fee=500.0,
        medication_fee=0.0,
        discount_amount=0.0,
        insurance_covered=0.0,
        net_payable=500.0,
        status=InvoiceStatus.PAID,
        payment_method="CASH",
        transaction_id="CASH-1",
        created_at="2026-11-29T00:00:00+00:00",
    )
    with pytest.raises(ConflictError, match="already paid"):
        service.pay_invoice(10, InvoicePayRequest(method=PaymentMethod.CASH))
