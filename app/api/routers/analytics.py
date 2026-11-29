from fastapi import APIRouter, Depends

from app.api.deps import get_container
from app.domain.schemas import AnalyticsSummaryOut
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get(
    "/summary",
    response_model=AnalyticsSummaryOut,
    summary="Retrieve operational KPIs and doctor utilization",
)
def get_analytics_summary(
    container: ServiceContainer = Depends(get_container),
) -> AnalyticsSummaryOut:
    """Aggregate patient, appointment, billing revenue, and doctor workload statistics."""
    return container.analytics.get_summary()
