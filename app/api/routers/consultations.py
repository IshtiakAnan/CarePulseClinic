from fastapi import APIRouter, Depends, status

from app.api.deps import get_container
from app.domain.schemas import ConsultationCreate, ConsultationOut, ErrorResponse
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/consultations", tags=["Consultations"])


@router.post(
    "",
    response_model=ConsultationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record clinical consultation and prescriptions",
    responses={
        404: {"model": ErrorResponse, "description": "Appointment not found"},
        409: {"model": ErrorResponse, "description": "Cancelled or already recorded"},
    },
)
def record_consultation(
    payload: ConsultationCreate,
    container: ServiceContainer = Depends(get_container),
) -> ConsultationOut:
    """Persist vitals, diagnosis, prescriptions, and mark the appointment COMPLETED."""
    return container.consultations.record_consultation(payload)


@router.get(
    "",
    response_model=list[ConsultationOut],
    summary="List recorded consultations",
)
def list_consultations(
    container: ServiceContainer = Depends(get_container),
) -> list[ConsultationOut]:
    """Retrieve all consultations ordered newest-first."""
    return container.consultations.list_consultations()
