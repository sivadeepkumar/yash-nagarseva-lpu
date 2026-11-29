"""All settings come from environment variables (see .env.example)."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://nagarseva:nagarseva@localhost:5432/nagarseva"
    )
    images_dir: Path = Path(os.getenv("IMAGES_DIR", str(Path(__file__).resolve().parents[2] / "images")))
    frontend_dir: Path = Path(os.getenv("FRONTEND_DIR", str(Path(__file__).resolve().parents[2] / "frontend")))

    # AI (Groq, OpenAI-compatible API)
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    groq_base_url: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    groq_timeout_s: float = float(os.getenv("GROQ_TIMEOUT_S", "45"))

    # Business rules
    duplicate_radius_m: float = float(os.getenv("DUPLICATE_RADIUS_M", "100"))
    auto_assign_min_confidence: float = float(os.getenv("AUTO_ASSIGN_MIN_CONFIDENCE", "0.70"))
    reused_photo_max_hamming: int = int(os.getenv("REUSED_PHOTO_MAX_HAMMING", "6"))
    # An honest "after" photo from the same spot looks similar to the "before" photo, so only
    # near-identical copies are refused; similar ones are flagged for the admin.
    after_photo_max_hamming: int = int(os.getenv("AFTER_PHOTO_MAX_HAMMING", "2"))
    max_images: int = int(os.getenv("MAX_IMAGES", "3"))
    max_image_mb: float = float(os.getenv("MAX_IMAGE_MB", "8"))

    # Phase 1 (demo mode)
    otp_demo_mode: bool = _bool("OTP_DEMO_MODE", True)
    otp_ttl_s: int = int(os.getenv("OTP_TTL_S", "300"))
    otp_max_attempts: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
    otp_max_per_hour: int = int(os.getenv("OTP_MAX_PER_HOUR", "5"))
    session_ttl_h: int = int(os.getenv("SESSION_TTL_H", "24"))
    # Secret used to hash OTPs and Aadhaar numbers. MUST be changed in production.
    app_secret: str = os.getenv("APP_SECRET", "change-me-in-production")

    # Photo storage: "s3" (MinIO or any S3-compatible server) or "local" (images/ folder)
    storage_backend: str = os.getenv("STORAGE_BACKEND", "local").strip().lower()
    s3_endpoint: str = os.getenv("S3_ENDPOINT", "minio:9000")
    s3_access_key: str = os.getenv("S3_ACCESS_KEY", "")
    s3_secret_key: str = os.getenv("S3_SECRET_KEY", "")
    s3_bucket: str = os.getenv("S3_BUCKET", "grievance-images")
    s3_secure: bool = _bool("S3_SECURE", False)
    s3_region: str = os.getenv("S3_REGION", "us-east-1")

    # Phase 3: staff accounts, SLA, reopen window
    staff_session_ttl_h: int = int(os.getenv("STAFF_SESSION_TTL_H", "12"))
    staff_cookie_secure: bool = _bool("STAFF_COOKIE_SECURE", False)  # true behind HTTPS
    staff_max_failed_logins: int = int(os.getenv("STAFF_MAX_FAILED_LOGINS", "5"))
    staff_lock_minutes: int = int(os.getenv("STAFF_LOCK_MINUTES", "15"))
    seed_demo_staff: bool = _bool("SEED_DEMO_STAFF", False)
    demo_staff_password: str = os.getenv("DEMO_STAFF_PASSWORD", "")
    sla_hours_raw: str = os.getenv("SLA_HOURS", "CRITICAL=24,HIGH=48,MEDIUM=72,LOW=168")
    sla_hours: dict = field(default_factory=dict)
    reopen_window_days: int = int(os.getenv("REOPEN_WINDOW_DAYS", "7"))

    # Mobile app
    push_enabled: bool = _bool("PUSH_ENABLED", False)
    fcm_project_id: str = os.getenv("FCM_PROJECT_ID", "")
    fcm_service_account_file: str = os.getenv("FCM_SERVICE_ACCOUNT_FILE", "/app/secrets/firebase-service-account.json")
    cors_origins: str = os.getenv("CORS_ORIGINS", "")  # only for previewing the app in a browser; phones don't need it
    max_capture_gps_age_s: int = int(os.getenv("MAX_CAPTURE_GPS_AGE_S", "120"))

    # Google sign-in for citizens: the OAuth "Web application" Client ID from Google Cloud Console.
    # Empty = the "Continue with Google" button is hidden and /api/auth/google is off.
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()

    # Department API keys for integrations: "SANITATION=key1,ROADS=key2"
    department_keys_raw: str = os.getenv("DEPARTMENT_API_KEYS", "")
    department_keys: dict = field(default_factory=dict)

    def __post_init__(self):
        object.__setattr__(self, "department_keys",
                           {k.upper(): v for k, v in _pairs(self.department_keys_raw).items()})
        sla = {"CRITICAL": 24, "HIGH": 48, "MEDIUM": 72, "LOW": 168}
        sla.update({k.upper(): int(v) for k, v in _pairs(self.sla_hours_raw).items()})
        object.__setattr__(self, "sla_hours", sla)


def _pairs(raw: str) -> dict:
    out = {}
    for pair in filter(None, (p.strip() for p in (raw or "").split(","))):
        if "=" in pair:
            k, v = pair.split("=", 1)
            out[k.strip()] = v.strip()
    return out


settings = Settings()
