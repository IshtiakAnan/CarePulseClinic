from unittest.mock import Mock

import pytest

from app.domain.enums import AppointmentStatus, ClinicEventType, PatientTier
from app.domain.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.schemas import AppointmentCreate, AppointmentOut, DoctorOut, PatientOut
from app.patterns.observer import ClinicEventSubject
from app.repositories.interfaces import (
    AppointmentRepository,
    DoctorRepository,
    PatientRepository,
)
from app.services.appointment_service import AppointmentService


def _sample_patient() -> PatientOut:
    return PatientOut(
        id=1,
        full_name="Rahim Uddin",
        phone="01711223344",
        age=66,
        tier=PatientTier.SENIOR,
        email="rahim@clinic.local",
        created_at="2026-11-29T00:00:00+00:00",
    )


def _sample_doctor(daily_capacity: int = 12) -> DoctorOut:
    return DoctorOut(
        id=1,
        full_name="Dr. Nadia Islam",
        specialization="Cardiology",
        license_code="BMDC-44210",
        consultation_fee=1200.0,
        daily_capacity=daily_capacity,
        created_at="2026-11-29T00:00:00+00:00",
    )


@pytest.mark.unit
def test_book_appointment_emits_observer_event_with_mocked_dependencies():
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    bus = Mock(spec=ClinicEventSubject)

    patient_repo.get_by_id.return_value = _sample_patient()
    doctor_repo.get_by_id.return_value = _sample_doctor()
    appt_repo.find_active_slot.return_value = None
    appt_repo.count_active_for_doctor_on_date.return_value = 0
    appt_repo.create.return_value = AppointmentOut(
        id=11,
        patient_id=1,
        doctor_id=1,
        patient_name="Rahim Uddin",
        doctor_name="Dr. Nadia Islam",
        visit_date="2026-12-02",
        time_slot="10:30",
        reason="Chest checkup",
        status=AppointmentStatus.SCHEDULED,
        created_at="2026-11-29T00:00:00+00:00",
    )

    service = AppointmentService(appt_repo, patient_repo, doctor_repo, bus)
    created = service.book_appointment(
        AppointmentCreate(
            patient_id=1,
            doctor_id=1,
            visit_date="2026-12-02",
            time_slot="10:30",
            reason="Chest checkup",
        )
    )

    assert created.id == 11
    bus.notify.assert_called_once()
    emitted = bus.notify.call_args[0][0]
    assert emitted.event_type == ClinicEventType.APPOINTMENT_BOOKED
    assert emitted.entity_id == 11


@pytest.mark.unit
def test_book_appointment_rejects_double_booked_slot():
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    bus = Mock(spec=ClinicEventSubject)

    patient_repo.get_by_id.return_value = _sample_patient()
    doctor_repo.get_by_id.return_value = _sample_doctor()
    appt_repo.find_active_slot.return_value = AppointmentOut(
        id=9,
        patient_id=2,
        doctor_id=1,
        visit_date="2026-12-02",
        time_slot="10:30",
        reason="Existing",
        status=AppointmentStatus.SCHEDULED,
        created_at="2026-11-29T00:00:00+00:00",
    )

    service = AppointmentService(appt_repo, patient_repo, doctor_repo, bus)
    with pytest.raises(ConflictError, match="already has an active appointment"):
        service.book_appointment(
            AppointmentCreate(
                patient_id=1,
                doctor_id=1,
                visit_date="2026-12-02",
                time_slot="10:30",
                reason="Follow-up",
            )
        )
    appt_repo.create.assert_not_called()


@pytest.mark.unit
def test_cancel_appointment_guards_completed_visits():
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    bus = Mock(spec=ClinicEventSubject)

    appt_repo.get_by_id.return_value = AppointmentOut(
        id=3,
        patient_id=1,
        doctor_id=1,
        visit_date="2026-12-01",
        time_slot="11:00",
        reason="Checkup",
        status=AppointmentStatus.COMPLETED,
        created_at="2026-11-29T00:00:00+00:00",
    )
    service = AppointmentService(appt_repo, patient_repo, doctor_repo, bus)

    with pytest.raises(ConflictError, match="Completed"):
        service.cancel_appointment(3)
    with pytest.raises(NotFoundError):
        appt_repo.get_by_id.return_value = None
        service.get_appointment(404)


@pytest.mark.unit
def test_book_appointment_rejects_outside_clinic_hours_and_full_capacity():
    appt_repo = Mock(spec=AppointmentRepository)
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    bus = Mock(spec=ClinicEventSubject)

    patient_repo.get_by_id.return_value = _sample_patient()
    doctor_repo.get_by_id.return_value = _sample_doctor(daily_capacity=2)
    appt_repo.find_active_slot.return_value = None
    appt_repo.count_active_for_doctor_on_date.return_value = 2

    service = AppointmentService(appt_repo, patient_repo, doctor_repo, bus)
    with pytest.raises(ValidationError, match="operating hours"):
        service.book_appointment(
            AppointmentCreate(
                patient_id=1, doctor_id=1, visit_date="2026-12-02", time_slot="21:30"
            )
        )
    with pytest.raises(ConflictError, match="daily capacity"):
        service.book_appointment(
            AppointmentCreate(
                patient_id=1, doctor_id=1, visit_date="2026-12-02", time_slot="14:00"
            )
        )
