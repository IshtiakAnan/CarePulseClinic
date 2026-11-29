from pathlib import Path
from urllib.parse import quote_plus

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.api.deps import get_container
from app.domain.enums import AppointmentStatus, PatientTier, PaymentMethod
from app.domain.exceptions import DomainError
from app.domain.schemas import (
    AppointmentCreate,
    ConsultationCreate,
    DoctorCreate,
    InvoiceCreate,
    InvoicePayRequest,
    PatientCreate,
    PrescriptionItem,
)
from app.services.container import ServiceContainer

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
router = APIRouter(include_in_schema=False)


def _redirect(path: str, msg: str = "", err: str = "") -> RedirectResponse:
    query = []
    if msg:
        query.append(f"msg={quote_plus(msg)}")
    if err:
        query.append(f"err={quote_plus(err)}")
    suffix = f"?{'&'.join(query)}" if query else ""
    return RedirectResponse(url=f"{path}{suffix}", status_code=303)


@router.get("/", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    summary = container.analytics.get_summary()
    appointments = container.appointments.list_appointments()[:5]
    notifications = container.notifications.list_notifications(limit=6)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "active_tab": "dashboard",
            "summary": summary,
            "appointments": appointments,
            "notifications": notifications,
        },
    )


@router.get("/registry", response_class=HTMLResponse)
def registry_page(
    request: Request,
    q: str | None = None,
    specialization: str | None = None,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "registry.html",
        {
            "active_tab": "registry",
            "patients": container.registry.list_patients(query=q),
            "doctors": container.registry.list_doctors(specialization=specialization),
            "q": q or "",
            "specialization": specialization or "",
            "tiers": [t.value for t in PatientTier],
            "msg": request.query_params.get("msg", ""),
            "err": request.query_params.get("err", ""),
        },
    )


@router.post("/registry/patients")
def create_patient_web(
    full_name: str = Form(...),
    phone: str = Form(...),
    age: int = Form(...),
    tier: PatientTier = Form(PatientTier.REGULAR),
    email: str = Form(""),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        patient = container.registry.register_patient(
            PatientCreate(full_name=full_name, phone=phone, age=age, tier=tier, email=email)
        )
        return _redirect("/registry", msg=f"Registered patient {patient.full_name}")
    except (DomainError, ValueError) as exc:
        return _redirect("/registry", err=str(exc))


@router.post("/registry/doctors")
def create_doctor_web(
    full_name: str = Form(...),
    specialization: str = Form(...),
    license_code: str = Form(...),
    consultation_fee: float = Form(...),
    daily_capacity: int = Form(12),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        doctor = container.registry.register_doctor(
            DoctorCreate(
                full_name=full_name,
                specialization=specialization,
                license_code=license_code,
                consultation_fee=consultation_fee,
                daily_capacity=daily_capacity,
            )
        )
        return _redirect("/registry", msg=f"Registered doctor {doctor.full_name}")
    except (DomainError, ValueError) as exc:
        return _redirect("/registry", err=str(exc))


@router.get("/appointments", response_class=HTMLResponse)
def appointments_page(
    request: Request,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "appointments.html",
        {
            "active_tab": "appointments",
            "patients": container.registry.list_patients(),
            "doctors": container.registry.list_doctors(),
            "appointments": container.appointments.list_appointments(),
            "msg": request.query_params.get("msg", ""),
            "err": request.query_params.get("err", ""),
        },
    )


@router.post("/appointments/book")
def book_appointment_web(
    patient_id: int = Form(...),
    doctor_id: int = Form(...),
    visit_date: str = Form(...),
    time_slot: str = Form(...),
    reason: str = Form("General checkup"),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        appt = container.appointments.book_appointment(
            AppointmentCreate(
                patient_id=patient_id,
                doctor_id=doctor_id,
                visit_date=visit_date,
                time_slot=time_slot,
                reason=reason,
            )
        )
        return _redirect("/appointments", msg=f"Appointment #{appt.id} booked for {appt.visit_date} {appt.time_slot}")
    except (DomainError, ValueError) as exc:
        return _redirect("/appointments", err=str(exc))


@router.post("/appointments/{appointment_id}/cancel")
def cancel_appointment_web(
    appointment_id: int,
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        container.appointments.cancel_appointment(appointment_id)
        return _redirect("/appointments", msg=f"Appointment #{appointment_id} cancelled")
    except DomainError as exc:
        return _redirect("/appointments", err=str(exc))


@router.get("/consultations", response_class=HTMLResponse)
def consultations_page(
    request: Request,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    scheduled = container.appointments.list_appointments(status=AppointmentStatus.SCHEDULED)
    return templates.TemplateResponse(
        request,
        "consultations.html",
        {
            "active_tab": "consultations",
            "scheduled_appointments": scheduled,
            "consultations": container.consultations.list_consultations(),
            "msg": request.query_params.get("msg", ""),
            "err": request.query_params.get("err", ""),
        },
    )


@router.post("/consultations/record")
def record_consultation_web(
    appointment_id: int = Form(...),
    vitals: str = Form("BP 120/80, Pulse 74"),
    diagnosis: str = Form(...),
    medicine_name: str = Form(""),
    dosage: str = Form(""),
    medicine_cost: float = Form(0.0),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    prescriptions = []
    if medicine_name.strip():
        prescriptions.append(
            PrescriptionItem(
                medicine_name=medicine_name.strip(),
                dosage=dosage.strip() or "1+0+1",
                cost=max(0.0, medicine_cost),
            )
        )
    try:
        c = container.consultations.record_consultation(
            ConsultationCreate(
                appointment_id=appointment_id,
                vitals=vitals,
                diagnosis=diagnosis,
                prescriptions=prescriptions,
            )
        )
        return _redirect("/consultations", msg=f"Consultation #{c.id} recorded; appointment marked COMPLETED")
    except (DomainError, ValueError) as exc:
        return _redirect("/consultations", err=str(exc))


@router.get("/billing", response_class=HTMLResponse)
def billing_page(
    request: Request,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    completed = container.appointments.list_appointments(status=AppointmentStatus.COMPLETED)
    existing_appt_ids = {inv.appointment_id for inv in container.billing.list_invoices()}
    billable = [a for a in completed if a.id not in existing_appt_ids]
    return templates.TemplateResponse(
        request,
        "billing.html",
        {
            "active_tab": "billing",
            "billable_appointments": billable,
            "invoices": container.billing.list_invoices(),
            "strategies": ["STANDARD", "SENIOR", "INSURED", "FOLLOW_UP"],
            "payment_methods": [m.value for m in PaymentMethod],
            "msg": request.query_params.get("msg", ""),
            "err": request.query_params.get("err", ""),
        },
    )


@router.post("/billing/generate")
def generate_invoice_web(
    appointment_id: int = Form(...),
    strategy_override: str = Form(""),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        inv = container.billing.generate_invoice(
            InvoiceCreate(
                appointment_id=appointment_id,
                strategy_override=strategy_override.strip() or None,
            )
        )
        return _redirect("/billing", msg=f"Invoice #{inv.id} generated ({inv.strategy_used}: {inv.net_payable} BDT)")
    except (DomainError, ValueError) as exc:
        return _redirect("/billing", err=str(exc))


@router.post("/billing/{invoice_id}/pay")
def pay_invoice_web(
    invoice_id: int,
    method: PaymentMethod = Form(...),
    payer_reference: str = Form("01711223344"),
    container: ServiceContainer = Depends(get_container),
) -> RedirectResponse:
    try:
        paid = container.billing.pay_invoice(
            invoice_id,
            InvoicePayRequest(method=method, payer_reference=payer_reference),
        )
        return _redirect("/billing", msg=f"Invoice #{paid.id} paid via {paid.payment_method} ({paid.transaction_id})")
    except (DomainError, ValueError) as exc:
        return _redirect("/billing", err=str(exc))


@router.get("/analytics", response_class=HTMLResponse)
def analytics_page(
    request: Request,
    container: ServiceContainer = Depends(get_container),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "analytics.html",
        {
            "active_tab": "analytics",
            "summary": container.analytics.get_summary(),
            "notifications": container.notifications.list_notifications(limit=30),
        },
    )
