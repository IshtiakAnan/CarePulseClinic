from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.exceptions import ValidationError


@dataclass(frozen=True)
class InvoiceBreakdown:
    """Immutable billing breakdown produced by a BillingStrategy."""

    base_fee: float
    medication_fee: float
    discount_amount: float
    insurance_covered: float
    net_payable: float
    strategy_name: str


class BillingStrategy(ABC):
    """Behavioral Strategy interface encapsulating clinic fee & discount algorithms."""

    name: str

    @abstractmethod
    def calculate(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        """Compute itemized fee breakdown from base consultation and medication charges."""


class StandardFeeStrategy(BillingStrategy):
    """Full fee pricing with no discount or insurance coverage."""

    name = "STANDARD"

    def calculate(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        total = round(base_fee + medication_fee, 2)
        return InvoiceBreakdown(
            base_fee=round(base_fee, 2),
            medication_fee=round(medication_fee, 2),
            discount_amount=0.0,
            insurance_covered=0.0,
            net_payable=total,
            strategy_name=self.name,
        )


class SeniorCitizenDiscountStrategy(BillingStrategy):
    """Applies a percentage discount on the doctor consultation fee for senior citizens."""

    name = "SENIOR_DISCOUNT"

    def __init__(self, discount_rate: float = 0.20) -> None:
        if not 0.0 <= discount_rate <= 1.0:
            raise ValidationError("Discount rate must be between 0.0 and 1.0")
        self.discount_rate = discount_rate

    def calculate(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        discount = round(base_fee * self.discount_rate, 2)
        net = round((base_fee - discount) + medication_fee, 2)
        return InvoiceBreakdown(
            base_fee=round(base_fee, 2),
            medication_fee=round(medication_fee, 2),
            discount_amount=discount,
            insurance_covered=0.0,
            net_payable=net,
            strategy_name=self.name,
        )


class InsuranceCopayStrategy(BillingStrategy):
    """Applies institutional insurance coverage across total visit costs."""

    name = "INSURANCE_COPAY"

    def __init__(self, coverage_rate: float = 0.70) -> None:
        if not 0.0 <= coverage_rate <= 1.0:
            raise ValidationError("Coverage rate must be between 0.0 and 1.0")
        self.coverage_rate = coverage_rate

    def calculate(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        gross = base_fee + medication_fee
        covered = round(gross * self.coverage_rate, 2)
        net = round(gross - covered, 2)
        return InvoiceBreakdown(
            base_fee=round(base_fee, 2),
            medication_fee=round(medication_fee, 2),
            discount_amount=0.0,
            insurance_covered=covered,
            net_payable=net,
            strategy_name=self.name,
        )


class FollowUpDiscountStrategy(BillingStrategy):
    """Applies a 50% consultation fee reduction for follow-up visits within 7 days."""

    name = "FOLLOW_UP"

    def __init__(self, discount_rate: float = 0.50) -> None:
        if not 0.0 <= discount_rate <= 1.0:
            raise ValidationError("Discount rate must be between 0.0 and 1.0")
        self.discount_rate = discount_rate

    def calculate(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        discount = round(base_fee * self.discount_rate, 2)
        net = round((base_fee - discount) + medication_fee, 2)
        return InvoiceBreakdown(
            base_fee=round(base_fee, 2),
            medication_fee=round(medication_fee, 2),
            discount_amount=discount,
            insurance_covered=0.0,
            net_payable=net,
            strategy_name=self.name,
        )


class InvoiceCalculator:
    """Context object that delegates fee computation to an interchangeable BillingStrategy."""

    def __init__(self, strategy: BillingStrategy) -> None:
        self._strategy = strategy

    @property
    def strategy(self) -> BillingStrategy:
        return self._strategy

    def set_strategy(self, strategy: BillingStrategy) -> None:
        self._strategy = strategy

    def compute(self, base_fee: float, medication_fee: float = 0.0) -> InvoiceBreakdown:
        if base_fee < 0 or medication_fee < 0:
            raise ValidationError("Consultation and medication fees cannot be negative")
        return self._strategy.calculate(base_fee=base_fee, medication_fee=medication_fee)


_STRATEGY_REGISTRY: dict[str, type[BillingStrategy]] = {
    "STANDARD": StandardFeeStrategy,
    "REGULAR": StandardFeeStrategy,
    "SENIOR": SeniorCitizenDiscountStrategy,
    "SENIOR_DISCOUNT": SeniorCitizenDiscountStrategy,
    "INSURED": InsuranceCopayStrategy,
    "INSURANCE_COPAY": InsuranceCopayStrategy,
    "FOLLOW_UP": FollowUpDiscountStrategy,
}


def resolve_billing_strategy(strategy_code: str) -> BillingStrategy:
    """Resolve a strategy code or patient tier string into a concrete BillingStrategy."""
    key = strategy_code.strip().upper()
    strategy_cls = _STRATEGY_REGISTRY.get(key)
    if strategy_cls is None:
        raise ValidationError(f"Unsupported billing strategy: {strategy_code}")
    return strategy_cls()
