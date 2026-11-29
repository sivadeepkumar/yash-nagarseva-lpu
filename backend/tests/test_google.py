"""Citizen sign-in: Google account + Aadhaar once. Token check, account linking, privacy, filing a complaint."""
import dataclasses

import pytest
from sqlalchemy import select, text

from app import ai, auth
from app.db import SessionLocal
from app.models import Citizen
from app.routers import citizen as citizen_router
from helpers import act, detail, fake_groq, google_sign_in, google_token, make_aadhaar, make_photo, new_spot, staff

EMAIL = "ravi.kumar.test@gmail.com"


@pytest.fixture(scope="module")
def client(app_client):
    return app_client


def test_config_shows_client_id(client):
    assert client.get("/api/auth/config").json() == {"google_client_id": "test-web-client.apps.googleusercontent.com"}
    assert client.get("/api/health").json()["google_sign_in"] is True


def test_first_sign_in_needs_aadhaar_then_google_is_enough(client):
    sub = "g-first-time"
    # step 1: Google only -> asked for Aadhaar, nothing saved yet
    assert google_sign_in(client, google_token(sub, EMAIL)).json() == {"needs_aadhaar": True}
    with SessionLocal() as db:
        assert db.scalar(select(Citizen).where(Citizen.google_sub == sub)) is None

    # step 2: same Google token + Aadhaar + consent -> signed in
    r = google_sign_in(client, google_token(sub, EMAIL), make_aadhaar(501))
    assert r.status_code == 200, r.text
    first = r.json()
    assert first["verified"] and first["token"] and first["email_masked"] == "ra*************@gmail.com"
    assert EMAIL not in r.text

    me = client.get("/api/me", headers={"Authorization": "Bearer " + first["token"]}).json()
    assert me["citizen_ref"] == first["citizen_ref"] and me["email_masked"] == first["email_masked"]

    # later: Google alone, same citizen (even if the Google email changed)
    again = google_sign_in(client, google_token(sub, "new.address@gmail.com")).json()
    assert again["citizen_ref"] == first["citizen_ref"] and again["email_masked"] == "ne*********@gmail.com"

    with SessionLocal() as db:
        c = db.scalar(select(Citizen).where(Citizen.google_sub == sub))
        assert c.aadhaar_verified and c.google_verified and c.aadhaar_vault_token
        row = db.execute(text("SELECT * FROM citizens WHERE google_sub = :s"), {"s": sub}).mappings().one()
        assert not any(v and ("@gmail.com" in str(v) and "*" not in str(v)) for v in row.values())
        assert "mobile" not in row


def test_one_aadhaar_one_google_account(client):
    aadhaar = make_aadhaar(502)
    assert google_sign_in(client, google_token("g-owner"), aadhaar).status_code == 200
    r = google_sign_in(client, google_token("g-someone-else"), aadhaar)
    assert r.status_code == 409 and "another Google account" in r.json()["detail"]


def test_bad_tokens_are_refused(client):
    assert google_sign_in(client, "not-a-google-token").status_code == 401
    assert google_sign_in(client, google_token(verified=False), make_aadhaar(503)).status_code == 401
    assert google_sign_in(client, google_token(email=""), make_aadhaar(503)).status_code == 401
    assert client.post("/api/auth/google", json={}).status_code == 422


def test_real_checker_refuses_forged_token(client, fake_google, monkeypatch):
    """The real google-auth check (no fake): a made-up token fails, with no network call."""
    from google.oauth2 import id_token
    monkeypatch.setattr(auth, "verify_google_token", fake_google)
    monkeypatch.setattr(id_token, "_fetch_certs", lambda request, url: {})
    forged = "eyJhbGciOiJSUzI1NiIsImtpZCI6IngifQ.eyJzdWIiOiIxIn0.c2ln"
    assert google_sign_in(client, forged, make_aadhaar(504)).status_code == 401


def test_sign_in_off_without_client_id(client, monkeypatch):
    off = dataclasses.replace(auth.settings, google_client_id="")
    monkeypatch.setattr(auth, "settings", off)
    monkeypatch.setattr(citizen_router, "settings", off)
    assert client.get("/api/auth/config").json()["google_client_id"] is None
    assert google_sign_in(client, google_token(), make_aadhaar(505)).status_code == 503


def test_google_citizen_reports_and_staff_see_verified(client, monkeypatch):
    monkeypatch.setattr(ai, "analyze", fake_groq("garbage_pile"))
    tok = google_sign_in(client, google_token(), make_aadhaar(506)).json()["token"]
    h = {"Authorization": "Bearer " + tok}
    spot = new_spot()
    r = client.post("/api/complaints", headers=h,
                    data={"description": "Garbage dumped near the school gate", "latitude": str(spot[0]),
                          "longitude": str(spot[1])},
                    files=[("photos", ("p.jpg", make_photo(), "image/jpeg"))])
    assert r.status_code == 200, r.text
    cid, cit = r.json()["complaint_id"], r.json()["citizen"]
    assert cit["google_verified"] is True and cit["aadhaar_verified"] is True
    assert "aadhaar_vault_token" not in cit and "google_sub" not in r.text and "mobile_masked" not in cit

    admin = staff(client.app, "sanitation.admin")
    d = detail(admin, cid)
    assert d["metadata"]["citizen"]["email_masked"].endswith("@gmail.com")
    assert "aadhaar_vault_token" not in d["metadata"]["citizen"]
    # staff actions still reach the citizen (push/in-app only; no SMS)
    assert act(admin, cid, "reject", reason="Not a civic problem, this is private land").status_code == 200
    timeline = client.get(f"/api/complaints/{cid}", headers=h).json()
    assert timeline["status"] == "REJECTED" and timeline["rejection_reason"]
