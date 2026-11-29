from unittest.mock import Mock

import pytest

from app.domain.exceptions import PaymentFailedError, ValidationError
from app.patterns.adapter import (
    BkashGatewayAdapter,
    CardStripeGatewayAdapter,
    LegacyBkashSDK,
    MockCardProcessorSDK,
)


@pytest.mark.unit
def test_bkash_adapter_translates_interface_and_mocks_sdk():
    mock_bkash_sdk = Mock(spec=LegacyBkashSDK)
    mock_bkash_sdk.send_trx.return_value = {"ok": True, "trxID": "BKA-998811", "fee": 0}

    adapter = BkashGatewayAdapter(sdk=mock_bkash_sdk, msisdn="01711223344")
    receipt = adapter.charge(invoice_id=42, amount_bdt=850.5)

    mock_bkash_sdk.send_trx.assert_called_once_with(
        msisdn="01711223344", bdt_amount=850.5, ref="INV-42"
    )
    assert receipt.provider == "BKASH"
    assert receipt.transaction_id == "BKA-998811"
    assert receipt.amount_bdt == 850.5
    assert receipt.status == "SUCCESS"


@pytest.mark.unit
def test_bkash_adapter_raises_payment_failed_when_sdk_rejects():
    mock_bkash_sdk = Mock(spec=LegacyBkashSDK)
    mock_bkash_sdk.send_trx.return_value = {"ok": False, "error": "Insufficient balance"}

    adapter = BkashGatewayAdapter(sdk=mock_bkash_sdk)
    with pytest.raises(PaymentFailedError, match="Insufficient balance"):
        adapter.charge(invoice_id=7, amount_bdt=500.0)


@pytest.mark.unit
def test_card_adapter_converts_bdt_to_integer_cents():
    mock_card_sdk = Mock(spec=MockCardProcessorSDK)
    mock_card_sdk.charge_cents.return_value = (True, "ch_stripe_1001")

    adapter = CardStripeGatewayAdapter(sdk=mock_card_sdk, card_token="tok_visa_4242")
    receipt = adapter.charge(invoice_id=19, amount_bdt=1200.75)

    mock_card_sdk.charge_cents.assert_called_once_with(
        card_token="tok_visa_4242",
        cents=120075,
        metadata={"invoice_id": 19},
    )
    assert receipt.provider == "CARD"
    assert receipt.transaction_id == "ch_stripe_1001"


@pytest.mark.unit
def test_payment_adapter_rejects_non_positive_amount():
    mock_sdk = Mock(spec=LegacyBkashSDK)
    adapter = BkashGatewayAdapter(sdk=mock_sdk)
    with pytest.raises(ValidationError):
        adapter.charge(invoice_id=1, amount_bdt=0.0)
    mock_sdk.send_trx.assert_not_called()
