from contextlib import contextmanager
from datetime import datetime, timezone
import json
import sqlite3
from typing import Iterator

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    age INTEGER NOT NULL,
    tier TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    license_code TEXT NOT NULL UNIQUE,
    consultation_fee REAL NOT NULL,
    daily_capacity INTEGER NOT NULL DEFAULT 12,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    visit_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_active_doctor_slot
ON appointments(doctor_id, visit_date, time_slot)
WHERE status != 'CANCELLED';

CREATE TABLE IF NOT EXISTS consultations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE CASCADE,
    vitals TEXT NOT NULL,
    diagnosis TEXT NOT NULL,
    prescription_json TEXT NOT NULL,
    medication_fee REAL NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE CASCADE,
    strategy_used TEXT NOT NULL,
    base_fee REAL NOT NULL,
    medication_fee REAL NOT NULL,
    discount_amount REAL NOT NULL,
    insurance_covered REAL NOT NULL,
    net_payable REAL NOT NULL,
    status TEXT NOT NULL,
    payment_method TEXT,
    transaction_id TEXT,
    created_at TEXT NOT NULL,
    paid_at TEXT
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    channel TEXT NOT NULL,
    recipient TEXT NOT NULL,
    message TEXT NOT NULL,
    external_ref TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class DatabaseManager:
    """Manages SQLite connections, relational schema initialization, and demo seeding."""

    def __init__(self, db_path: str = "carepulse.db") -> None:
        self.db_path = db_path

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection with foreign keys enabled and automatic commit/rollback."""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        """Create all CarePulse relational tables and unique slot indexes if missing."""
        with self.connection() as conn:
            conn.executescript(SCHEMA_SQL)

    def seed_demo_data(self) -> None:
        """Populate realistic initial records when the database has no patients yet."""
        now = utc_now_iso()
        with self.connection() as conn:
            existing = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
            if existing > 0:
                return

            conn.executemany(
                "INSERT INTO patients (full_name, phone, age, tier, email, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("Rahim Uddin", "01711223344", 66, "SENIOR", "rahim@clinic.local", now),
                    ("Farhana Yasmin", "01811223355", 31, "INSURED", "farhana@clinic.local", now),
                    ("Tanvir Hasan", "01911223366", 27, "REGULAR", "tanvir@clinic.local", now),
                ],
            )
            conn.executemany(
                "INSERT INTO doctors (full_name, specialization, license_code, consultation_fee, daily_capacity, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("Dr. Nadia Islam", "Cardiology", "BMDC-44210", 1200.0, 12, now),
                    ("Dr. Mahmudul Karim", "Medicine", "BMDC-38901", 800.0, 15, now),
                    ("Dr. Samira Chowdhury", "Pediatrics", "BMDC-51204", 900.0, 10, now),
                ],
            )
            conn.executemany(
                "INSERT INTO appointments (patient_id, doctor_id, visit_date, time_slot, reason, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (1, 1, "2026-11-30", "10:00", "Routine cardiac follow-up", "COMPLETED", now),
                    (2, 2, "2026-12-01", "11:00", "Seasonal fever and cough", "SCHEDULED", now),
                ],
            )
            prescriptions = json.dumps(
                [
                    {"medicine_name": "Atorvastatin 10mg", "dosage": "0+0+1 x 30d", "cost": 300.0}
                ]
            )
            conn.execute(
                "INSERT INTO consultations (appointment_id, vitals, diagnosis, prescription_json, medication_fee, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (1, "BP 125/80, HR 72", "Controlled hypertension", prescriptions, 300.0, now),
            )
            conn.execute(
                "INSERT INTO invoices (appointment_id, strategy_used, base_fee, medication_fee, "
                "discount_amount, insurance_covered, net_payable, status, payment_method, transaction_id, created_at, paid_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    1,
                    "SENIOR_DISCOUNT",
                    1200.0,
                    300.0,
                    240.0,
                    0.0,
                    1260.0,
                    "PAID",
                    "BKASH",
                    "BKA-SEED1001",
                    now,
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO notifications (event_type, entity_id, channel, recipient, message, external_ref, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    "INVOICE_PAID",
                    1,
                    "SMS",
                    "01711223344",
                    "Invoice #1 settled via BKASH (1260.0 BDT)",
                    "SMS-SEED1001",
                    now,
                ),
            )
