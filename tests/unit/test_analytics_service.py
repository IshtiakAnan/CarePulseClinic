from unittest.mock import Mock

import pytest

from app.domain.enums import AppointmentStatus, InvoiceStatus, PatientTier
from app.domain.schemas import (
    AppointmentOut,
    DoctorOut,
    DoctorUtilizationOut,
    InvoiceOut,
    PatientOut,
)
from app.repositories.interfaces import (
    AnalyticsRepository,
    AppointmentRepository,
    DoctorRepository,
    InvoiceRepository,
    PatientRepository,
)
from app.services.analytics_service import AnalyticsService


@pytest.mark.unit
def test_analytics_summary_aggregates_revenue_and_statuses_with_mocks():
    p_repo = Mock(spec=PatientRepository)
    d_repo = Mock(spec=DoctorRepository)
    a_repo = Mock(spec=AppointmentRepository)
    i_repo = Mock(spec=InvoiceRepository)
    an_repo = Mock(spec=AnalyticsRepository)

    p_repo.list_all.return_value = [
        PatientOut(
            id=1,
            full_name="A",
            phone="01711111111",
            age=25,
            tier=PatientTier.REGULAR,
            email="",
            created_at="2026-11-29",
        ),
        PatientOut(
            id=2,
            full_name="B",
            phone="01722222222",
            age=70,
            tier=PatientTier.SENIOR,
            email="",
            created_at="2026-11-29",
        ),
    ]
    d_repo.list_all.return_value = [
        DoctorOut(
            id=1,
            full_name="Dr. X",
            specialization="ENT",
            license_code="BMDC-111",
            consultation_fee=800.0,
            daily_capacity=10,
            created_at="2026-11-29",
        )
    ]
    a_repo.list_all.return_value = [
        AppointmentOut(
            id=1,
            patient_id=1,
            doctor_id=1,
            visit_date="2026-12-01",
            time_slot="10:00",
            reason="Check",
            status=AppointmentStatus.COMPLETED,
            created_at="2026-11-29",
        ),
        AppointmentOut(
            id=2,
            patient_id=2,
            doctor_id=1,
            visit_date="2026-12-01",
            time_slot="11:00",
            reason="Check",
            status=AppointmentStatus.SCHEDULED,
            created_at="2026-11-29",
        ),
    ]
    i_repo.list_all.return_value = [
        InvoiceOut(
            id=1,
            appointment_id=1,
            strategy_used="STANDARD",
            base_fee=800.0,
            medication_fee=200.0,
            discount_amount=0.0,
            insurance_covered=0.0,
            net_payable=1000.0,
            status=InvoiceStatus.PAID,
            created_at="2026-11-29",
        ),
        InvoiceOut(
            id=2,
            appointment_id=2,
            strategy_used="SENIOR_DISCOUNT",
            base_fee=800.0,
            medication_fee=0.0,
            discount_amount=160.0,
            insurance_covered=0.0,
            net_payable=640.0,
            status=InvoiceStatus.UNPAID,
            created_at="2026-11-29",
        ),
    ]
    an_repo.get_doctor_utilization.return_value = [
        DoctorUtilizationOut(
            doctor_id=1,
            doctor_name="Dr. X",
            specialization="ENT",
            total_appointments=2,
            completed_appointments=1,
        )
    ]

    summary = AnalyticsService(p_repo, d_repo, a_repo, i_repo, an_repo).get_summary()
    assert summary.total_patients == 2
    assert summary.completed_appointments == 1
    assert summary.scheduled_appointments == 1
    assert summary.total_billed_bdt == 1640.0
    assert summary.total_collected_bdt == 1000.0
    assert summary.outstanding_bdt == 640.0
