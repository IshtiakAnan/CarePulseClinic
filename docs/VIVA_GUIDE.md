# 5-Minute Live Demo & Viva Cheat Sheet

**Project:** CarePulse — Smart Clinic Appointment & Billing System  
**Student:** Ishtiak Ahmad Anan | **Roll:** 2203124 | **Course:** CSE 3206

---

## 1. Quick Launch Commands (Before Entering Viva)
```bash
cd /home/anan/Projects/CarePulseClinic
.venv/bin/uvicorn app.main:app --reload
```
Open two browser tabs:
- Tab 1: `http://127.0.0.1:8000` (CarePulse Web UI)
- Tab 2: `http://127.0.0.1:8000/docs` (Interactive Swagger / OpenAPI 3.1 UI)

Terminal ready in background to run:
```bash
.venv/bin/pytest -m "not e2e" --cov=app
.venv/bin/pytest tests/e2e -m e2e
git log --oneline --graph --all -n 18
```

---

## 2. 5-Minute Live Demo Flow
1. **30s — Architecture & 6 Modules (`Dashboard` + `Patients & Doctors`)**:
   - Show the 6 modules: (1) Patient & Doctor Registry, (2) Conflict-Free Appointments, (3) Consultations & Prescriptions, (4) Strategy Billing & Payment Adapters, (5) Observer Notifications & Audit Log, (6) Operational Analytics + OpenAPI `/docs`.
   - Point out SQLite persistence (`carepulse.db`, 6 normalized tables with foreign keys).
2. **60s — Conflict-Free Scheduling & Consultation**:
   - Book a slot on `/appointments`, try booking the exact same doctor/date/time again to show the `409 Conflict` duplicate-slot error banner (and mention operating hours `09:00-20:00` + daily capacity!).
   - Record a consultation on `/consultations` and show the appointment transitions to `COMPLETED`.
3. **60s — Design Patterns in Billing & Notifications**:
   - Generate an invoice on `/billing`: explain **Strategy Pattern** (`StandardFeeStrategy`, `SeniorCitizenDiscountStrategy` 20% off, `InsuranceCopayStrategy` 70/30, `FollowUpDiscountStrategy`).
   - Pay via `BKASH` or `CARD`: explain **Adapter Pattern** (`BkashGatewayAdapter` translating `LegacyBkashSDK.send_trx()`, `CardStripeGatewayAdapter` converting BDT to cents for `MockCardProcessorSDK`).
   - Show `/analytics` audit log: explain **Observer Pattern** (`ClinicEventBus` -> `AuditTrailObserver`) + **Factory Method Pattern** (`NotificationChannelFactory` creating `SMSChannel`, `EmailChannel`, `AuditLogChannel`).
4. **60s — New Tool: Swagger / OpenAPI 3.1 (`/docs`)**:
   - Show interactive Swagger UI, expand `POST /api/v1/appointments`, point out Pydantic validation, typed `ErrorResponse` (`400`, `404`, `409`), and run "Try it out" on `GET /api/v1/analytics/summary`.
   - Mention `tests/unit/test_openapi_contract.py` checks that `docs/openapi.json` stays synced with live routes!
5. **60s — TDD, Mocks, Selenium & Git Evidence**:
   - Show `git log --oneline --graph` (TDD Red-Green commits + Merge Conflict `1485af6` in `app/services/appointment_service.py`).
   - Show `pytest` 37/37 passing (93.90% coverage) + headless Firefox Selenium E2E test (`test_clinic_selenium.py`) + GitHub Actions CI (`.github/workflows/ci.yml`).

---

## 3. High-Probability Viva Questions & Crisp Answers
- **Q1: Why Agile Scrum instead of Waterfall?**
  - *A:* Clinic discount tiers, copay percentages, and scheduling rules evolve after stakeholder demos; Scrum lets us ship Patient/Appointment first and iterate on Billing/Analytics without freezing rules prematurely.
- **Q2: Explain each of your 3+ Design Patterns, the problem solved, and the rejected alternative.**
  - **Strategy (Behavioral)** (`app/patterns/strategy.py`): Solves nested `if/elif` pricing logic for Regular/Senior/Insured/Follow-Up tiers; rejected **Template Method** because subclassing the calculator prevents switching strategies dynamically at runtime.
  - **Adapter (Structural)** (`app/patterns/adapter.py`): Unifies incompatible external payment SDKs (`LegacyBkashSDK.send_trx` returning `dict`, `MockCardProcessorSDK.charge_cents` taking integer cents) behind `PaymentGateway.charge()`; rejected **Facade** because Facade simplifies a multi-class subsystem rather than converting one incompatible interface to an existing target contract.
  - **Factory Method (Creational)** (`app/patterns/factory.py`): Encapsulates creating `EmailChannel`, `SMSChannel`, and `AuditLogChannel`; rejected **Abstract Factory** (overkill for single-product channels vs multi-object families) and raw `if/elif` instantiation (violates OCP).
  - **Observer (Behavioral)** (`app/patterns/observer.py`): Decouples `AppointmentService`, `ConsultationService`, and `BillingService` from audit logging and SMS dispatching; rejected direct service coupling (violates SRP/OCP) and heavy external brokers like RabbitMQ.
- **Q3: How did you do TDD and how did mocks help?**
  - *A:* We wrote failing tests first (e.g. `3042b77`, `cc28ad0` in Git log) before implementing services/patterns. `unittest.mock.Mock(spec=...)` isolates Repository ABCs, payment SDKs, and SMS/SMTP clients so unit tests verify business logic deterministically without disk I/O or real payment calls.
- **Q4: How did your merge conflict happen and how did you resolve it?**
  - *A:* `fix/slot-overlap-guard` added operating hours (`09:00-20:00`) and daily capacity checks in `validate_slot_rules()` (`app/services/appointment_service.py`), while `feat/appointment-scheduling` concurrently edited the same lines for double-booking collision checks. Merging both triggered `CONFLICT (content)` (`1485af6`), which I resolved manually by keeping all three validations in sequence and verifying with unit tests.
- **Q5: Why Swagger/OpenAPI 3.1 as your new tool, and what alternative did you compare it with?**
  - *A:* Unlike manual Markdown docs or exported Postman collections—which go stale whenever routes or error payloads change—FastAPI's OpenAPI 3.1 generates live Swagger UI (`/docs`) directly from Pydantic schemas and is verified automatically in CI by `test_openapi_contract.py`.
