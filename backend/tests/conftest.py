# Test environment: set before the app's settings are imported.
# The test suite WIPES the database in DATABASE_URL. Run it only through docker-compose.test.yml.
import os
import tempfile

os.environ.setdefault("IMAGES_DIR", tempfile.mkdtemp(prefix="ns_images_"))
os.environ.setdefault("DEPARTMENT_API_KEYS", "SANITATION=san-key,ROADS=roads-key,TRIAGE=tri-key")
os.environ["GROQ_API_KEY"] = ""  # tests never call the real API
os.environ["OTP_DEMO_MODE"] = "true"
os.environ["OTP_MAX_PER_HOUR"] = "100"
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
