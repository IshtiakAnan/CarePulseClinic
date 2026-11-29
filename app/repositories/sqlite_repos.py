import json
import sqlite3

from app.database import DatabaseManager, utc_now_iso
from app.domain.enums import AppointmentStatus, ChannelType, InvoiceStatus
from app.domain.schemas import (
    AppointmentCreate,
    AppointmentOut,
    ConsultationCreate,
    ConsultationOut,
    DoctorCreate,
    DoctorOut,
    DoctorUtilizationOut,
    InvoiceOut,
    NotificationOut,
    PatientCreate,
    PatientOut,
    PrescriptionItem,
)
from app.repositories.interfaces import (
    AnalyticsRepository,
    AppointmentRepository,
    ConsultationRepository,
    DoctorRepository,
    InvoiceRepository,
    NotificationRepository,
    PatientRepository,
)


def _row_to_patient(row: sqlite3.Row) -> PatientOut:
    return PatientOut(**dict(row))


def _row_to_doctor(row: sqlite3.Row) -> DoctorOut:
    return DoctorOut(**dict(row))


def _row_to_appointment(row: sqlite3.Row) -> AppointmentOut:
    return AppointmentOut(**dict(row))


def _row_to_consultation(row: sqlite3.Row) -> ConsultationOut:
    items = [PrescriptionItem(**item) for item in json.loads(row["prescription_json"])]
    return ConsultationOut(
        id=row["id"],
        appointment_id=row["appointment_id"],
        vitals=row["vitals"],
        diagnosis=row["diagnosis"],
        prescriptions=items,
        medication_fee=row["medication_fee"],
        created_at=row["created_at"],
    )


def _row_to_invoice(row: sqlite3.Row) -> InvoiceOut:
    return InvoiceOut(**dict(row))


class SQLitePatientRepository(PatientRepository):
    """SQLite-backed PatientRepository."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, payload: PatientCreate) -> PatientOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO patients (full_name, phone, age, tier, email, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    payload.full_name.strip(),
                    payload.phone.strip(),
                    payload.age,
                    payload.tier.value,
                    payload.email.strip(),
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM patients WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return _row_to_patient(row)

    def get_by_id(self, patient_id: int) -> PatientOut | None:
        with self._db.connection() as conn:
            row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
            return _row_to_patient(row) if row else None

    def get_by_phone(self, phone: str) -> PatientOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE phone = ?", (phone.strip(),)
            ).fetchone()
            return _row_to_patient(row) if row else None

    def list_all(self, query: str | None = None) -> list[PatientOut]:
        with self._db.connection() as conn:
            if query:
                like = f"%{query.strip()}%"
                rows = conn.execute(
                    "SELECT * FROM patients WHERE full_name LIKE ? OR phone LIKE ? ORDER BY id DESC",
                    (like, like),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
            return [_row_to_patient(r) for r in rows]


class SQLiteDoctorRepository(DoctorRepository):
    """SQLite-backed DoctorRepository."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, payload: DoctorCreate) -> DoctorOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO doctors (full_name, specialization, license_code, consultation_fee, daily_capacity, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    payload.full_name.strip(),
                    payload.specialization.strip(),
                    payload.license_code.strip().upper(),
                    round(payload.consultation_fee, 2),
                    payload.daily_capacity,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM doctors WHERE id = ?", (cur.lastrowid,)).fetchone()
            return _row_to_doctor(row)

    def get_by_id(self, doctor_id: int) -> DoctorOut | None:
        with self._db.connection() as conn:
            row = conn.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
            return _row_to_doctor(row) if row else None

    def get_by_license(self, license_code: str) -> DoctorOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM doctors WHERE license_code = ?", (license_code.strip().upper(),)
            ).fetchone()
            return _row_to_doctor(row) if row else None

    def list_all(self, specialization: str | None = None) -> list[DoctorOut]:
        with self._db.connection() as conn:
            if specialization:
                rows = conn.execute(
                    "SELECT * FROM doctors WHERE LOWER(specialization) LIKE LOWER(?) ORDER BY id DESC",
                    (f"%{specialization.strip()}%",),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
            return [_row_to_doctor(r) for r in rows]


class SQLiteAppointmentRepository(AppointmentRepository):
    """SQLite-backed AppointmentRepository."""

    _BASE_SELECT = (
        "SELECT a.*, p.full_name AS patient_name, d.full_name AS doctor_name "
        "FROM appointments a "
        "JOIN patients p ON p.id = a.patient_id "
        "JOIN doctors d ON d.id = a.doctor_id "
    )

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, payload: AppointmentCreate) -> AppointmentOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO appointments (patient_id, doctor_id, visit_date, time_slot, reason, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    payload.patient_id,
                    payload.doctor_id,
                    payload.visit_date,
                    payload.time_slot,
                    payload.reason.strip(),
                    AppointmentStatus.SCHEDULED.value,
                    now,
                ),
            )
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE a.id = ?", (cur.lastrowid,)
            ).fetchone()
            return _row_to_appointment(row)

    def get_by_id(self, appointment_id: int) -> AppointmentOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE a.id = ?", (appointment_id,)
            ).fetchone()
            return _row_to_appointment(row) if row else None

    def find_active_slot(
        self, doctor_id: int, visit_date: str, time_slot: str
    ) -> AppointmentOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE a.doctor_id = ? AND a.visit_date = ? AND a.time_slot = ? AND a.status != 'CANCELLED'",
                (doctor_id, visit_date, time_slot),
            ).fetchone()
            return _row_to_appointment(row) if row else None

    def count_active_for_doctor_on_date(self, doctor_id: int, visit_date: str) -> int:
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM appointments "
                "WHERE doctor_id = ? AND visit_date = ? AND status != 'CANCELLED'",
                (doctor_id, visit_date),
            ).fetchone()
            return int(row["cnt"])

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> AppointmentOut:
        with self._db.connection() as conn:
            conn.execute(
                "UPDATE appointments SET status = ? WHERE id = ?",
                (status.value, appointment_id),
            )
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE a.id = ?", (appointment_id,)
            ).fetchone()
            return _row_to_appointment(row)

    def list_all(self, status: AppointmentStatus | None = None) -> list[AppointmentOut]:
        with self._db.connection() as conn:
            if status:
                rows = conn.execute(
                    f"{self._BASE_SELECT} WHERE a.status = ? ORDER BY a.visit_date DESC, a.time_slot ASC",
                    (status.value,),
                ).fetchall()
            else:
                rows = conn.execute(
                    f"{self._BASE_SELECT} ORDER BY a.id DESC"
                ).fetchall()
            return [_row_to_appointment(r) for r in rows]


class SQLiteConsultationRepository(ConsultationRepository):
    """SQLite-backed ConsultationRepository."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, payload: ConsultationCreate, medication_fee: float) -> ConsultationOut:
        now = utc_now_iso()
        serialized = json.dumps([item.model_dump() for item in payload.prescriptions])
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO consultations (appointment_id, vitals, diagnosis, prescription_json, medication_fee, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    payload.appointment_id,
                    payload.vitals.strip(),
                    payload.diagnosis.strip(),
                    serialized,
                    round(medication_fee, 2),
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM consultations WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return _row_to_consultation(row)

    def get_by_appointment(self, appointment_id: int) -> ConsultationOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM consultations WHERE appointment_id = ?", (appointment_id,)
            ).fetchone()
            return _row_to_consultation(row) if row else None

    def list_all(self) -> list[ConsultationOut]:
        with self._db.connection() as conn:
            rows = conn.execute("SELECT * FROM consultations ORDER BY id DESC").fetchall()
            return [_row_to_consultation(r) for r in rows]


class SQLiteInvoiceRepository(InvoiceRepository):
    """SQLite-backed InvoiceRepository."""

    _BASE_SELECT = (
        "SELECT i.*, p.full_name AS patient_name "
        "FROM invoices i "
        "JOIN appointments a ON a.id = i.appointment_id "
        "JOIN patients p ON p.id = a.patient_id "
    )

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(
        self,
        appointment_id: int,
        strategy_used: str,
        base_fee: float,
        medication_fee: float,
        discount_amount: float,
        insurance_covered: float,
        net_payable: float,
    ) -> InvoiceOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO invoices (appointment_id, strategy_used, base_fee, medication_fee, "
                "discount_amount, insurance_covered, net_payable, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    appointment_id,
                    strategy_used,
                    base_fee,
                    medication_fee,
                    discount_amount,
                    insurance_covered,
                    net_payable,
                    InvoiceStatus.UNPAID.value,
                    now,
                ),
            )
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE i.id = ?", (cur.lastrowid,)
            ).fetchone()
            return _row_to_invoice(row)

    def get_by_id(self, invoice_id: int) -> InvoiceOut | None:
        with self._db.connection() as conn:
            row = conn.execute(f"{self._BASE_SELECT} WHERE i.id = ?", (invoice_id,)).fetchone()
            return _row_to_invoice(row) if row else None

    def get_by_appointment(self, appointment_id: int) -> InvoiceOut | None:
        with self._db.connection() as conn:
            row = conn.execute(
                f"{self._BASE_SELECT} WHERE i.appointment_id = ?", (appointment_id,)
            ).fetchone()
            return _row_to_invoice(row) if row else None

    def mark_paid(
        self,
        invoice_id: int,
        payment_method: str,
        transaction_id: str,
        status: InvoiceStatus = InvoiceStatus.PAID,
    ) -> InvoiceOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            conn.execute(
                "UPDATE invoices SET status = ?, payment_method = ?, transaction_id = ?, paid_at = ? "
                "WHERE id = ?",
                (status.value, payment_method, transaction_id, now, invoice_id),
            )
            row = conn.execute(f"{self._BASE_SELECT} WHERE i.id = ?", (invoice_id,)).fetchone()
            return _row_to_invoice(row)

    def list_all(self) -> list[InvoiceOut]:
        with self._db.connection() as conn:
            rows = conn.execute(f"{self._BASE_SELECT} ORDER BY i.id DESC").fetchall()
            return [_row_to_invoice(r) for r in rows]


class SQLiteNotificationRepository(NotificationRepository):
    """SQLite-backed NotificationRepository."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(
        self,
        event_type: str,
        entity_id: int,
        channel: ChannelType,
        recipient: str,
        message: str,
        external_ref: str,
    ) -> NotificationOut:
        now = utc_now_iso()
        with self._db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO notifications (event_type, entity_id, channel, recipient, message, external_ref, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (event_type, entity_id, channel.value, recipient, message, external_ref, now),
            )
            row = conn.execute(
                "SELECT * FROM notifications WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return NotificationOut(**dict(row))

    def list_all(self, limit: int = 50) -> list[NotificationOut]:
        with self._db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM notifications ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [NotificationOut(**dict(r)) for r in rows]


class SQLiteAnalyticsRepository(AnalyticsRepository):
    """SQLite-backed AnalyticsRepository executing aggregate reporting queries."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_doctor_utilization(self) -> list[DoctorUtilizationOut]:
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    d.id AS doctor_id,
                    d.full_name AS doctor_name,
                    d.specialization AS specialization,
                    COUNT(a.id) AS total_appointments,
                    COALESCE(SUM(CASE WHEN a.status = 'COMPLETED' THEN 1 ELSE 0 END), 0) AS completed_appointments
                FROM doctors d
                LEFT JOIN appointments a ON a.doctor_id = d.id
                GROUP BY d.id
                ORDER BY total_appointments DESC, d.id ASC
                """
            ).fetchall()
            return [DoctorUtilizationOut(**dict(r)) for r in rows]
