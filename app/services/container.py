from app.database import DatabaseManager
from app.patterns.observer import (
    AuditTrailObserver,
    ClinicEventBus,
    MetricsCounterObserver,
)
from app.repositories.sqlite_repos import (
    SQLiteAnalyticsRepository,
    SQLiteAppointmentRepository,
    SQLiteConsultationRepository,
    SQLiteDoctorRepository,
    SQLiteInvoiceRepository,
    SQLiteNotificationRepository,
    SQLitePatientRepository,
)
from app.services.analytics_service import AnalyticsService
from app.services.appointment_service import AppointmentService
from app.services.billing_service import BillingService
from app.services.consultation_service import ConsultationService
from app.services.notification_service import NotificationService
from app.services.registry_service import RegistryService


class ServiceContainer:
    """Dependency injection container assembling SQLite repositories, patterns, and services."""

    def __init__(self, db_path: str = "carepulse.db", seed: bool = True) -> None:
        self.db = DatabaseManager(db_path)
        self.db.init_schema()
        if seed:
            self.db.seed_demo_data()

        self.patient_repo = SQLitePatientRepository(self.db)
        self.doctor_repo = SQLiteDoctorRepository(self.db)
        self.appointment_repo = SQLiteAppointmentRepository(self.db)
        self.consultation_repo = SQLiteConsultationRepository(self.db)
        self.invoice_repo = SQLiteInvoiceRepository(self.db)
        self.notification_repo = SQLiteNotificationRepository(self.db)
        self.analytics_repo = SQLiteAnalyticsRepository(self.db)

        self.notifications = NotificationService(self.notification_repo)
        self.metrics_observer = MetricsCounterObserver()
        self.event_bus = ClinicEventBus()
        self.event_bus.subscribe(AuditTrailObserver(sink=self.notifications.handle_clinic_event))
        self.event_bus.subscribe(self.metrics_observer)

        self.registry = RegistryService(self.patient_repo, self.doctor_repo)
        self.appointments = AppointmentService(
            self.appointment_repo, self.patient_repo, self.doctor_repo, self.event_bus
        )
        self.consultations = ConsultationService(
            self.consultation_repo, self.appointment_repo, self.patient_repo, self.event_bus
        )
        self.billing = BillingService(
            self.invoice_repo,
            self.appointment_repo,
            self.consultation_repo,
            self.patient_repo,
            self.doctor_repo,
            self.event_bus,
        )
        self.analytics = AnalyticsService(
            self.patient_repo,
            self.doctor_repo,
            self.appointment_repo,
            self.invoice_repo,
            self.analytics_repo,
        )
