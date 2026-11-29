from typing import Any

from app.domain.enums import ChannelType
from app.domain.schemas import NotificationOut
from app.patterns.factory import get_channel_factory
from app.patterns.observer import ClinicEvent
from app.repositories.interfaces import NotificationRepository


class NotificationService:
    """Module 5: Dispatches notifications via Factory Method and persists audit records."""

    def __init__(
        self,
        notification_repo: NotificationRepository,
        sms_client: Any = None,
        email_client: Any = None,
    ) -> None:
        self._repo = notification_repo
        self._sms_client = sms_client
        self._email_client = email_client

    def dispatch(
        self,
        event_type: str,
        entity_id: int,
        channel: ChannelType,
        recipient: str,
        subject: str,
        message: str,
    ) -> NotificationOut:
        client = (
            self._sms_client
            if channel == ChannelType.SMS
            else (self._email_client if channel == ChannelType.EMAIL else None)
        )
        factory = get_channel_factory(channel, client=client)
        payload = factory.notify(recipient=recipient, subject=subject, message=message)
        return self._repo.create(
            event_type=event_type,
            entity_id=entity_id,
            channel=payload.channel,
            recipient=payload.recipient,
            message=payload.message,
            external_ref=payload.external_ref,
        )

    def handle_clinic_event(self, event: ClinicEvent) -> NotificationOut:
        channel = (
            ChannelType.SMS
            if event.recipient and event.recipient != "clinic-audit"
            else ChannelType.AUDIT_LOG
        )
        subject = event.event_type.value.replace("_", " ").title()
        return self.dispatch(
            event_type=event.event_type.value,
            entity_id=event.entity_id,
            channel=channel,
            recipient=event.recipient,
            subject=subject,
            message=event.message,
        )

    def list_notifications(self, limit: int = 50) -> list[NotificationOut]:
        return self._repo.list_all(limit=limit)
