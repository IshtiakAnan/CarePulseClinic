from unittest.mock import Mock

import pytest

from app.domain.enums import ChannelType
from app.patterns.factory import (
    AuditLogChannel,
    AuditLogChannelFactory,
    EmailChannel,
    EmailChannelFactory,
    SMSChannel,
    SMSChannelFactory,
    get_channel_factory,
)


@pytest.mark.unit
def test_factory_method_creates_expected_channel_types():
    assert isinstance(EmailChannelFactory().create_channel(), EmailChannel)
    assert isinstance(SMSChannelFactory().create_channel(), SMSChannel)
    assert isinstance(AuditLogChannelFactory().create_channel(), AuditLogChannel)


@pytest.mark.unit
def test_sms_factory_uses_injected_mock_gateway():
    mock_sms_client = Mock()
    mock_sms_client.send_sms.return_value = "SMS-REF-77"

    factory = get_channel_factory(ChannelType.SMS, client=mock_sms_client)
    payload = factory.notify(
        recipient="01712345678",
        subject="Appointment Confirmed",
        message="Visit at 10:30",
    )

    mock_sms_client.send_sms.assert_called_once_with(
        "01712345678", "Appointment Confirmed: Visit at 10:30"
    )
    assert payload.dispatched is True
    assert payload.external_ref == "SMS-REF-77"
    assert payload.channel == ChannelType.SMS


@pytest.mark.unit
def test_email_factory_uses_injected_mock_smtp_client():
    mock_smtp = Mock()
    mock_smtp.send_mail.return_value = "MSG-404"

    factory = get_channel_factory(ChannelType.EMAIL, client=mock_smtp)
    payload = factory.notify("patient@clinic.local", "Receipt", "Paid 800 BDT")

    mock_smtp.send_mail.assert_called_once_with(
        to="patient@clinic.local", subject="Receipt", body="Paid 800 BDT"
    )
    assert payload.external_ref == "MSG-404"
