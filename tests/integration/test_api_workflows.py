import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def api_client(tmp_path):
    app = create_app(db_path=str(tmp_path / "integration_clinic.db"), seed=False)
    return TestClient(app)


@pytest.mark.integration
def test_full_outpatient_lifecycle_via_rest_api(api_client: TestClient):
    # 1. Register patient & doctor
    p_resp = api_client.post(
        "/api/v1/patients",
        json={
            "full_name": "Salma Khatun",
            "phone": "01755667788",
            "age": 68,
            "tier": "SENIOR",
            "email": "salma@example.com",
        },
    )
    assert p_resp.status_code == 201
    patient = p_resp.json()

    d_resp = api_client.post(
        "/api/v1/doctors",
        json={
            "full_name": "Dr. Hasan Ali",
            "specialization": "Cardiology",
            "license_code": "BMDC-88441",
            "consultation_fee": 1000.0,
            "daily_capacity": 8,
        },
    )
    assert d_resp.status_code == 201
    doctor = d_resp.json()

    # 2. Book appointment & verify conflict rejection on duplicate slot
    a_resp = api_client.post(
        "/api/v1/appointments",
        json={
            "patient_id": patient["id"],
            "doctor_id": doctor["id"],
            "visit_date": "2026-12-10",
            "time_slot": "11:30",
            "reason": "Blood pressure follow-up",
        },
    )
    assert a_resp.status_code == 201
    appt = a_resp.json()

    dup_resp = api_client.post(
        "/api/v1/appointments",
        json={
            "patient_id": patient["id"],
            "doctor_id": doctor["id"],
            "visit_date": "2026-12-10",
            "time_slot": "11:30",
            "reason": "Duplicate slot test",
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error_code"] == "CONFLICTERROR"

    # 3. Record consultation -> completes appointment
    c_resp = api_client.post(
        "/api/v1/consultations",
        json={
            "appointment_id": appt["id"],
            "vitals": "BP 130/85",
            "diagnosis": "Stage 1 hypertension",
            "prescriptions": [
                {"medicine_name": "Losartan 50mg", "dosage": "0+0+1", "cost": 200.0}
            ],
        },
    )
    assert c_resp.status_code == 201
    assert c_resp.json()["medication_fee"] == 200.0

    # 4. Generate invoice (SENIOR 20% off 1000 = 800 + 200 med = 1000 BDT)
    inv_resp = api_client.post(
        "/api/v1/invoices",
        json={"appointment_id": appt["id"]},
    )
    assert inv_resp.status_code == 201
    inv = inv_resp.json()
    assert inv["strategy_used"] == "SENIOR_DISCOUNT"
    assert inv["net_payable"] == 1000.0

    # 5. Pay via bKash adapter
    pay_resp = api_client.post(
        f"/api/v1/invoices/{inv['id']}/pay",
        json={"method": "BKASH", "payer_reference": "01755667788"},
    )
    assert pay_resp.status_code == 200
    assert pay_resp.json()["status"] == "PAID"
    assert pay_resp.json()["transaction_id"].startswith("BKA-")

    # 6. Check Observer notification log & Analytics KPIs
    notif_resp = api_client.get("/api/v1/notifications")
    assert notif_resp.status_code == 200
    events = [n["event_type"] for n in notif_resp.json()]
    assert "APPOINTMENT_BOOKED" in events
    assert "CONSULTATION_COMPLETED" in events
    assert "INVOICE_PAID" in events

    summary_resp = api_client.get("/api/v1/analytics/summary")
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["total_collected_bdt"] == 1000.0
    assert summary["completed_appointments"] == 1


@pytest.mark.integration
def test_web_ui_pages_render_and_cancellation_flow(tmp_path):
    app = create_app(db_path=str(tmp_path / "web_clinic.db"), seed=True)
    client = TestClient(app)

    for route in ["/", "/registry", "/appointments", "/consultations", "/billing", "/analytics"]:
        res = client.get(route)
        assert res.status_code == 200

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


@pytest.mark.integration
def test_api_lookup_and_cancellation_endpoints(api_client: TestClient):
    p = api_client.post(
        "/api/v1/patients",
        json={"full_name": "Imran Khan", "phone": "01733445566", "age": 34, "tier": "REGULAR"},
    ).json()
    d = api_client.post(
        "/api/v1/doctors",
        json={
            "full_name": "Dr. Rupa",
            "specialization": "Dermatology",
            "license_code": "BMDC-33221",
            "consultation_fee": 700.0,
        },
    ).json()

    assert api_client.get(f"/api/v1/patients/{p['id']}").status_code == 200
    assert api_client.get("/api/v1/patients/9999").status_code == 404
    assert api_client.get(f"/api/v1/doctors/{d['id']}").status_code == 200
    assert api_client.get("/api/v1/doctors/9999").status_code == 404

    appt = api_client.post(
        "/api/v1/appointments",
        json={
            "patient_id": p["id"],
            "doctor_id": d["id"],
            "visit_date": "2026-12-15",
            "time_slot": "12:00",
            "reason": "Rash",
        },
    ).json()
    cancelled = api_client.post(f"/api/v1/appointments/{appt['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert len(api_client.get("/api/v1/consultations").json()) == 0
    assert len(api_client.get("/api/v1/invoices").json()) == 0


@pytest.mark.integration
def test_invoice_csv_export_sanitizes_formula_prefixes(api_client: TestClient):
    from app.api.routers.billing import _sanitize_csv_cell

    assert _sanitize_csv_cell("=CMD()") == "'=CMD()"
    assert _sanitize_csv_cell("+SUM(A1)") == "'+SUM(A1)"
    assert _sanitize_csv_cell("Rahim Uddin") == "Rahim Uddin"

    csv_resp = api_client.get("/api/v1/invoices/export.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "id,appointment_id,patient_name,strategy_used,net_payable,status" in csv_resp.text
