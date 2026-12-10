from datetime import timedelta
from types import SimpleNamespace

from app.api.routes.appointments import hospital_now
from app.core.dependencies import permission_codes
from app.models.clinical import Appointment
from app.models.operations import Notification
from tests.test_v8_workflows import env


def test_legacy_nurse_ocr_grant_is_filtered():
    nurse = SimpleNamespace(name="Nurse", permissions=[
        SimpleNamespace(code="documents.ocr"),
        SimpleNamespace(code="patient.clinical.read"),
    ])
    user = SimpleNamespace(roles=[nurse])
    assert permission_codes(user) == {"patient.clinical.read"}


def test_general_ai_restricted_for_reception(env):
    c, h, _, _, _ = env
    result = c.post("/api/v1/ai/chat", headers=h("desk"), json={"message": "Hello"})
    assert result.status_code == 403


def test_dashboard_counts_not_limited_by_preview(env):
    c, h, ids, sessions, _ = env
    now = hospital_now()
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    from app.models.clinical import Patient
    with sessions() as db:
        hospital_id = db.get(Patient, ids["p"]).hospital_id
        for i in range(305):
            db.add(Appointment(hospital_id=hospital_id, patient_id=ids["p"],
                               doctor_id=ids["d"], start_at=day+timedelta(minutes=i),
                               status="confirmed"))
        for i in range(205):
            db.add(Notification(user_id=ids["admin"], category="test",
                                title="Synthetic notification", body="Test", is_read=False))
        db.commit()
    result = c.get("/api/v1/admin/dashboard", headers=h())
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["visits_today"] == 305
    assert data["appointment_activity"][-1]["count"] == 305
    assert len(data["today_schedule"]) == 5
    assert data["unread_notifications"] == 205
    other = c.get("/api/v1/admin/dashboard", headers=h("other")).json()
    assert other["visits_today"] == 0
    assert other["unread_notifications"] == 0


def test_hospital_local_past_appointment_rejected(env):
    c, h, ids, _, _ = env
    result = c.post("/api/v1/appointments", headers=h(), json={
        "patient_id": ids["p"], "doctor_id": ids["d"],
        "start_at": (hospital_now()-timedelta(minutes=10)).isoformat(),
    })
    assert result.status_code == 422


def test_patient_cannot_cancel_in_consultation(env):
    from tests.test_v8_workflows import book
    a, _ = book(env)
    c, h, _, _, _ = env
    for status in ("checked_in", "in_consultation"):
        response = c.patch(f"/api/v1/appointments/{a['id']}/status", headers=h(),
                           json={"status": status})
        assert response.status_code == 200, response.text
    response = c.post(f"/api/v1/portal/appointments/{a['id']}/cancel", headers=h("patient"))
    assert response.status_code == 409
