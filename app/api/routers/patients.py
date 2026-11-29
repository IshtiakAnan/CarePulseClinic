from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_container
from app.domain.schemas import ErrorResponse, PatientCreate, PatientOut
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/patients", tags=["Patients & Doctors"])


@router.post(
    "",
    response_model=PatientOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new clinic patient",
    responses={409: {"model": ErrorResponse, "description": "Duplicate patient phone"}},
)
def register_patient(
    payload: PatientCreate,
    container: ServiceContainer = Depends(get_container),
) -> PatientOut:
    """Create a persistent patient record with tier-based billing eligibility."""
    return container.registry.register_patient(payload)


@router.get(
    "",
    response_model=list[PatientOut],
    summary="List or search registered patients",
)
def list_patients(
    q: str | None = Query(default=None, description="Search substring for patient name or phone"),
    container: ServiceContainer = Depends(get_container),
) -> list[PatientOut]:
    """Retrieve patients ordered newest-first, optionally filtered by query string."""
    return container.registry.list_patients(query=q)


@router.get(
    "/{patient_id}",
    response_model=PatientOut,
    summary="Fetch patient details by ID",
    responses={404: {"model": ErrorResponse, "description": "Patient not found"}},
)
def get_patient(
    patient_id: int,
    container: ServiceContainer = Depends(get_container),
) -> PatientOut:
    """Retrieve a single patient record by primary ID."""
    return container.registry.get_patient(patient_id)
