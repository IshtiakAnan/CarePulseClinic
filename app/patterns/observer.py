from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from app.domain.enums import ClinicEventType
from app.patterns.factory import NotificationChannelFactory


@dataclass(frozen=True)
class ClinicEvent:
    """Immutable domain event emitted by CarePulse services."""

    event_type: ClinicEventType
    entity_id: int
    message: str
    recipient: str = "clinic-audit"
    metadata: dict = field(default_factory=dict)


class ClinicObserver(ABC):
    """Behavioral Observer interface reacting to ClinicEvent emissions."""

    @abstractmethod
    def update(self, event: ClinicEvent) -> None:
        """React to a published ClinicEvent."""


class ClinicEventSubject(ABC):
    """Subject interface managing observer subscriptions and event broadcasting."""

    @abstractmethod
    def subscribe(self, observer: ClinicObserver) -> None:
        """Register an observer if not already subscribed."""

    @abstractmethod
    def unsubscribe(self, observer: ClinicObserver) -> None:
        """Detach a previously subscribed observer."""

    @abstractmethod
    def notify(self, event: ClinicEvent) -> None:
        """Broadcast an event to all registered observers."""


class ClinicEventBus(ClinicEventSubject):
    """In-process publish-subscribe event bus decoupling core transactions from side effects."""

    def __init__(self) -> None:
        self._observers: list[ClinicObserver] = []

    def subscribe(self, observer: ClinicObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: ClinicObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: ClinicEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)


class AuditTrailObserver(ClinicObserver):
    """Concrete Observer forwarding every ClinicEvent to a persistent audit log sink."""

    def __init__(self, sink: Callable[[ClinicEvent], None]) -> None:
        self._sink = sink

    def update(self, event: ClinicEvent) -> None:
        self._sink(event)


class PatientNotificationObserver(ClinicObserver):
    """Concrete Observer dispatching external patient notifications via a Factory Method creator."""

    def __init__(self, channel_factory: NotificationChannelFactory) -> None:
        self._channel_factory = channel_factory

    def update(self, event: ClinicEvent) -> None:
        if event.recipient and event.recipient != "clinic-audit":
            self._channel_factory.notify(
                recipient=event.recipient,
                subject=event.event_type.value.replace("_", " ").title(),
                message=event.message,
            )


class MetricsCounterObserver(ClinicObserver):
    """Concrete Observer tracking live counts of domain events by ClinicEventType."""

    def __init__(self) -> None:
        self.counts: Counter[ClinicEventType] = Counter()

    def update(self, event: ClinicEvent) -> None:
        self.counts[event.event_type] += 1
