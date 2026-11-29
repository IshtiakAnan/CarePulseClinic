import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.enums import PaymentMethod
from app.domain.exceptions import PaymentFailedError, ValidationError


@dataclass(frozen=True)
class PaymentReceipt:
    """Normalized receipt returned by every PaymentGateway adapter."""

    provider: str
    transaction_id: str
    amount_bdt: float
    status: str
    raw_reference: str


class PaymentGateway(ABC):
    """Target structural interface expected by CarePulse BillingService."""

    @abstractmethod
    def charge(self, invoice_id: int, amount_bdt: float) -> PaymentReceipt:
        """Process a payment in BDT for the specified invoice ID."""


class LegacyBkashSDK:
    """Simulated third-party bKash merchant SDK with a dict-based incompatible interface."""

    def send_trx(self, msisdn: str, bdt_amount: float, ref: str) -> dict:
        if not msisdn or len(msisdn) < 11:
            return {"ok": False, "error": "Invalid bKash wallet number"}
        trx_id = f"BKA-{uuid.uuid4().hex[:8].upper()}"
        return {"ok": True, "trxID": trx_id, "ref": ref, "amount": bdt_amount}


class MockCardProcessorSDK:
    """Simulated third-party card gateway expecting integer minor units (cents/paisa)."""

    def charge_cents(self, card_token: str, cents: int, metadata: dict) -> tuple[bool, str]:
        if not card_token or cents <= 0:
            return False, "Declined: invalid card token or amount"
        return True, f"ch_{uuid.uuid4().hex[:10]}"


class CashDrawerSDK:
    """Simulated local clinic cash register SDK."""

    def record_cash(self, receipt_ref: str, amount: float) -> str:
        return f"CASH-{receipt_ref}-{int(round(amount))}"


class BkashGatewayAdapter(PaymentGateway):
    """Structural Adapter translating LegacyBkashSDK.send_trx to PaymentGateway.charge."""

    def __init__(self, sdk: LegacyBkashSDK | None = None, msisdn: str = "01700000000") -> None:
        self._sdk = sdk or LegacyBkashSDK()
        self._msisdn = msisdn

    def charge(self, invoice_id: int, amount_bdt: float) -> PaymentReceipt:
        if amount_bdt <= 0:
            raise ValidationError("Payment amount must be greater than zero")
        ref = f"INV-{invoice_id}"
        result = self._sdk.send_trx(msisdn=self._msisdn, bdt_amount=round(amount_bdt, 2), ref=ref)
        if not result.get("ok"):
            raise PaymentFailedError(result.get("error", "bKash payment failed"))
        return PaymentReceipt(
            provider=PaymentMethod.BKASH.value,
            transaction_id=str(result["trxID"]),
            amount_bdt=round(amount_bdt, 2),
            status="SUCCESS",
            raw_reference=ref,
        )


class CardStripeGatewayAdapter(PaymentGateway):
    """Structural Adapter translating BDT floats into integer cents for MockCardProcessorSDK."""

    def __init__(
        self, sdk: MockCardProcessorSDK | None = None, card_token: str = "tok_clinic_visa"
    ) -> None:
        self._sdk = sdk or MockCardProcessorSDK()
        self._card_token = card_token

    def charge(self, invoice_id: int, amount_bdt: float) -> PaymentReceipt:
        if amount_bdt <= 0:
            raise ValidationError("Payment amount must be greater than zero")
        cents = int(round(amount_bdt * 100))
        ok, trx_or_err = self._sdk.charge_cents(
            card_token=self._card_token,
            cents=cents,
            metadata={"invoice_id": invoice_id},
        )
        if not ok:
            raise PaymentFailedError(trx_or_err)
        return PaymentReceipt(
            provider=PaymentMethod.CARD.value,
            transaction_id=trx_or_err,
            amount_bdt=round(amount_bdt, 2),
            status="SUCCESS",
            raw_reference=f"INV-{invoice_id}",
        )


class CashGatewayAdapter(PaymentGateway):
    """Structural Adapter wrapping CashDrawerSDK under the unified PaymentGateway contract."""

    def __init__(self, sdk: CashDrawerSDK | None = None) -> None:
        self._sdk = sdk or CashDrawerSDK()

    def charge(self, invoice_id: int, amount_bdt: float) -> PaymentReceipt:
        if amount_bdt <= 0:
            raise ValidationError("Payment amount must be greater than zero")
        ref = f"INV-{invoice_id}"
        trx_id = self._sdk.record_cash(receipt_ref=ref, amount=round(amount_bdt, 2))
        return PaymentReceipt(
            provider=PaymentMethod.CASH.value,
            transaction_id=trx_id,
            amount_bdt=round(amount_bdt, 2),
            status="SUCCESS",
            raw_reference=ref,
        )


def resolve_payment_gateway(method: PaymentMethod) -> PaymentGateway:
    """Return the configured PaymentGateway adapter for the requested payment method."""
    if method == PaymentMethod.BKASH:
        return BkashGatewayAdapter()
    if method == PaymentMethod.CARD:
        return CardStripeGatewayAdapter()
    if method == PaymentMethod.CASH:
        return CashGatewayAdapter()
    raise ValidationError(f"Unsupported payment method: {method}")
