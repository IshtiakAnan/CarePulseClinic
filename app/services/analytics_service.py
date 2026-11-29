from app.domain.enums import AppointmentStatus, InvoiceStatus
from app.domain.schemas import AnalyticsSummaryOut
from app.repositories.interfaces import (
    AnalyticsRepository,
    AppointmentRepository,
    DoctorRepository,
    InvoiceRepository,
    PatientRepository,
)


class AnalyticsService:
    """Module 6: Computes clinic operational KPIs and doctor utilization metrics."""

    def __init__(
        self,
        patient_repo: PatientRepository,
        doctor_repo: DoctorRepository,
        appointment_repo: AppointmentRepository,
        invoice_repo: InvoiceRepository,
        analytics_repo: AnalyticsRepository,
    ) -> None:
        self._patients = patient_repo
        self._doctors = doctor_repo
        self._appointments = appointment_repo
        self._invoices = invoice_repo
        self._analytics = analytics_repo

    def get_summary(self) -> AnalyticsSummaryOut:
        patients = self._patients.list_all()
        doctors = self._doctors.list_all()
        appointments = self._appointments.list_all()
        invoices = self._invoices.list_all()

        scheduled = sum(1 for a in appointments if a.status == AppointmentStatus.SCHEDULED)
        completed = sum(1 for a in appointments if a.status == AppointmentStatus.COMPLETED)
        cancelled = sum(1 for a in appointments if a.status == AppointmentStatus.CANCELLED)

        billed = round(sum(inv.net_payable for inv in invoices), 2)
        collected = round(
            sum(inv.net_payable for inv in invoices if inv.status == InvoiceStatus.PAID), 2
        )
        outstanding = round(billed - collected, 2)

        return AnalyticsSummaryOut(
            total_patients=len(patients),
            total_doctors=len(doctors),
            total_appointments=len(appointments),
            scheduled_appointments=scheduled,
            completed_appointments=completed,
            cancelled_appointments=cancelled,
            total_billed_bdt=billed,
            total_collected_bdt=collected,
            outstanding_bdt=outstanding,
            doctor_utilization=self._analytics.get_doctor_utilization(),
        )
