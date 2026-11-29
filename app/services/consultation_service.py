from app.domain.enums import AppointmentStatus, ClinicEventType
from app.domain.exceptions import ConflictError, NotFoundError
from app.domain.schemas import ConsultationCreate, ConsultationOut
from app.patterns.observer import ClinicEvent, ClinicEventSubject
from app.repositories.interfaces import (
    AppointmentRepository,
    ConsultationRepository,
    PatientRepository,
)


class ConsultationService:
    """Module 3: Records clinical vitals, diagnosis, prescriptions, and completes visits."""

    def __init__(
        self,
        consultation_repo: ConsultationRepository,
        appointment_repo: AppointmentRepository,
        patient_repo: PatientRepository,
        event_bus: ClinicEventSubject,
    ) -> None:
        self._consultations = consultation_repo
        self._appointments = appointment_repo
        self._patients = patient_repo
        self._event_bus = event_bus

    def record_consultation(self, payload: ConsultationCreate) -> ConsultationOut:
        appt = self._appointments.get_by_id(payload.appointment_id)
        if appt is None:
            raise NotFoundError(f"Appointment #{payload.appointment_id} not found")
        if appt.status == AppointmentStatus.CANCELLED:
            raise ConflictError("Cannot record consultation for a cancelled appointment")
        if self._consultations.get_by_appointment(payload.appointment_id) is not None:
            raise ConflictError(
                f"Consultation already recorded for appointment #{payload.appointment_id}"
            )

        medication_fee = round(sum(item.cost for item in payload.prescriptions), 2)
        consultation = self._consultations.create(payload, medication_fee=medication_fee)
        self._appointments.update_status(payload.appointment_id, AppointmentStatus.COMPLETED)

        patient = self._patients.get_by_id(appt.patient_id)
        self._event_bus.notify(
            ClinicEvent(
                event_type=ClinicEventType.CONSULTATION_COMPLETED,
                entity_id=consultation.id,
                message=(
                    f"Consultation #{consultation.id} completed for appointment "
                    f"#{payload.appointment_id} ({len(payload.prescriptions)} medicines)"
                ),
                recipient=patient.phone if patient else "clinic-audit",
            )
        )
        return consultation

    def get_by_appointment(self, appointment_id: int) -> ConsultationOut:
        consultation = self._consultations.get_by_appointment(appointment_id)
        if consultation is None:
            raise NotFoundError(f"No consultation found for appointment #{appointment_id}")
        return consultation

    def list_consultations(self) -> list[ConsultationOut]:
        return self._consultations.list_all()
