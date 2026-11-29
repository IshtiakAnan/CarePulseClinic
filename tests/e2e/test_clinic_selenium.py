import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="module")
def live_server_url(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("e2e_db") / "carepulse_e2e.db"
    port = _find_free_port()
    app = create_app(db_path=str(db_file), seed=True)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 10
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)

    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture()
def firefox_driver():
    os.environ.setdefault("SE_OFFLINE", "false")
    options = Options()
    options.add_argument("-headless")
    options.add_argument("--width=1366")
    options.add_argument("--height=900")
    driver = webdriver.Firefox(options=options)
    driver.implicitly_wait(3)
    yield driver
    driver.quit()


@pytest.mark.e2e
def test_selenium_end_to_end_clinic_workflow_and_swagger_ui(
    live_server_url: str, firefox_driver: webdriver.Firefox
):
    driver = firefox_driver
    wait = WebDriverWait(driver, 10)
    screenshots_dir = Path(os.getenv("CAREPULSE_E2E_SCREENSHOTS", "")) if os.getenv("CAREPULSE_E2E_SCREENSHOTS") else None

    # 1. Dashboard loads seeded KPIs
    driver.get(f"{live_server_url}/")
    assert "Clinic Operations Dashboard" in driver.page_source
    assert driver.find_element(By.ID, "kpi-patients").text == "3"
    if screenshots_dir:
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(screenshots_dir / "01_dashboard.png"))

    # 2. Register a new SENIOR patient via Web UI
    driver.get(f"{live_server_url}/registry")
    driver.find_element(By.ID, "patient_full_name").send_keys("Ayesha Siddiqua")
    driver.find_element(By.ID, "patient_phone").send_keys("01799887766")
    age_input = driver.find_element(By.ID, "patient_age")
    age_input.clear()
    age_input.send_keys("67")
    Select(driver.find_element(By.ID, "patient_tier")).select_by_value("SENIOR")
    driver.find_element(By.ID, "patient_email").send_keys("ayesha@clinic.local")
    driver.find_element(By.ID, "submit-patient").click()

    flash_ok = wait.until(EC.visibility_of_element_located((By.ID, "flash-success")))
    assert "Ayesha Siddiqua" in flash_ok.text
    assert "01799887766" in driver.find_element(By.ID, "patients-table").text

    # 3. Book an appointment and verify double-booking displays conflict banner
    driver.get(f"{live_server_url}/appointments")
    patient_select = Select(driver.find_element(By.ID, "appt_patient_id"))
    for opt in patient_select.options:
        if "Ayesha Siddiqua" in opt.text:
            patient_select.select_by_visible_text(opt.text)
            break
    date_input = driver.find_element(By.ID, "appt_visit_date")
    date_input.clear()
    date_input.send_keys("2026-12-20")
    slot_input = driver.find_element(By.ID, "appt_time_slot")
    slot_input.clear()
    slot_input.send_keys("15:30")
    driver.find_element(By.ID, "submit-appointment").click()

    flash_ok = wait.until(EC.visibility_of_element_located((By.ID, "flash-success")))
    assert "2026-12-20 15:30" in flash_ok.text
    if screenshots_dir:
        driver.save_screenshot(str(screenshots_dir / "02_appointments.png"))

    # Attempt duplicate slot booking -> expect flash-error
    patient_select = Select(driver.find_element(By.ID, "appt_patient_id"))
    for opt in patient_select.options:
        if "Ayesha Siddiqua" in opt.text:
            patient_select.select_by_visible_text(opt.text)
            break
    date_input = driver.find_element(By.ID, "appt_visit_date")
    date_input.clear()
    date_input.send_keys("2026-12-20")
    slot_input = driver.find_element(By.ID, "appt_time_slot")
    slot_input.clear()
    slot_input.send_keys("15:30")
    driver.find_element(By.ID, "submit-appointment").click()

    flash_err = wait.until(EC.visibility_of_element_located((By.ID, "flash-error")))
    assert "already has an active appointment" in flash_err.text

    # 4. Record consultation -> completes appointment
    driver.get(f"{live_server_url}/consultations")
    consult_select = Select(driver.find_element(By.ID, "consult_appt_id"))
    for opt in consult_select.options:
        if "Ayesha Siddiqua" in opt.text:
            consult_select.select_by_visible_text(opt.text)
            break
    driver.find_element(By.ID, "consult_diagnosis").send_keys("Seasonal bronchitis")
    driver.find_element(By.ID, "consult_med_name").send_keys("Azithro 500mg")
    driver.find_element(By.ID, "consult_med_dosage").send_keys("1+0+0 x 5d")
    med_cost = driver.find_element(By.ID, "consult_med_cost")
    med_cost.clear()
    med_cost.send_keys("200")
    driver.find_element(By.ID, "submit-consultation").click()

    flash_ok = wait.until(EC.visibility_of_element_located((By.ID, "flash-success")))
    assert "COMPLETED" in flash_ok.text

    # 5. Generate invoice (SENIOR_DISCOUNT) and pay via BKASH
    driver.get(f"{live_server_url}/billing")
    bill_select = Select(driver.find_element(By.ID, "bill_appt_id"))
    for opt in bill_select.options:
        if "Ayesha Siddiqua" in opt.text:
            bill_select.select_by_visible_text(opt.text)
            break
    driver.find_element(By.ID, "submit-invoice").click()

    flash_ok = wait.until(EC.visibility_of_element_located((By.ID, "flash-success")))
    assert "SENIOR_DISCOUNT" in flash_ok.text

    pay_button = driver.find_element(By.CSS_SELECTOR, "#invoices-table button.pay-btn")
    pay_button.click()
    flash_ok = wait.until(EC.visibility_of_element_located((By.ID, "flash-success")))
    assert "paid via BKASH" in flash_ok.text
    if screenshots_dir:
        driver.save_screenshot(str(screenshots_dir / "03_billing_paid.png"))

    # 6. Verify Analytics reflects updated revenue and notification log
    driver.get(f"{live_server_url}/analytics")
    assert "INVOICE_PAID" in driver.page_source
    if screenshots_dir:
        driver.save_screenshot(str(screenshots_dir / "04_analytics.png"))

    # 7. Verify Swagger /docs OpenAPI UI renders
    driver.get(f"{live_server_url}/docs")
    swagger_title = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".swagger-ui .title"))
    )
    assert "CarePulse Smart Clinic API" in swagger_title.text
    if screenshots_dir:
        driver.save_screenshot(str(screenshots_dir / "05_swagger_ui.png"))
