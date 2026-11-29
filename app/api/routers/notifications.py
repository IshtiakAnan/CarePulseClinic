from fastapi import APIRouter, Depends, Query

from app.api.deps import get_container
from app.domain.schemas import NotificationOut
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications & Audit"])


@router.get(
    "",
    response_model=list[NotificationOut],
    summary="List dispatched notifications and audit events",
)
def list_notifications(
    limit: int = Query(default=50, ge=1, le=200),
    container: ServiceContainer = Depends(get_container),
) -> list[NotificationOut]:
    """Return recent Observer-dispatched notifications and audit log entries."""
    return container.notifications.list_notifications(limit=limit)
