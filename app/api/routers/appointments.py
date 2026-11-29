from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_container
from app.domain.enums import AppointmentStatus
from app.domain.schemas import AppointmentCreate, AppointmentOut, ErrorResponse
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/appointments", tags=["Appointments"])


@router.post(
    "",
    response_model=AppointmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Book a conflict-free appointment slot",
    responses={
        400: {"model": ErrorResponse, "description": "Slot outside clinic hours"},
        404: {"model": ErrorResponse, "description": "Patient or doctor not found"},
        409: {"model": ErrorResponse, "description": "Double-booked slot or daily cap reached"},
    },
)
def book_appointment(
    payload: AppointmentCreate,
    container: ServiceContainer = Depends(get_container),
) -> AppointmentOut:
    """Book a patient visit while enforcing operating hours, uniqueness, and daily capacity."""
    return container.appointments.book_appointment(payload)


@router.get(
    "",
    response_model=list[AppointmentOut],
    summary="List clinic appointments",
)
def list_appointments(
    appointment_status: AppointmentStatus | None = Query(
        default=None, alias="status", description="Filter by SCHEDULED, COMPLETED, or CANCELLED"
    ),
    container: ServiceContainer = Depends(get_container),
) -> list[AppointmentOut]:
    """Retrieve appointments optionally filtered by lifecycle status."""
    return container.appointments.list_appointments(status=appointment_status)


@router.post(
    "/{appointment_id}/cancel",
    response_model=AppointmentOut,
    summary="Cancel a scheduled appointment",
    responses={
        404: {"model": ErrorResponse, "description": "Appointment not found"},
        409: {"model": ErrorResponse, "description": "Completed or already cancelled"},
    },
)
def cancel_appointment(
    appointment_id: int,
    container: ServiceContainer = Depends(get_container),
) -> AppointmentOut:
    """Cancel a scheduled appointment and emit an audit/notification event."""
    return container.appointments.cancel_appointment(appointment_id)
