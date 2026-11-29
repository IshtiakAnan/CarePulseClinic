# CarePulse — Smart Clinic Appointment & Billing System

**Course:** CSE 3206 — Software Engineering Sessional (RUET, 22 Series)  
**Author:** Ishtiak Ahmad Anan (Roll: `2203124`, Section: `C`)

CarePulse is a modular, persistent outpatient clinic management platform engineered across the full Software Development Lifecycle (SDLC) using **FastAPI**, **SQLite**, **Jinja2**, **PyTest + `unittest.mock`**, **Selenium WebDriver (Firefox)**, **GitHub Actions CI**, and **Swagger / OpenAPI 3.1** (self-directed tool).

---

## Functional Modules (6 Modules)
1. **Patient & Doctor Registry (`app/services/registry_service.py`)** — Register, search, and validate unique patient phone numbers, billing tiers (`REGULAR`, `SENIOR`, `INSURED`), and doctor BMDC licenses.
2. **Conflict-Free Appointment Scheduling (`app/services/appointment_service.py`)** — Books outpatient visits enforcing operating hours (`09:00–20:00`), doctor daily capacity, and double-booking prevention (backed by SQLite partial unique index).
3. **Consultation & Prescriptions (`app/services/consultation_service.py`)** — Records vitals, clinical diagnosis, and itemized prescriptions, automatically transitioning appointments to `COMPLETED`.
4. **Billing & Payment Processing (`app/services/billing_service.py`)** — Dynamically computes itemized invoices via the **Strategy** pattern and processes settlements (`BKASH`, `CARD`, `CASH`) via the **Adapter** pattern.
5. **Notifications & Audit Log (`app/services/notification_service.py`)** — Reacts to domain events via the **Observer** bus and dispatches alerts through **Factory Method** channels (`SMS`, `EMAIL`, `AUDIT_LOG`).
6. **Clinic Analytics & OpenAPI Explorer (`app/services/analytics_service.py`)** — Aggregates live revenue, visit status breakdown, doctor utilization, and exposes OpenAPI 3.1 docs at `/docs`.

---

## Architecture & Design Patterns

| Category | Pattern | Implementation | Problem Solved | Rejected Alternative |
| :--- | :--- | :--- | :--- | :--- |
| **Creational** | **Factory Method** | `app/patterns/factory.py` | Decouples channel instantiation (`Email`, `SMS`, `AuditLog`) from callers | Abstract Factory (overkill for single-product family) |
| **Structural** | **Adapter** | `app/patterns/adapter.py` | Unifies incompatible `LegacyBkashSDK` and `MockCardProcessorSDK` behind `PaymentGateway` | Facade (simplifies subsystems rather than adapting interfaces) |
| **Behavioral** | **Strategy** | `app/patterns/strategy.py` | Switches fee/discount rules (`Standard`, `Senior 20%`, `Insurance 70/30`, `Follow-Up 50%`) at runtime | Template Method (static inheritance prevents runtime switching) |
| **Behavioral** | **Observer** | `app/patterns/observer.py` | Decouples booking/consultation/payment transactions from audit & SMS side effects | Direct coupling inside services (violates SRP/OCP) |

---

## Quick Start

```bash
cd /home/anan/Projects/CarePulseClinic
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# Launch web UI + OpenAPI Swagger server
.venv/bin/uvicorn app.main:app --reload
```
- **Web UI Dashboard:** `http://127.0.0.1:8000/`
- **Interactive Swagger UI (OpenAPI 3.1):** `http://127.0.0.1:8000/docs`
- **ReDoc Specification:** `http://127.0.0.1:8000/redoc`

---

## Running Tests, Coverage & Linting

```bash
# Lint check
.venv/bin/ruff check app tests scripts

# Unit + Integration + OpenAPI Contract tests with coverage
.venv/bin/pytest -m "not e2e" --cov=app --cov-report=term-missing

# Headless Firefox Selenium E2E tests
.venv/bin/pytest tests/e2e -m e2e -v

# Full test suite (all 37 tests, ~94% coverage)
.venv/bin/pytest --cov=app --cov-report=term-missing
```

---

## Configuration Management & SDLC Evidence
- **Branches:** Consistent `feat/*`, `fix/*`, `test/*`, `docs/*` branches merged into `main`.
- **TDD Evidence:** Failing RED commits (`3042b77`, `cc28ad0`) precede GREEN implementation commits.
- **Merge Conflict Resolution:** Real conflict triggered in `app/services/appointment_service.py` between `fix/slot-overlap-guard` and `feat/appointment-scheduling` and resolved cleanly in commit `1485af6` (see [`docs/evidence/merge_conflict_log.txt`](docs/evidence/merge_conflict_log.txt)).
- **CI Pipeline:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) executes Ruff lint, unit/integration coverage, OpenAPI contract sync checks, and headless Firefox Selenium E2E tests.
- **Reports & Docs:**
  - [`docs/Lab_6_Project_Report.pdf`](docs/Lab_6_Project_Report.pdf) — Full SDLC report with UML diagrams, test report, and screenshots
  - [`docs/Reflection_Essay_and_Learning_Log.md`](docs/Reflection_Essay_and_Learning_Log.md) — Learning log & 500–700 word reflection essay
  - [`docs/GITHUB_SETUP_GUIDE.md`](docs/GITHUB_SETUP_GUIDE.md) — GitHub push & PR workflow walkthrough
  - [`docs/VIVA_GUIDE.md`](docs/VIVA_GUIDE.md) — 5-minute demo & viva preparation notes

---

## AI Usage Disclosure
AI coding assistance was used to accelerate UI template scaffolding, test-case brainstorming, and documentation formatting. All architecture choices, pattern designs, TDD test assertions, merge conflict resolutions, and OpenAPI verification checks were reviewed, executed, and verified directly by the author.
