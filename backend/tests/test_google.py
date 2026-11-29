"""Citizen Google sign-in: token check, account linking, privacy, and filing a complaint."""
import dataclasses
import itertools

import pytest
from sqlalchemy import select, text

from app import ai, auth
from app.db import SessionLocal
from app.models import Citizen
from app.routers import citizen as citizen_router
from helpers import act, detail, fake_groq, make_photo, new_spot, staff

_sub = itertools.count(100000000000000000001)
EMAIL = "ravi.kumar.test@gmail.com"


@pytest.fixture(scope="module")
def client(app_client):
    return app_client


@pytest.fixture
def google(monkeypatch):
    """Pretend Google signed these tokens: the token text is looked up in this dict."""
    tokens: dict[str, dict] = {}

    def fake_verify(credential):
        if credential not in tokens:
            raise ValueError("bad token")
        return tokens[credential]

    monkeypatch.setattr(auth, "verify_google_token", fake_verify)
    return tokens


def google_token(tokens, sub=None, email=EMAIL, verified=True) -> str:
    sub = sub or str(next(_sub))
    tok = f"tok-{sub}-{email}-{verified}"
    tokens[tok] = {"sub": sub, "email": email, "email_verified": verified,
                   "iss": "https://accounts.google.com", "aud": "test-web-client.apps.googleusercontent.com"}
    return tok


def sign_in(client, tok):
    return client.post("/api/auth/google", json={"credential": tok})


def test_config_shows_client_id(client):
    assert client.get("/api/auth/config").json()["google_client_id"] == "test-web-client.apps.googleusercontent.com"


def test_google_sign_in_creates_and_reuses_one_account(client, google):
    sub = str(next(_sub))
    r = sign_in(client, google_token(google, sub))
    assert r.status_code == 200, r.text
    first = r.json()
    assert first["sign_in_method"] == "google" and first["verified"] is True
    assert first["email_masked"] == "ra*************@gmail.com" and first["mobile_masked"] is None
    assert EMAIL not in r.text

    me = client.get("/api/me", headers={"Authorization": "Bearer " + first["token"]}).json()
    assert me["citizen_ref"] == first["citizen_ref"] and me["contact_masked"] == first["email_masked"]

    # same Google account again (even with a new email) -> same citizen, not a second account
    again = sign_in(client, google_token(google, sub, email="new.address@gmail.com")).json()
    assert again["citizen_ref"] == first["citizen_ref"] and again["email_masked"] == "ne*********@gmail.com"

    with SessionLocal() as db:
        c = db.scalar(select(Citizen).where(Citizen.google_sub == sub))
        assert c.mobile is None and not c.aadhaar_verified and c.google_verified
        # the full email is not stored anywhere in the citizens table
        row = db.execute(text("SELECT * FROM citizens WHERE google_sub = :s"), {"s": sub}).mappings().one()
        assert not any("new.address@gmail.com" in str(v) for v in row.values())


def test_bad_tokens_are_refused(client, google, monkeypatch):
    assert sign_in(client, "not-a-google-token").status_code == 401
    assert sign_in(client, google_token(google, verified=False)).status_code == 401
    assert sign_in(client, google_token(google, email="")).status_code == 401
    assert client.post("/api/auth/google", json={}).status_code == 422


def test_real_checker_refuses_forged_token(client, monkeypatch):
    """The real google-auth check (no fake): a made-up token fails even before any network call."""
    from google.oauth2 import id_token
    monkeypatch.setattr(id_token, "_fetch_certs", lambda request, url: {})
    forged = "eyJhbGciOiJSUzI1NiIsImtpZCI6IngifQ.eyJzdWIiOiIxIn0.c2ln"
    assert sign_in(client, forged).status_code == 401


def test_google_off_without_client_id(client, google, monkeypatch):
    off = dataclasses.replace(auth.settings, google_client_id="")
    monkeypatch.setattr(auth, "settings", off)
    monkeypatch.setattr(citizen_router, "settings", off)
    assert client.get("/api/auth/config").json()["google_client_id"] is None
    assert sign_in(client, google_token(google)).status_code == 404


def test_google_citizen_can_report_and_staff_see_google_badge(client, google, monkeypatch):
    monkeypatch.setattr(ai, "analyze", fake_groq("garbage_pile"))
    tok = sign_in(client, google_token(google)).json()["token"]
    h = {"Authorization": "Bearer " + tok}
    spot = new_spot()
    r = client.post("/api/complaints", headers=h,
                    data={"description": "Garbage dumped near the school gate", "latitude": str(spot[0]),
                          "longitude": str(spot[1])},
                    files=[("photos", ("p.jpg", make_photo(), "image/jpeg"))])
    assert r.status_code == 200, r.text
    cid, cit = r.json()["complaint_id"], r.json()["citizen"]
    assert cit["sign_in_method"] == "google" and cit["google_verified"] is True
    assert cit["aadhaar_verified"] is False and "aadhaar_vault_token" not in cit
    assert "google_sub" not in r.text

    admin = staff(client.app, "sanitation.admin")
    d = detail(admin, cid)
    assert d["metadata"]["citizen"]["email_masked"].endswith("@gmail.com")
    # staff actions still reach the citizen (no mobile, so no SMS; must not crash)
    assert act(admin, cid, "reject", reason="Not a civic problem, this is private land").status_code == 200
    timeline = client.get(f"/api/complaints/{cid}", headers=h).json()
    assert timeline["status"] == "REJECTED" and timeline["rejection_reason"]


def test_mobile_citizens_unchanged(client):
    from helpers import Citizen as MobileCitizen
    me = client.get("/api/me", headers=MobileCitizen(client).h).json()
    assert me["sign_in_method"] == "mobile" and me["mobile_masked"].startswith("+91-")
