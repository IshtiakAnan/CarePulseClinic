from unittest.mock import Mock

import pytest

from app.domain.enums import ClinicEventType
from app.patterns.observer import (
    AuditTrailObserver,
    ClinicEvent,
    ClinicEventBus,
    ClinicObserver,
    MetricsCounterObserver,
)


@pytest.mark.unit
def test_event_bus_notifies_all_subscribed_observers():
    bus = ClinicEventBus()
    obs_one = Mock(spec=ClinicObserver)
    obs_two = Mock(spec=ClinicObserver)

    bus.subscribe(obs_one)
    bus.subscribe(obs_two)

    event = ClinicEvent(
        event_type=ClinicEventType.APPOINTMENT_BOOKED,
        entity_id=10,
        message="Booked slot 10:30",
        recipient="01711001122",
    )
    bus.notify(event)

    obs_one.update.assert_called_once_with(event)
    obs_two.update.assert_called_once_with(event)


@pytest.mark.unit
def test_event_bus_unsubscribe_and_deduplication():
    bus = ClinicEventBus()
    obs = Mock(spec=ClinicObserver)

    bus.subscribe(obs)
    bus.subscribe(obs)  # Duplicate should not register twice
    event = ClinicEvent(ClinicEventType.INVOICE_PAID, 5, "Paid", "patient@x.com")
    bus.notify(event)
    obs.update.assert_called_once()

    bus.unsubscribe(obs)
    bus.notify(event)
    obs.update.assert_called_once()


@pytest.mark.unit
def test_audit_trail_and_metrics_observers_record_events():
    sink = Mock()
    audit_observer = AuditTrailObserver(sink=sink)
    metrics_observer = MetricsCounterObserver()

    bus = ClinicEventBus()
    bus.subscribe(audit_observer)
    bus.subscribe(metrics_observer)

    event = ClinicEvent(ClinicEventType.CONSULTATION_COMPLETED, 3, "Diagnosis saved")
    bus.notify(event)

    sink.assert_called_once()
    assert metrics_observer.counts[ClinicEventType.CONSULTATION_COMPLETED] == 1
