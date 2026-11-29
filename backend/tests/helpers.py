"""Shared helpers for the Phase 3 tests."""
import io
import random

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.auth import verhoeff_check_digit

PASSWORD = "test-pass-123"   # DEMO_STAFF_PASSWORD in conftest.py
_google_sub = iter(range(100000000000000000001, 100000000000000999999))
_aadhaar_seed = iter(range(10_000, 99_999))
_photo_seed = iter(range(5_000, 99_999))
_spot = iter(range(1, 10_000))


def make_aadhaar(seed: int) -> str:
    rnd = random.Random(seed)
    body = str(rnd.randint(2, 9)) + "".join(str(rnd.randint(0, 9)) for _ in range(10))
    return body + verhoeff_check_digit(body)


def google_token(sub: str | None = None, email: str = "citizen.test@gmail.com", verified: bool = True) -> str:
    """A token the fake Google checker in conftest.py accepts."""
    return f"test-google|{sub or next(_google_sub)}|{email}|{1 if verified else 0}"


def google_sign_in(client: TestClient, token: str, aadhaar: str | None = None, consent: bool = True):
    body = {"credential": token}
    if aadhaar is not None:
        body.update(aadhaar=aadhaar, consent=consent)
    return client.post("/api/auth/google", json=body)


def make_photo(seed: int | None = None) -> bytes:
    rnd = random.Random(next(_photo_seed) if seed is None else seed)
    img = Image.new("RGB", (640, 480), (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    d = ImageDraw.Draw(img)
    for _ in range(40):
        x, y = rnd.randint(0, 600), rnd.randint(0, 440)
        d.rectangle([x, y, x + rnd.randint(10, 120), y + rnd.randint(10, 120)],
                    fill=(rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    return buf.getvalue()


def new_spot() -> tuple[float, float]:
    """A location ~5 km away from every other test spot (so nothing is a duplicate by accident)."""
    n = next(_spot)
    return 18.0 + (n % 40) * 0.05, 79.0 + (n // 40) * 0.05


def near(spot: tuple[float, float], meters_north: float) -> tuple[float, float]:
    return spot[0] + meters_north / 111_320, spot[1]


def fake_groq(category: str, confidence=0.9, severity="MEDIUM"):
    def _f(description, urls):
        return {"category": category, "confidence": confidence, "severity": severity, "severity_reason": "test",
                "is_civic_issue": True, "photo_matches_text": True, "looks_like_screenshot": False,
                "language": "en", "ai_summary": description[:40], "danger_signals": [], "visible_objects": ["x"],
                "ai_source": "groq", "model": "test-model"}
    return _f


class Citizen:
    def __init__(self, client: TestClient):
        self.client = client
        r = google_sign_in(client, google_token(), make_aadhaar(next(_aadhaar_seed)))
        assert r.status_code == 200 and r.json()["token"], r.text
        self.h = {"Authorization": "Bearer " + r.json()["token"]}
        self.photos: dict[str, bytes] = {}

    def submit(self, spot, desc="Garbage dumped near the gate", photo: bytes | None = None) -> dict:
        photo = photo or make_photo()
        r = self.client.post("/api/complaints", headers=self.h,
                             data={"description": desc, "latitude": str(spot[0]), "longitude": str(spot[1])},
                             files=[("photos", ("p.jpg", photo, "image/jpeg"))])
        assert r.status_code == 200, r.text
        self.photos[r.json()["complaint_id"]] = photo
        return r.json()

    def get(self, cid: str) -> dict:
        r = self.client.get(f"/api/complaints/{cid}", headers=self.h)
        assert r.status_code == 200, r.text
        return r.json()

    def reopen(self, cid: str, reason="Still not fixed, please check again"):
        return self.client.post(f"/api/complaints/{cid}/reopen", headers=self.h, json={"reason": reason})


def staff(app, username: str, password: str = PASSWORD) -> TestClient:
    """A separate browser (own cookie jar) logged in as this staff user."""
    cl = TestClient(app, headers={"X-Requested-With": "nagarseva"})
    r = cl.post("/api/staff/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return cl


def detail(cl: TestClient, cid: str) -> dict:
    r = cl.get(f"/api/staff/complaints/{cid}")
    assert r.status_code == 200, r.text
    return r.json()


def act(cl: TestClient, cid: str, action: str, version: int | None = None, **body):
    if version is None:
        version = detail(cl, cid)["version"]
    return cl.post(f"/api/staff/complaints/{cid}/{action}", json={"version": version, **body})


def resolve(cl: TestClient, cid: str, photo: bytes | None, note="Cleared the garbage and cleaned the spot",
            version: int | None = None):
    if version is None:
        version = detail(cl, cid)["version"]
    files = [("photo", ("after.jpg", photo, "image/jpeg"))] if photo else None
    return cl.post(f"/api/staff/complaints/{cid}/resolve", data={"version": str(version), "note": note},
                   files=files)
