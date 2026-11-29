from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_container
from app.domain.schemas import DoctorCreate, DoctorOut, ErrorResponse
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/doctors", tags=["Patients & Doctors"])


@router.post(
    "",
    response_model=DoctorOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a clinic doctor",
    responses={409: {"model": ErrorResponse, "description": "Duplicate license code"}},
)
def register_doctor(
    payload: DoctorCreate,
    container: ServiceContainer = Depends(get_container),
) -> DoctorOut:
    """Create a doctor profile with consultation fee and daily appointment capacity."""
    return container.registry.register_doctor(payload)


@router.get(
    "",
    response_model=list[DoctorOut],
    summary="List doctors with optional specialization filter",
)
def list_doctors(
    specialization: str | None = Query(default=None, description="Case-insensitive specialization"),
    container: ServiceContainer = Depends(get_container),
) -> list[DoctorOut]:
    """Retrieve all registered clinic doctors."""
    return container.registry.list_doctors(specialization=specialization)


@router.get(
    "/{doctor_id}",
    response_model=DoctorOut,
    summary="Fetch doctor details by ID",
    responses={404: {"model": ErrorResponse, "description": "Doctor not found"}},
)
def get_doctor(
    doctor_id: int,
    container: ServiceContainer = Depends(get_container),
) -> DoctorOut:
    """Retrieve a single doctor profile by ID."""
    return container.registry.get_doctor(doctor_id)
