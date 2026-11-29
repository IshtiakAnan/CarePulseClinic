# Self-Directed Learning Log & Reflection Essay (CO4, PO12)

**Student:** Ishtiak Ahmad Anan | **Roll:** 2203124 | **Series:** 2022 | **Section:** C  
**Course:** CSE 3206 (Software Engineering Sessional) | **Date:** 30.11.2026  
**Selected New Tool / Technique:** **Swagger / OpenAPI 3.1 (Contract-Driven API Documentation & Validation)**

---

## Part 1: Self-Directed Learning Log

| Date | Learning Milestone | Primary Resource Used | Practical Application in CarePulse | Verification / Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Nov 24 | Studied OpenAPI 3.1 specification structure (`paths`, `components.schemas`, `responses`) | OpenAPI 3.1.0 Spec & Swagger Docs | Mapped CarePulse domain entities and error envelopes into typed contract definitions | Defined `ErrorResponse` & 6 router tag groups |
| Nov 25 | Learned FastAPI automatic OpenAPI generation and Pydantic v2 field constraints | FastAPI & Pydantic v2 Official Docs | Added field regexes, min/max bounds, HTTP 400/402/404/409 responses, and examples | Live Swagger UI served at `/docs` and `/redoc` |
| Nov 26 | Practiced separating domain rules from persistence/payment/SMS SDKs | PyTest & `unittest.mock` Docs | Designed Repository ABCs, PaymentGateway Adapters, and Strategy/Observer unit tests | 29 unit tests running without touching disk or network |
| Nov 27 | Learned Selenium 4 WebDriver explicit waits & headless Firefox automation | Selenium Python Docs & MDN | Built end-to-end browser tests exercising Patient, Slot Conflict, Billing, and `/docs` | `tests/e2e/test_clinic_selenium.py` passes in 4.2s |
| Nov 28 | Implemented automated OpenAPI contract drift testing and GitHub Actions CI | GitHub Actions Docs & Ruff Docs | Wrote `scripts/export_openapi.py` and `test_openapi_contract.py` + `.github/workflows/ci.yml` | 37/37 tests pass with 93.90% coverage |
| Nov 29 | Practiced Git conflict resolution & PR review workflow | Pro Git Book & GitHub PR Docs | Resolved real merge conflict in `appointment_service.py`; prepared Accepted & Revised PRs | Commit `1485af6` & `docs/evidence/merge_conflict_log.txt` |

---

## Part 2: Reflection Essay

<!-- ESSAY_START -->
When designing CarePulse, a Smart Clinic Appointment and Billing System, my most consequential architectural decision was adopting **Swagger and OpenAPI 3.1** as my self-directed software engineering technique alongside a layered FastAPI and SQLite architecture. Earlier sessional labs taught me Git collaboration, GoF design patterns, and C++ unit testing with Google Test, yet left an integration gap whenever a backend API had to communicate unambiguously with web clients, QA testers, and external payment modules. Writing static Markdown documentation or manually exporting Postman collections inevitably drifts out of sync as routes evolve. By selecting contract-driven OpenAPI 3.1 through FastAPI and Pydantic v2, every REST endpoint's request constraints, HTTP status codes, and structured error schemas (`400`, `402`, `404`, `409`) become executable code that automatically renders interactive Swagger UI at `/docs` and exports a versioned `docs/openapi.json` specification.

Applying this stack across six cohesive modules introduced several concrete engineering challenges. The first challenge was **schema drift and validation consistency**. Early prototypes validated input only inside HTML forms, which risked bypassing constraints through direct REST calls. Moving validation into Pydantic schemas (`PatientCreate`, `AppointmentCreate`, `ConsultationCreate`) and adding `test_openapi_contract.py` to compare `app.openapi()` against `docs/openapi.json` forced every API change to remain synchronized with the published contract. A second challenge involved **isolating external dependencies during Test-Driven Development**. Payment providers such as bKash and Stripe-style card processors return incompatible payloads (`dict` versus integer-cent tuples), and SQLite persistence introduces stateful test coupling. Defining clean `PaymentGateway` adapters, `NotificationChannelFactory` abstractions, and Repository interfaces allowed me to inject strict `unittest.mock.Mock(spec=...)` doubles during unit tests, achieving fast sub-second TDD cycles before running real SQLite integration tests.

A third challenge occurred during **browser automation and configuration management**. Headless Firefox tests via Selenium initially failed due to race conditions after form redirects and driver resolution issues in isolated environments. Replacing arbitrary sleeps with explicit `WebDriverWait` assertions on `#flash-success` and `#flash-error` banners stabilized the end-to-end workflow across registration, conflict booking, consultation, bKash settlement, and Swagger UI rendering. Similarly, when `fix/slot-overlap-guard` (clinic hours `09:00–20:00` and daily capacity limits) collided with `feat/appointment-scheduling` (double-booking prevention) inside `validate_slot_rules()`, Git halted with a merge conflict. Inspecting the conflict markers carefully taught me to preserve both constraints cleanly and verify the merged behavior immediately against unit tests before committing.

Evaluating my learning resources honestly revealed clear strengths and trade-offs. The official OpenAPI 3.1 specification and FastAPI documentation provided authoritative, accurate schemas and dependency-injection patterns that prevented antipatterns. The PyTest and Selenium documentation offered reliable recipes for fixtures, parameterized boundaries, and headless browser waits. I also used AI coding assistance to accelerate UI template scaffolding, edge-case test brainstorming, and report formatting; however, reviewing its output critically taught me never to trust unverified snippets. Writing failing TDD assertions first and validating every route in live Swagger UI and Selenium caught subtle bugs—such as import ordering, form validation edge cases, and diagram layout scaling—that passive reading would have missed.

Building on these lessons, my realistic next skill to learn is **containerized multi-environment deployment and automated API fuzzing** using **Docker**, **PostgreSQL with Alembic migrations**, and **Schemathesis**. While SQLite and single-process CI served CarePulse effectively for a single-clinic MVP, production healthcare software demands reproducible database schema migrations, isolated container networking, and property-based OpenAPI fuzz testing to uncover unexpected edge-case failures before release. Mastering those tools is the logical next step from this sessional project toward production-grade software engineering.
<!-- ESSAY_END -->
