"""Backend features for the Flutter app: worker token login, device registration, capture info, push queue."""
import json
import time

import pytest
from fastapi.testclient import TestClient

from app import ai, notify
from app.main import app
from helpers import PASSWORD, Citizen, act, fake_groq, make_photo, new_spot, staff


@pytest.fixture(scope="module")
def client(app_client):
    return app_client


@pytest.fixture
def garbage(monkeypatch):
    monkeypatch.setattr(ai, "analyze", fake_groq("garbage_pile"))


def app_worker(username="sanitation.worker1") -> dict:
    cl = TestClient(app)  # no CSRF header: the app uses a bearer token
    r = cl.post("/api/staff/token-login", json={"username": username, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_worker_token_login(client, garbage):
    cl = TestClient(app)
    assert cl.post("/api/staff/token-login", json={"username": "sanitation.worker1", "password": "bad-pass-1"}).status_code == 401
    r = cl.post("/api/staff/token-login", json={"username": "sanitation.admin", "password": PASSWORD})
    assert r.status_code == 403  # admins use the web portal
    h = app_worker()
    assert cl.get("/api/staff/me", headers=h).json()["role"] == "FIELD_WORKER"
    assert "set-cookie" not in r.headers or "ns_staff" not in r.headers.get("set-cookie", "")

    cid = Citizen(client).submit(new_spot())["complaint_id"]
    act(staff(app, "sanitation.admin"), cid, "genuine", worker="sanitation.worker1")
    jobs = cl.get("/api/staff/complaints?tab=assigned", headers=h).json()
    assert cid in [j["complaint_id"] for j in jobs]
    v = cl.get(f"/api/staff/complaints/{cid}", headers=h).json()["version"]
    # bearer writes need no CSRF header
    assert cl.post(f"/api/staff/complaints/{cid}/start", headers=h, json={"version": v}).json()["status"] == "IN_PROGRESS"
    # the after photo, with the app's capture stamp
    d = cl.get(f"/api/staff/complaints/{cid}", headers=h).json()
    cap = json.dumps([{"source": "gallery", "latitude": d["latitude"] + 0.01, "longitude": d["longitude"],
                       "taken_at": "2026-11-28T10:00:00+05:30"}])
    r = cl.post(f"/api/staff/complaints/{cid}/resolve", headers=h,
                data={"version": str(d["version"]), "note": "Garbage cleared by the team", "capture_info": cap},
                files=[("photo", ("a.jpg", make_photo(), "image/jpeg"))])
    assert r.status_code == 200, r.text
    rev = r.json()["metadata"]["review"]
    assert rev["after_photo_capture"]["source"] == "gallery"
    assert any("gallery" in n for n in rev["after_photo_notes"])
    assert any("m from the complaint" in n for n in rev["after_photo_notes"])  # ~1.1 km away

    assert cl.post("/api/staff/logout", headers=h).status_code == 200
    assert cl.get("/api/staff/me", headers=h).status_code == 401


def test_capture_info_on_citizen_report(client, garbage):
    cit = Citizen(client)
    spot = new_spot()
    cap = json.dumps([{"source": "camera", "latitude": spot[0] + 0.009, "longitude": spot[1], "accuracy_m": 8,
                       "taken_at": "2026-11-28T09:59:00Z"}])
    r = client.post("/api/complaints", headers=cit.h,
                    data={"description": "Garbage dumped near the lake", "latitude": str(spot[0]),
                          "longitude": str(spot[1]), "capture_info": cap},
                    files=[("photos", ("p.jpg", make_photo(), "image/jpeg"))])
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["images"][0]["app_capture"]["source"] == "camera"
    assert m["ai_flags"]["in_app_camera"] is True
    assert 900 < m["ai_flags"]["exif_gps_distance_m"] < 1100
    assert m["ai_flags"]["legitimacy_level"] == "AMBER"  # photo taken ~1 km from the pin

    bad = client.post("/api/complaints", headers=cit.h,
                      data={"description": "Garbage dumped near the lake", "latitude": str(spot[0]),
                            "longitude": str(spot[1]), "capture_info": "{not json"},
                      files=[("photos", ("p.jpg", make_photo(), "image/jpeg"))])
    assert bad.status_code == 400


def test_device_registration(client):
    cit = Citizen(client)
    tok = "fcm-" + "x" * 60
    r = client.post("/api/devices", headers=cit.h, json={"token": tok, "platform": "android", "lang": "te"})
    assert r.status_code == 200 and r.json()["push_enabled"] is False
    assert client.post("/api/devices", headers=cit.h, json={"token": "short"}).status_code == 400
    h = app_worker("roads.worker1")
    assert client.post("/api/staff/devices", headers=h, json={"token": tok, "platform": "ios"}).status_code == 200
    from app.db import SessionLocal
    from app.models import DeviceToken
    with SessionLocal() as db:
        d = db.query(DeviceToken).filter_by(token=tok).one()
        assert d.owner_type == "staff" and d.platform == "ios"  # the phone now belongs to whoever logged in last
    assert client.post("/api/staff/devices", headers=h, json={"token": tok, "remove": True}).status_code == 200
    with SessionLocal() as db:
        assert db.query(DeviceToken).filter_by(token=tok).count() == 0
    assert client.post("/api/auth/logout", headers=cit.h).status_code == 200
    assert client.get("/api/me", headers=cit.h).status_code == 401


def test_push_sent_after_commit_only(client, garbage, monkeypatch):
    sent = []
    monkeypatch.setattr(notify, "push_ready", lambda: True)
    monkeypatch.setattr(notify, "_send_one", lambda *a: sent.append(a))
    cit = Citizen(client)
    client.post("/api/devices", headers=cit.h, json={"token": "citizen-phone-" + "a" * 40, "lang": "hi"})
    h = app_worker("sanitation.worker2")
    client.post("/api/staff/devices", headers=h, json={"token": "worker-phone-" + "b" * 40, "lang": "en"})

    cid = cit.submit(new_spot())["complaint_id"]
    admin = staff(app, "sanitation.admin")
    # a refused action (stale version) must not notify anyone
    assert act(admin, cid, "genuine", version=999, worker="sanitation.worker2").status_code == 409
    act(admin, cid, "genuine", worker="sanitation.worker2")
    time.sleep(0.3)
    events = [(tok[:6], cidx, code) for tok, lang, cidx, code in sent]
    assert ("citize", cid, "REGISTERED") in events
    assert ("citize", cid, "ASSIGNED") in events
    assert ("worker", cid, "NEW_JOB") in events
    assert len([e for e in events if e[1] == cid]) == 3
    assert [lang for tok, lang, c, code in sent if code == "ASSIGNED"] == ["hi"]


def test_push_message_texts():
    m = notify.build_message("tok", "te", "GRV-2026-11-000009", "RESOLVED")["message"]
    assert m["notification"]["title"] == "సమస్య పరిష్కరించబడింది"
    assert m["data"] == {"complaint_id": "GRV-2026-11-000009", "event": "RESOLVED"}
    assert notify.build_message("tok", "xx", "GRV-1", "NEW_JOB")["message"]["notification"]["title"] == "New job assigned to you"
