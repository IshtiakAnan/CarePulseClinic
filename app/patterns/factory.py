from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
import uuid

from app.domain.enums import ChannelType
from app.domain.exceptions import ValidationError


@dataclass(frozen=True)
class NotificationPayload:
    """Result returned after a NotificationChannel dispatches a clinic message."""

    recipient: str
    subject: str
    message: str
    channel: ChannelType
    dispatched: bool
    external_ref: str


class NotificationChannel(ABC):
    """Product interface created by NotificationChannelFactory subclasses."""

    @abstractmethod
    def deliver(self, recipient: str, subject: str, message: str) -> NotificationPayload:
        """Deliver a formatted message to a recipient via a concrete transport."""


class EmailChannel(NotificationChannel):
    """Concrete Product that delivers notifications over an SMTP/email client."""

    def __init__(self, client: Any = None) -> None:
        self._client = client

    def deliver(self, recipient: str, subject: str, message: str) -> NotificationPayload:
        if self._client is not None:
            ref = str(self._client.send_mail(to=recipient, subject=subject, body=message))
        else:
            ref = f"EMAIL-{uuid.uuid4().hex[:8].upper()}"
        return NotificationPayload(
            recipient=recipient,
            subject=subject,
            message=message,
            channel=ChannelType.EMAIL,
            dispatched=True,
            external_ref=ref,
        )


class SMSChannel(NotificationChannel):
    """Concrete Product that delivers short alerts through an SMS gateway."""

    def __init__(self, client: Any = None) -> None:
        self._client = client

    def deliver(self, recipient: str, subject: str, message: str) -> NotificationPayload:
        text = f"{subject}: {message}"
        if self._client is not None:
            ref = str(self._client.send_sms(recipient, text))
        else:
            ref = f"SMS-{uuid.uuid4().hex[:8].upper()}"
        return NotificationPayload(
            recipient=recipient,
            subject=subject,
            message=message,
            channel=ChannelType.SMS,
            dispatched=True,
            external_ref=ref,
        )


class AuditLogChannel(NotificationChannel):
    """Concrete Product that writes internal compliance audit records."""

    def deliver(self, recipient: str, subject: str, message: str) -> NotificationPayload:
        ref = f"AUDIT-{uuid.uuid4().hex[:8].upper()}"
        return NotificationPayload(
            recipient=recipient,
            subject=subject,
            message=message,
            channel=ChannelType.AUDIT_LOG,
            dispatched=True,
            external_ref=ref,
        )


class NotificationChannelFactory(ABC):
    """Creational Factory Method abstract creator for notification channels."""

    @abstractmethod
    def create_channel(self) -> NotificationChannel:
        """Factory method overridden by subclasses to instantiate concrete channels."""

    def notify(self, recipient: str, subject: str, message: str) -> NotificationPayload:
        """Template operation relying on the factory method to dispatch notifications."""
        channel = self.create_channel()
        return channel.deliver(recipient=recipient, subject=subject, message=message)


class EmailChannelFactory(NotificationChannelFactory):
    """Concrete creator returning an EmailChannel."""

    def __init__(self, client: Any = None) -> None:
        self._client = client

    def create_channel(self) -> NotificationChannel:
        return EmailChannel(client=self._client)


class SMSChannelFactory(NotificationChannelFactory):
    """Concrete creator returning an SMSChannel."""

    def __init__(self, client: Any = None) -> None:
        self._client = client

    def create_channel(self) -> NotificationChannel:
        return SMSChannel(client=self._client)


class AuditLogChannelFactory(NotificationChannelFactory):
    """Concrete creator returning an AuditLogChannel."""

    def create_channel(self) -> NotificationChannel:
        return AuditLogChannel()


def get_channel_factory(
    channel_type: ChannelType, client: Any = None
) -> NotificationChannelFactory:
    """Resolve a ChannelType into its corresponding NotificationChannelFactory."""
    if channel_type == ChannelType.EMAIL:
        return EmailChannelFactory(client=client)
    if channel_type == ChannelType.SMS:
        return SMSChannelFactory(client=client)
    if channel_type == ChannelType.AUDIT_LOG:
        return AuditLogChannelFactory()
    raise ValidationError(f"Unsupported notification channel: {channel_type}")
