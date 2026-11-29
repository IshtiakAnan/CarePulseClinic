from app.domain.exceptions import ConflictError, NotFoundError
from app.domain.schemas import DoctorCreate, DoctorOut, PatientCreate, PatientOut
from app.repositories.interfaces import DoctorRepository, PatientRepository


class RegistryService:
    """Module 1: Manages Patient and Doctor registration, lookup, and search."""

    def __init__(
        self, patient_repo: PatientRepository, doctor_repo: DoctorRepository
    ) -> None:
        self._patients = patient_repo
        self._doctors = doctor_repo

    def register_patient(self, payload: PatientCreate) -> PatientOut:
        if self._patients.get_by_phone(payload.phone) is not None:
            raise ConflictError(f"Patient with phone '{payload.phone}' already exists")
        return self._patients.create(payload)

    def get_patient(self, patient_id: int) -> PatientOut:
        patient = self._patients.get_by_id(patient_id)
        if patient is None:
            raise NotFoundError(f"Patient #{patient_id} not found")
        return patient

    def list_patients(self, query: str | None = None) -> list[PatientOut]:
        return self._patients.list_all(query=query)

    def register_doctor(self, payload: DoctorCreate) -> DoctorOut:
        if self._doctors.get_by_license(payload.license_code) is not None:
            raise ConflictError(
                f"Doctor with license '{payload.license_code}' already exists"
            )
        return self._doctors.create(payload)

    def get_doctor(self, doctor_id: int) -> DoctorOut:
        doctor = self._doctors.get_by_id(doctor_id)
        if doctor is None:
            raise NotFoundError(f"Doctor #{doctor_id} not found")
        return doctor

    def list_doctors(self, specialization: str | None = None) -> list[DoctorOut]:
        return self._doctors.list_all(specialization=specialization)
