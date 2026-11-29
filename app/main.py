from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import (
    analytics,
    appointments,
    billing,
    consultations,
    doctors,
    notifications,
    patients,
)
from app.config import Settings
from app.domain.exceptions import DomainError
from app.services.container import ServiceContainer
from app.web.routes import router as web_router

OPENAPI_TAGS = [
    {"name": "Patients & Doctors", "description": "Module 1: Patient & Physician Registry"},
    {"name": "Appointments", "description": "Module 2: Conflict-Free Outpatient Scheduling"},
    {"name": "Consultations", "description": "Module 3: Clinical Vitals & Prescriptions"},
    {"name": "Billing & Payments", "description": "Module 4: Strategy Invoicing & Adapter Payments"},
    {"name": "Notifications & Audit", "description": "Module 5: Observer Event & Factory Logs"},
    {"name": "Analytics", "description": "Module 6: Operational KPIs & Doctor Utilization"},
]


def create_app(db_path: str | None = None, seed: bool | None = None) -> FastAPI:
    """Create and configure a CarePulse FastAPI application instance."""
    settings = Settings()
    resolved_db = db_path if db_path is not None else settings.db_path
    resolved_seed = seed if seed is not None else settings.seed_on_startup

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=(
            "CarePulse Smart Clinic Appointment, Consultation & Billing System "
            "built for RUET CSE 3206 Software Engineering Sessional with OpenAPI 3.1 contracts."
        ),
        contact={"name": "Ishtiak Ahmad Anan (Roll 2203124)", "email": "ishtiakahmadanan@gmail.com"},
        openapi_tags=OPENAPI_TAGS,
    )

    app.state.container = ServiceContainer(db_path=resolved_db, seed=resolved_seed)

    @app.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc), "error_code": exc.__class__.__name__.upper()},
        )

    static_dir = Path(__file__).resolve().parent / "static"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    app.include_router(patients.router)
    app.include_router(doctors.router)
    app.include_router(appointments.router)
    app.include_router(consultations.router)
    app.include_router(billing.router)
    app.include_router(notifications.router)
    app.include_router(analytics.router)
    app.include_router(web_router)

    @app.get("/health", tags=["Analytics"], summary="Liveness health probe")
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": "carepulse-clinic"}

    return app


app = create_app()
