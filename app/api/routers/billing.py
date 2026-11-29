from fastapi import APIRouter, Depends, status

from app.api.deps import get_container
from app.domain.schemas import ErrorResponse, InvoiceCreate, InvoiceOut, InvoicePayRequest
from app.services.container import ServiceContainer

router = APIRouter(prefix="/api/v1/invoices", tags=["Billing & Payments"])


@router.post(
    "",
    response_model=InvoiceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an invoice using a runtime BillingStrategy",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid billing strategy"},
        404: {"model": ErrorResponse, "description": "Appointment not found"},
        409: {"model": ErrorResponse, "description": "Appointment incomplete or already invoiced"},
    },
)
def generate_invoice(
    payload: InvoiceCreate,
    container: ServiceContainer = Depends(get_container),
) -> InvoiceOut:
    """Calculate itemized charges using Strategy pattern and persist an UNPAID invoice."""
    return container.billing.generate_invoice(payload)


@router.post(
    "/{invoice_id}/pay",
    response_model=InvoiceOut,
    summary="Settle an unpaid invoice via PaymentGateway adapter",
    responses={
        402: {"model": ErrorResponse, "description": "External payment gateway declined charge"},
        404: {"model": ErrorResponse, "description": "Invoice not found"},
        409: {"model": ErrorResponse, "description": "Invoice already paid"},
    },
)
def pay_invoice(
    invoice_id: int,
    payload: InvoicePayRequest,
    container: ServiceContainer = Depends(get_container),
) -> InvoiceOut:
    """Process settlement through bKash, Card, or Cash adapter and emit INVOICE_PAID event."""
    return container.billing.pay_invoice(invoice_id, payload)


@router.get(
    "",
    response_model=list[InvoiceOut],
    summary="List generated invoices",
)
def list_invoices(
    container: ServiceContainer = Depends(get_container),
) -> list[InvoiceOut]:
    """Retrieve all clinic invoices ordered newest-first."""
    return container.billing.list_invoices()
