# Test environment: set before the app's settings are imported.
# The test suite WIPES the database in DATABASE_URL. Run it only through docker-compose.test.yml.
import os
import tempfile

os.environ.setdefault("IMAGES_DIR", tempfile.mkdtemp(prefix="ns_images_"))
os.environ.setdefault("DEPARTMENT_API_KEYS", "SANITATION=san-key,ROADS=roads-key,TRIAGE=tri-key")
os.environ["GROQ_API_KEY"] = ""  # tests never call the real API
os.environ["SEED_DEMO_STAFF"] = "true"
os.environ["DEMO_STAFF_PASSWORD"] = "test-pass-123"
os.environ["GOOGLE_CLIENT_ID"] = "test-web-client.apps.googleusercontent.com"  # tokens are faked in tests

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402


@pytest.fixture(scope="session")
def app_client():
    """One fresh, fully migrated database for the whole test run."""
    import time
    from app.db import engine
    from app.main import app
    for _ in range(30):  # the test database may still be starting on a busy machine
        try:
            with engine.connect():
                break
        except Exception:
            time.sleep(1)
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    with TestClient(app) as cl:
        yield cl


def _fake_google(credential: str) -> dict:
    """Stands in for Google's token check. Tokens are made by helpers.google_token()."""
    parts = (credential or "").split("|")
    if len(parts) != 4 or parts[0] != "test-google":
        raise ValueError("not a Google token")
    return {"sub": parts[1], "email": parts[2], "email_verified": parts[3] == "1",
            "iss": "https://accounts.google.com", "aud": os.environ["GOOGLE_CLIENT_ID"]}


@pytest.fixture(scope="session", autouse=True)
def fake_google():
    """Tests never call Google. Yields the real checker for the one test that uses it."""
    from app import auth
    real = auth.verify_google_token
    auth.verify_google_token = _fake_google
    yield real
    auth.verify_google_token = real
