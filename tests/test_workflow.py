"""End-to-end API tests: upload, processing, RBAC, review, export and dashboard."""
from conftest import login

RECORD_TEXT = """State: Madhya Pradesh
District: Indore
Tehsil: Indore
Village: Rau
Survey No: 45/2
Khasra No: 12
Area: 0.5 hectare
Owner Name: Ramesh Patel
Registration No: REG-889"""

INCOMPLETE_TEXT = """District: Indore
Village: Depalpur
Survey No: 77
Area: 300 sq m"""


def upload(client, headers, name, text, state=None):
    data = {"state": state} if state else {}
    return client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": (name, text.encode("utf-8"), "text/plain")},
        data=data,
    )


def create_user(client, admin, email, role, district=None):
    body = {"email": email, "full_name": "Test User", "password": "strong-pass-12345",
            "role": role, "district": district}
    r = client.post("/api/v1/users", headers=admin, json=body)
    assert r.status_code in (201, 409), r.text
    return login(client, email, "strong-pass-12345")


def test_health(client):
    assert client.get("/api/v1/health").json()["status"] == "ok"


def test_login_rejects_wrong_password(client):
    r = client.post("/api/v1/auth/login", data={"username": "admin@test.gov", "password": "wrong"})
    assert r.status_code == 401


def test_protected_routes_need_token(client):
    assert client.get("/api/v1/records").status_code == 401


def test_complete_document_is_auto_accepted(client, admin_headers):
    operator = create_user(client, admin_headers, "op1@test.gov", "operator")
    r = upload(client, operator, "rau-45-2.txt", RECORD_TEXT)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "processed"

    record = client.get(f"/api/v1/records/{body['record_id']}", headers=operator).json()
    assert record["status"] == "auto_accepted"
    assert record["data"]["khasra_number"] == "12"
    assert record["data"]["plot_area_sqm"] == 5000.0
    assert record["validation_errors"] == []


def test_duplicate_file_is_rejected(client, admin_headers):
    operator = create_user(client, admin_headers, "op1@test.gov", "operator")
    assert upload(client, operator, "copy.txt", RECORD_TEXT).status_code == 409


def test_viewer_cannot_upload(client, admin_headers):
    viewer = create_user(client, admin_headers, "viewer1@test.gov", "viewer")
    assert upload(client, viewer, "x.txt", RECORD_TEXT).status_code == 403


def test_unsupported_type_rejected(client, admin_headers):
    operator = create_user(client, admin_headers, "op1@test.gov", "operator")
    r = client.post("/api/v1/documents", headers=operator,
                    files={"file": ("malware.exe", b"abc", "application/octet-stream")})
    assert r.status_code == 422


def test_incomplete_record_goes_to_review_and_can_be_fixed(client, admin_headers):
    operator = create_user(client, admin_headers, "op2@test.gov", "operator")
    reviewer = create_user(client, admin_headers, "rev1@test.gov", "reviewer", district="Indore")
    body = upload(client, operator, "depalpur.txt", INCOMPLETE_TEXT).json()
    rid = body["record_id"]

    record = client.get(f"/api/v1/records/{rid}", headers=reviewer).json()
    assert record["status"] == "pending_review"
    assert any("owner name" in e for e in record["validation_errors"])

    # Approval is blocked while errors remain
    blocked = client.post(f"/api/v1/records/{rid}/decision", headers=reviewer, json={"decision": "approve"})
    assert blocked.status_code == 422

    fixed = client.patch(f"/api/v1/records/{rid}", headers=reviewer,
                         json={"owner_name": "Sunita Verma", "tehsil": "Depalpur"}).json()
    assert fixed["corrected"] is True
    assert fixed["validation_errors"] == []
    assert fixed["field_confidence"]["owner_name"] == 1.0

    approved = client.post(f"/api/v1/records/{rid}/decision", headers=reviewer, json={"decision": "approve"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"


def test_viewer_cannot_edit_or_decide(client, admin_headers):
    operator = create_user(client, admin_headers, "op3@test.gov", "operator")
    viewer = create_user(client, admin_headers, "viewer2@test.gov", "viewer")
    rid = upload(client, operator, "viewer-test.txt", INCOMPLETE_TEXT + "\nKhasra: 9").json()["record_id"]
    assert client.patch(f"/api/v1/records/{rid}", headers=viewer, json={"tehsil": "X"}).status_code == 403
    assert client.post(f"/api/v1/records/{rid}/decision", headers=viewer,
                       json={"decision": "reject"}).status_code == 403


def test_district_scope_hides_other_districts(client, admin_headers):
    outsider = create_user(client, admin_headers, "bhopal-rev@test.gov", "reviewer", district="Bhopal")
    rows = client.get("/api/v1/records", headers=outsider).json()
    assert all(r["data"].get("district") != "Indore" for r in rows)


def test_export_writes_outbox_and_marks_exported(client, admin_headers, tmp_path):
    operator = create_user(client, admin_headers, "op4@test.gov", "operator")
    upload(client, operator, "export-me.txt", RECORD_TEXT.replace("45/2", "99/9").replace("REG-889", "REG-1"))
    r = client.post("/api/v1/exports/lrmis", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["exported"] >= 1
    assert r.json()["destination"].startswith("outbox:")
    again = client.post("/api/v1/exports/lrmis", headers=admin_headers).json()
    assert again["exported"] == 0


def test_geojson_export(client, admin_headers):
    r = client.get("/api/v1/exports/geojson", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["type"] == "FeatureCollection"


def test_dashboard_and_audit(client, admin_headers):
    dash = client.get("/api/v1/dashboard", headers=admin_headers).json()
    assert dash["records_total"] >= 2
    assert set(dash["by_status"]) == {"auto_accepted", "pending_review", "approved", "rejected"}
    assert dash["extraction_accuracy"] is not None
    assert any(d["district"] == "Indore" for d in dash["by_district"])

    events = client.get("/api/v1/audit?action=record.created", headers=admin_headers).json()
    assert events and events[0]["entity"] == "record"


def test_admin_cannot_deactivate_self(client, admin_headers):
    me = client.get("/api/v1/auth/me", headers=admin_headers).json()
    r = client.patch(f"/api/v1/users/{me['id']}", headers=admin_headers, json={"is_active": False})
    assert r.status_code == 400
