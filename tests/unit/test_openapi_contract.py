import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.unit
def test_openapi_spec_is_valid_documented_and_synced(tmp_path):
    app = create_app(db_path=str(tmp_path / "openapi.db"), seed=False)
    live_spec = app.openapi()

    assert live_spec["openapi"].startswith("3.1")
    assert live_spec["info"]["title"] == "CarePulse Smart Clinic API"
    assert len(live_spec["paths"]) >= 11

    for path, methods in live_spec["paths"].items():
        if not path.startswith("/api/v1"):
            continue
        for method_name, op in methods.items():
            assert op.get("summary"), f"Missing OpenAPI summary for {method_name.upper()} {path}"
            assert op.get("description"), f"Missing OpenAPI description for {method_name.upper()} {path}"
            assert op.get("tags"), f"Missing OpenAPI tags for {method_name.upper()} {path}"
            assert "200" in op["responses"] or "201" in op["responses"]

    exported = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
    assert exported.exists(), "docs/openapi.json must be generated via scripts/export_openapi.py"
    saved_spec = json.loads(exported.read_text(encoding="utf-8"))
    assert saved_spec == live_spec


@pytest.mark.unit
def test_swagger_and_redoc_endpoints_serve_ui(tmp_path):
    app = create_app(db_path=str(tmp_path / "docs.db"), seed=False)
    client = TestClient(app)

    swagger = client.get("/docs")
    assert swagger.status_code == 200
    assert "SwaggerUIBundle" in swagger.text

    redoc = client.get("/redoc")
    assert redoc.status_code == 200
    assert "redoc" in redoc.text.lower()
