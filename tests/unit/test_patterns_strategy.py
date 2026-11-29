import pytest

from app.domain.exceptions import ValidationError
from app.patterns.strategy import (
    FollowUpDiscountStrategy,
    InsuranceCopayStrategy,
    InvoiceCalculator,
    SeniorCitizenDiscountStrategy,
    StandardFeeStrategy,
    resolve_billing_strategy,
)


@pytest.mark.unit
def test_standard_fee_strategy_computes_full_total():
    calc = InvoiceCalculator(StandardFeeStrategy())
    breakdown = calc.compute(base_fee=1000.0, medication_fee=250.0)

    assert breakdown.strategy_name == "STANDARD"
    assert breakdown.discount_amount == 0.0
    assert breakdown.insurance_covered == 0.0
    assert breakdown.net_payable == 1250.0


@pytest.mark.unit
def test_senior_citizen_strategy_applies_20_percent_discount_on_consultation():
    calc = InvoiceCalculator(SeniorCitizenDiscountStrategy())
    breakdown = calc.compute(base_fee=1000.0, medication_fee=300.0)

    assert breakdown.strategy_name == "SENIOR_DISCOUNT"
    assert breakdown.discount_amount == pytest.approx(200.0)
    assert breakdown.net_payable == pytest.approx(1100.0)


@pytest.mark.unit
def test_insurance_copay_strategy_covers_70_percent_of_total():
    calc = InvoiceCalculator(InsuranceCopayStrategy(coverage_rate=0.70))
    breakdown = calc.compute(base_fee=1000.0, medication_fee=500.0)

    assert breakdown.strategy_name == "INSURANCE_COPAY"
    assert breakdown.insurance_covered == pytest.approx(1050.0)
    assert breakdown.net_payable == pytest.approx(450.0)


@pytest.mark.unit
def test_runtime_strategy_switching_on_calculator():
    calc = InvoiceCalculator(StandardFeeStrategy())
    assert calc.compute(800.0, 0.0).net_payable == 800.0

    calc.set_strategy(FollowUpDiscountStrategy())
    followup = calc.compute(800.0, 100.0)
    assert followup.strategy_name == "FOLLOW_UP"
    assert followup.discount_amount == pytest.approx(400.0)
    assert followup.net_payable == pytest.approx(500.0)


@pytest.mark.unit
@pytest.mark.parametrize("base_fee,med_fee", [(-1.0, 0.0), (500.0, -0.01)])
def test_negative_fees_raise_validation_error(base_fee, med_fee):
    calc = InvoiceCalculator(StandardFeeStrategy())
    with pytest.raises(ValidationError):
        calc.compute(base_fee, med_fee)


@pytest.mark.unit
def test_resolve_billing_strategy_rejects_unknown_code():
    assert isinstance(resolve_billing_strategy("SENIOR"), SeniorCitizenDiscountStrategy)
    with pytest.raises(ValidationError):
        resolve_billing_strategy("UNKNOWN_TIER")
