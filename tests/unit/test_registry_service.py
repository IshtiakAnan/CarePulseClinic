from unittest.mock import Mock

import pytest

from app.domain.enums import PatientTier
from app.domain.exceptions import ConflictError, NotFoundError
from app.domain.schemas import DoctorCreate, DoctorOut, PatientCreate, PatientOut
from app.repositories.interfaces import DoctorRepository, PatientRepository
from app.services.registry_service import RegistryService


@pytest.mark.unit
def test_register_patient_rejects_duplicate_phone_using_mock_repo():
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    patient_repo.get_by_phone.return_value = PatientOut(
        id=1,
        full_name="Existing",
        phone="01711223344",
        age=40,
        tier=PatientTier.REGULAR,
        email="",
        created_at="2026-11-29T00:00:00+00:00",
    )
    service = RegistryService(patient_repo, doctor_repo)

    with pytest.raises(ConflictError, match="already exists"):
        service.register_patient(
            PatientCreate(full_name="New Name", phone="01711223344", age=30)
        )
    patient_repo.create.assert_not_called()


@pytest.mark.unit
def test_register_doctor_success_and_missing_lookup_raises_not_found():
    patient_repo = Mock(spec=PatientRepository)
    doctor_repo = Mock(spec=DoctorRepository)
    doctor_repo.get_by_license.return_value = None
    expected = DoctorOut(
        id=5,
        full_name="Dr. Karim",
        specialization="Medicine",
        license_code="BMDC-9001",
        consultation_fee=900.0,
        daily_capacity=10,
        created_at="2026-11-29T00:00:00+00:00",
    )
    doctor_repo.create.return_value = expected
    doctor_repo.get_by_id.return_value = None

    service = RegistryService(patient_repo, doctor_repo)
    created = service.register_doctor(
        DoctorCreate(
            full_name="Dr. Karim",
            specialization="Medicine",
            license_code="BMDC-9001",
            consultation_fee=900.0,
        )
    )
    assert created.id == 5

    with pytest.raises(NotFoundError):
        service.get_doctor(999)
