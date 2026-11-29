from app.domain.enums import AppointmentStatus, ClinicEventType
from app.domain.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.schemas import AppointmentCreate, AppointmentOut, DoctorOut
from app.patterns.observer import ClinicEvent, ClinicEventSubject
from app.repositories.interfaces import (
    AppointmentRepository,
    DoctorRepository,
    PatientRepository,
)


def validate_slot_rules(
    appointment_repo: AppointmentRepository,
    doctor: DoctorOut,
    visit_date: str,
    time_slot: str,
) -> None:
    """Enforce clinic hours (09:00-20:00), slot uniqueness, and doctor daily capacity."""
    if not visit_date or not time_slot:
        raise ValidationError("Visit date and time slot are required")
    if time_slot < "09:00" or time_slot > "20:00":
        raise ValidationError(
            f"Time slot '{time_slot}' is outside clinic operating hours (09:00-20:00)"
        )
    existing = appointment_repo.find_active_slot(doctor.id, visit_date, time_slot)
    if existing is not None:
        raise ConflictError(
            f"Doctor {doctor.full_name} already has an active appointment on {visit_date} at {time_slot}"
        )
    booked_today = appointment_repo.count_active_for_doctor_on_date(doctor.id, visit_date)
    if booked_today >= doctor.daily_capacity:
        raise ConflictError(
            f"{doctor.full_name} reached daily capacity ({doctor.daily_capacity}) on {visit_date}"
        )


class AppointmentService:
    """Module 2: Schedules, lists, and cancels outpatient clinic appointments."""

    def __init__(
        self,
        appointment_repo: AppointmentRepository,
        patient_repo: PatientRepository,
        doctor_repo: DoctorRepository,
        event_bus: ClinicEventSubject,
    ) -> None:
        self._appointments = appointment_repo
        self._patients = patient_repo
        self._doctors = doctor_repo
        self._event_bus = event_bus

    def book_appointment(self, payload: AppointmentCreate) -> AppointmentOut:
        patient = self._patients.get_by_id(payload.patient_id)
        if patient is None:
            raise NotFoundError(f"Patient #{payload.patient_id} not found")
        doctor = self._doctors.get_by_id(payload.doctor_id)
        if doctor is None:
            raise NotFoundError(f"Doctor #{payload.doctor_id} not found")

        validate_slot_rules(
            appointment_repo=self._appointments,
            doctor=doctor,
            visit_date=payload.visit_date,
            time_slot=payload.time_slot,
        )

        appointment = self._appointments.create(payload)
        self._event_bus.notify(
            ClinicEvent(
                event_type=ClinicEventType.APPOINTMENT_BOOKED,
                entity_id=appointment.id,
                message=(
                    f"Appointment #{appointment.id} booked with {doctor.full_name} "
                    f"on {payload.visit_date} at {payload.time_slot}"
                ),
                recipient=patient.phone,
            )
        )
        return appointment

    def get_appointment(self, appointment_id: int) -> AppointmentOut:
        appt = self._appointments.get_by_id(appointment_id)
        if appt is None:
            raise NotFoundError(f"Appointment #{appointment_id} not found")
        return appt

    def list_appointments(self, status: AppointmentStatus | None = None) -> list[AppointmentOut]:
        return self._appointments.list_all(status=status)

    def cancel_appointment(self, appointment_id: int) -> AppointmentOut:
        appt = self.get_appointment(appointment_id)
        if appt.status == AppointmentStatus.COMPLETED:
            raise ConflictError("Completed appointments cannot be cancelled")
        if appt.status == AppointmentStatus.CANCELLED:
            raise ConflictError("Appointment is already cancelled")
        updated = self._appointments.update_status(appointment_id, AppointmentStatus.CANCELLED)
        patient = self._patients.get_by_id(appt.patient_id)
        self._event_bus.notify(
            ClinicEvent(
                event_type=ClinicEventType.APPOINTMENT_CANCELLED,
                entity_id=appointment_id,
                message=f"Appointment #{appointment_id} on {appt.visit_date} at {appt.time_slot} cancelled",
                recipient=patient.phone if patient else "clinic-audit",
            )
        )
        return updated
