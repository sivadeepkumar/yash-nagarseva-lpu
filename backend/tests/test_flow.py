"""End-to-end tests. Needs a PostGIS database in DATABASE_URL (see README 'Running tests')."""
import io
import random

import pytest  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from app import ai, storage  # noqa: E402
from app.auth import verhoeff_check_digit, verhoeff_valid  # noqa: E402
from app.config import settings  # noqa: E402
from helpers import google_sign_in, google_token  # noqa: E402

BASE_LAT, BASE_LNG = 17.4401, 78.3489


def make_aadhaar(seed: int) -> str:
    rnd = random.Random(seed)
    body = str(rnd.randint(2, 9)) + "".join(str(rnd.randint(0, 9)) for _ in range(10))
    return body + verhoeff_check_digit(body)


def make_photo(seed: int) -> bytes:
    rnd = random.Random(seed)
    img = Image.new("RGB", (640, 480), (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    d = ImageDraw.Draw(img)
    for _ in range(40):
        x, y = rnd.randint(0, 600), rnd.randint(0, 440)
        d.rectangle([x, y, x + rnd.randint(10, 120), y + rnd.randint(10, 120)],
                    fill=(rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    return buf.getvalue()


def offset(meters_north: float, meters_east: float = 0.0):
    return BASE_LAT + meters_north / 111_320, BASE_LNG + meters_east / (111_320 * 0.9537)


def fake_groq(category: str, confidence=0.9, severity="MEDIUM", civic=True, matches=True):
    def _f(description, urls):
        return {"category": category, "confidence": confidence, "severity": severity, "severity_reason": "test",
                "is_civic_issue": civic, "photo_matches_text": matches, "looks_like_screenshot": False,
                "language": "en", "ai_summary": description[:40], "danger_signals": [], "visible_objects": ["x"],
                "ai_source": "groq", "model": "test-model"}
    return _f


@pytest.fixture(scope="module")
def client(app_client):
    return app_client


def login(client, who, aadhaar=None, consent=True):
    """Google sign-in for Google account `who`, with Aadhaar the first time."""
    return google_sign_in(client, google_token(sub=f"flow-{who}"), aadhaar, consent)


def submit(client, token, desc, lat, lng, photo_seed):
    return client.post(
        "/api/complaints",
        headers={"Authorization": f"Bearer {token}"},
        data={"description": desc, "latitude": str(lat), "longitude": str(lng), "landmark": "test"},
        files=[("photos", (f"p{photo_seed}.jpg", make_photo(photo_seed), "image/jpeg"))],
    )


def test_verhoeff():
    a = make_aadhaar(1)
    assert len(a) == 12 and verhoeff_valid(a)
    assert not verhoeff_valid(a[:-1] + str((int(a[-1]) + 1) % 10))


def test_phase1_rules(client):
    # first Google sign-in: no session yet, Aadhaar is asked for
    r = login(client, "a")
    assert r.status_code == 200 and r.json() == {"needs_aadhaar": True}
    assert login(client, "a", "123412341234").status_code == 400          # bad checksum
    assert login(client, "a", make_aadhaar(1), consent=False).status_code == 400
    r = login(client, "a", make_aadhaar(1))
    assert r.status_code == 200 and r.json()["verified"] and r.json()["token"]
    # same Aadhaar on a different Google account is refused
    assert login(client, "b", make_aadhaar(1)).status_code == 409
    # returning citizen: Google only, no Aadhaar
    r = login(client, "a")
    assert r.status_code == 200 and r.json()["token"] and not r.json()["needs_aadhaar"]
    # not a Google token / Google email not verified
    assert google_sign_in(client, "made-up-token").status_code == 401
    assert google_sign_in(client, google_token(verified=False), make_aadhaar(2)).status_code == 401
    # the phone number / OTP sign-in is gone
    assert client.post("/api/auth/request-otp", json={"mobile": "9876500001"}).status_code in (404, 405)
    assert client.post("/api/auth/verify", json={"mobile": "9876500001", "otp": "1"}).status_code in (404, 405)


def test_unverified_cannot_submit(client):
    r = client.post("/api/complaints", data={"description": "x" * 10, "latitude": "1", "longitude": "1"},
                    files=[("photos", ("a.jpg", make_photo(0), "image/jpeg"))])
    assert r.status_code == 401


def test_fallback_goes_to_triage(client):
    tok = login(client, "c3", make_aadhaar(3)).json()["token"]
    r = submit(client, tok, "Garbage pile near the school gate for a week", *offset(5000), 30)
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["classification"]["ai_source"] == "keyword_fallback"
    assert m["classification"]["category"] == "garbage_pile"
    assert m["routing"]["routing_status"] == "NEEDS_TRIAGE"
    assert m["current_department"] == "TRIAGE"
    assert "aadhaar_vault_token" not in m["citizen"]
    # photo saved in private storage (MinIO bucket, or the images/ folder)
    uri = m["images"][0]["image_uri"]
    assert uri.startswith(f"s3://{settings.s3_bucket}/" if settings.storage_backend == "s3" else "images/")
    assert storage.exists(uri)
    # the citizen sees a plain-language timeline
    assert m["timeline"][0]["note"].startswith("Complaint registered")


def test_auto_assign_duplicates_and_isolation(client, monkeypatch):
    tok = login(client, "c4", make_aadhaar(4)).json()["token"]
    tok2 = login(client, "c5", make_aadhaar(5)).json()["token"]

    monkeypatch.setattr(ai, "analyze", fake_groq("garbage_pile"))
    m1 = submit(client, tok, "Garbage dumped at bus stop", *offset(0), 101).json()
    assert m1["routing"]["routing_status"] == "AUTO_ASSIGNED"
    assert m1["current_department"] == "SANITATION"
    assert m1["ai_flags"]["legitimacy_level"] == "GREEN"

    # same category, 40 m away, another citizen -> duplicate
    m2 = submit(client, tok2, "Lots of garbage near the bus stop", *offset(40), 102).json()
    assert m2["duplicate"]["is_duplicate"] is True
    assert m2["duplicate"]["master_complaint_id"] == m1["complaint_id"]
    assert m2["routing"]["routing_status"] == "LINKED_DUPLICATE"
    assert m2["routing"]["admin_notified"] is False
    assert 30 < m2["duplicate"]["distance_m"] < 50

    # same category but 180 m away -> new complaint
    m3 = submit(client, tok2, "Garbage on the main road", *offset(180), 103).json()
    assert m3["duplicate"]["is_duplicate"] is False

    # different category within 60 m -> new complaint
    monkeypatch.setattr(ai, "analyze", fake_groq("streetlight_fault"))
    m4 = submit(client, tok2, "Streetlight not working", *offset(0, 60), 104).json()
    assert m4["duplicate"]["is_duplicate"] is False
    assert m4["current_department"] == "ELECTRICAL"

    # low confidence -> triage
    monkeypatch.setattr(ai, "analyze", fake_groq("pothole_road_damage", confidence=0.4))
    m5 = submit(client, tok2, "Road problem", *offset(3000), 105).json()
    assert m5["routing"]["routing_status"] == "NEEDS_TRIAGE"

    # reused photo (same image as m1) far away -> RED -> triage
    monkeypatch.setattr(ai, "analyze", fake_groq("pothole_road_damage"))
    m6 = submit(client, tok2, "Big pothole here", *offset(8000), 101).json()
    assert m6["ai_flags"]["reused_photo"] is True
    assert m6["ai_flags"]["legitimacy_level"] == "RED"
    assert m6["routing"]["routing_status"] == "NEEDS_TRIAGE"

    # Department isolation: Sanitation sees m1 (with reporter_count 2) but not the duplicate or others
    r = client.get("/api/departments/SANITATION/complaints", headers={"X-Department-Key": "san-key"})
    ids = [x["complaint_id"] for x in r.json()]
    assert m1["complaint_id"] in ids and m2["complaint_id"] not in ids and m4["complaint_id"] not in ids
    mine = next(x for x in r.json() if x["complaint_id"] == m1["complaint_id"])
    assert mine["duplicate"]["reporter_count"] == 2
    n = client.get("/api/departments/SANITATION/notifications", headers={"X-Department-Key": "san-key"}).json()
    assert [x["complaint_id"] for x in n].count(m1["complaint_id"]) == 1
    assert m2["complaint_id"] not in [x["complaint_id"] for x in n]
    # Wrong key for another department
    assert client.get("/api/departments/SANITATION/complaints", headers={"X-Department-Key": "roads-key"}).status_code == 401
    # Citizen can only see own complaints
    assert client.get(f"/api/complaints/{m1['complaint_id']}", headers={"Authorization": f"Bearer {tok2}"}).status_code == 404
    img = m1["images"][0]["image_id"]
    assert client.get(f"/api/complaints/{m1['complaint_id']}/images/{img}",
                      headers={"Authorization": f"Bearer {tok}"}).status_code == 200


def test_non_image_rejected(client):
    tok = login(client, "c6", make_aadhaar(6)).json()["token"]
    r = client.post("/api/complaints", headers={"Authorization": f"Bearer {tok}"},
                    data={"description": "garbage here", "latitude": str(BASE_LAT), "longitude": str(BASE_LNG)},
                    files=[("photos", ("x.jpg", b"not an image", "image/jpeg"))])
    assert r.status_code == 400
