from unittest.mock import Mock

import pytest

from app.domain.enums import AppointmentStatus, ClinicEventType, PatientTier
from app.domain.exceptions import ConflictError, NotFoundError
from app.domain.schemas import (
    AppointmentOut,
    ConsultationCreate,
    ConsultationOut,
    PatientOut,
    PrescriptionItem,
)
from app.patterns.observer import ClinicEventSubject
from app.repositories.interfaces import (
    AppointmentRepository,
    ConsultationRepository,
    PatientRepository,
)
from app.services.consultation_service import ConsultationService


@pytest.mark.unit
def test_record_consultation_calculates_medication_fee_and_completes_appointment():
    consult_repo = Mock(spec=ConsultationRepository)
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    bus = Mock(spec=ClinicEventSubject)

    appt_repo.get_by_id.return_value = AppointmentOut(
        id=1,
        patient_id=2,
        doctor_id=1,
        visit_date="2026-12-01",
        time_slot="10:30",
        reason="Headache",
        status=AppointmentStatus.SCHEDULED,
        created_at="2026-11-29T00:00:00+00:00",
    )
    consult_repo.get_by_appointment.return_value = None
    patient_repo.get_by_id.return_value = PatientOut(
        id=2,
        full_name="Farhana",
        phone="01811223355",
        age=31,
        tier=PatientTier.INSURED,
        email="f@x.com",
        created_at="2026-11-29T00:00:00+00:00",
    )
    consult_repo.create.return_value = ConsultationOut(
        id=7,
        appointment_id=1,
        vitals="BP 115/75",
        diagnosis="Migraine",
        prescriptions=[
            PrescriptionItem(medicine_name="Napa Extend", dosage="1+0+1", cost=120.0),
            PrescriptionItem(medicine_name="Migranil", dosage="0+0+1", cost=180.0),
        ],
        medication_fee=300.0,
        created_at="2026-11-29T00:00:00+00:00",
    )

    service = ConsultationService(consult_repo, appt_repo, patient_repo, bus)
    result = service.record_consultation(
        ConsultationCreate(
            appointment_id=1,
            vitals="BP 115/75",
            diagnosis="Migraine",
            prescriptions=[
                PrescriptionItem(medicine_name="Napa Extend", dosage="1+0+1", cost=120.0),
                PrescriptionItem(medicine_name="Migranil", dosage="0+0+1", cost=180.0),
            ],
        )
    )

    assert result.medication_fee == 300.0
    consult_repo.create.assert_called_once()
    assert consult_repo.create.call_args[1]["medication_fee"] == 300.0
    appt_repo.update_status.assert_called_once_with(1, AppointmentStatus.COMPLETED)
    bus.notify.assert_called_once()
    assert bus.notify.call_args[0][0].event_type == ClinicEventType.CONSULTATION_COMPLETED


@pytest.mark.unit
def test_record_consultation_rejects_cancelled_or_missing_appointment():
    consult_repo = Mock(spec=ConsultationRepository)
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    bus = Mock(spec=ClinicEventSubject)

    appt_repo.get_by_id.return_value = None
    service = ConsultationService(consult_repo, appt_repo, patient_repo, bus)
    with pytest.raises(NotFoundError):
        service.record_consultation(ConsultationCreate(appointment_id=99, diagnosis="Fever"))

    appt_repo.get_by_id.return_value = AppointmentOut(
        id=2,
        patient_id=1,
        doctor_id=1,
        visit_date="2026-12-01",
        time_slot="10:30",
        reason="Test",
        status=AppointmentStatus.CANCELLED,
        created_at="2026-11-29T00:00:00+00:00",
    )
    with pytest.raises(ConflictError, match="cancelled"):
        service.record_consultation(ConsultationCreate(appointment_id=2, diagnosis="Fever"))
