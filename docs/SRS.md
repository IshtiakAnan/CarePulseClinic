# Software Requirements Specification (SRS) — CarePulse Clinic

## 1. Project Overview
**CarePulse** is a modular Smart Clinic Appointment, Consultation, and Billing Management System built with **FastAPI**, **SQLite**, **Jinja2**, **PyTest**, **Selenium WebDriver**, **GitHub Actions CI**, and **OpenAPI 3.1 / Swagger UI**. It supports end-to-end outpatient clinic operations across six cohesive modules with persistent relational storage and clean design patterns.

## 2. Process Model Selection & Justification
- **Selected Model**: **Agile Scrum (Iterative & Incremental Sprints)**
- **Justification**:
  - **Evolving Rules**: Clinic discount policies (senior discounts, insurance copays, follow-up rules) and scheduling rules (operating hours, daily caps) evolve after receptionist and physician feedback.
  - **Early Value Delivery**: Core patient/doctor registration and slot scheduling (Sprint 1) deliver usable value before advanced billing adapters, audit observers, and analytics (Sprints 2–3).
  - **Continuous Verification**: Each sprint closes with automated TDD tests, Selenium UI verification, and OpenAPI contract validation in CI.
- **Rejected Alternative (Waterfall)**: Freezing all billing tiers, payment gateway integrations, and reporting requirements upfront risks late discovery of integration mismatches and delays working software until the very end of the lifecycle.

## 3. Functional Requirements (FR)
- **FR-01 (Patient Registry)**: Register, list, and search patients with unique phone validation and tier classification (`REGULAR`, `SENIOR`, `INSURED`).
- **FR-02 (Doctor Registry)**: Register and search doctors by specialization, consultation fee, and active license code.
- **FR-03 (Appointment Scheduling)**: Book appointments for valid patient/doctor pairs while enforcing clinic operating hours (`09:00`–`20:00`), doctor daily slot capacity, and strict double-booking prevention.
- **FR-04 (Appointment Lifecycle)**: Cancel scheduled appointments and transition appointments to `COMPLETED` when a consultation is recorded.
- **FR-05 (Consultation & Prescriptions)**: Record vitals, clinical diagnosis, and itemized prescriptions linked to a scheduled appointment.
- **FR-06 (Dynamic Invoice Calculation)**: Generate itemized invoices for completed consultations applying runtime `BillingStrategy` rules (`STANDARD`, `SENIOR_DISCOUNT`, `INSURANCE_COPAY`, `FOLLOW_UP`).
- **FR-07 (Payment Gateway Processing)**: Settle unpaid invoices through external payment adapters (`bKash`, `CARD`) with receipt transaction IDs and double-payment prevention.
- **FR-08 (Event Notification & Audit Trail)**: Automatically emit domain events via an Observer bus and dispatch notifications through Factory-created channels (`EMAIL`, `SMS`, `AUDIT_LOG`).
- **FR-09 (Operational Analytics)**: Aggregate clinic KPIs (total patients, doctors, appointments by status, total billed/collected revenue, doctor workload).
- **FR-10 (Interactive API Contract)**: Expose an OpenAPI 3.1 specification (`/openapi.json`) and interactive Swagger UI (`/docs`).

## 4. Non-Functional Requirements (NFR)
- **NFR-01 (Data Persistence & Integrity)**: All core records persist in SQLite with foreign-key constraints and atomic transaction boundaries.
- **NFR-02 (Maintainability & Extensibility)**: Layered architecture (`domain`, `patterns`, `repositories`, `services`, `api`, `web`) enforcing SOLID principles and >= 85% automated unit/integration test coverage.
- **NFR-03 (Reliability & Validation)**: Invalid inputs return deterministic HTTP 400/404/409/422 structured JSON errors without crashes.
- **NFR-04 (Performance)**: Common CRUD API endpoints respond in < 200 ms locally under single-clinic load.
- **NFR-05 (Usability)**: Server-rendered web interface requires zero external CDNs and supports keyboard/form navigation across desktop and CI headless browsers.

## 5. User Stories & Use Cases
### User Stories
1. **US-01**: *As a Clinic Receptionist*, I want to register a patient with their tier (`REGULAR`, `SENIOR`, `INSURED`) so that subsequent billing automatically applies eligible discounts.
2. **US-02**: *As a Receptionist*, I want the scheduler to reject overlapping doctor time slots so two patients are never double-booked.
3. **US-03**: *As a Physician*, I want to record diagnosis notes and prescription items for a scheduled appointment so the visit automatically completes and becomes billable.
4. **US-04**: *As a Billing Clerk*, I want to pay an invoice using bKash or Card via a unified payment interface so gateway differences never block checkout.
5. **US-05**: *As a Clinic Admin*, I want real-time analytics and an immutable audit notification log so I can monitor daily revenue and system events.

### Primary Use Cases
- **UC-01**: Register Patient and Doctor (`Receptionist / Admin` -> `RegistryService` -> `SQLite`)
- **UC-02**: Schedule Conflict-Free Appointment (`Receptionist` -> `AppointmentService` -> `ClinicEventBus`)
- **UC-03**: Record Medical Consultation (`Doctor` -> `ConsultationService` -> `Appointment` marked `COMPLETED`)
- **UC-04**: Generate Invoice & Process Payment (`Billing Clerk` -> `BillingService` + `BillingStrategy` + `PaymentGatewayAdapter`)
- **UC-05**: Inspect Operational KPIs & OpenAPI Docs (`Clinic Admin / Integrator` -> `AnalyticsService` / `/docs`)
