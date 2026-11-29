import asyncio
import logging
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import SessionLocal, init_db
from .routers import citizen, departments, staff
from .notify import push_ready
from .storage import init_storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("nagarseva")


async def _auto_close_loop():
    """Every hour: close RESOLVED complaints whose reopen window has passed."""
    from .casework import auto_close
    while True:
        try:
            with SessionLocal() as db:
                n = await asyncio.to_thread(auto_close, db)
                if n:
                    log.info("auto-closed %d complaints", n)
        except Exception as e:  # never kill the app over this
            log.error("auto-close failed: %s", e)
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_storage()
    init_db()
    from .staff_auth import seed_demo_staff
    with SessionLocal() as db:
        seed_demo_staff(db)
    if not settings.groq_api_key:
        log.warning("GROQ_API_KEY is empty: keyword fallback will be used.")
    task = asyncio.create_task(_auto_close_loop())
    yield
    task.cancel()


app = FastAPI(title="NagarSeva - AI Citizen Grievance Platform", version="0.2.0", lifespan=lifespan)


if settings.cors_origins:  # only needed to preview the mobile app in a browser; phones don't use CORS
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                       allow_methods=["*"], allow_headers=["*"], allow_credentials=False)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    # OpenStreetMap tiles need a Referer header, so send the origin (not the full URL) to other sites.
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return resp


@app.get("/api/health")
def health():
    return {"ok": True, "ai": "groq" if settings.groq_api_key else "keyword_fallback",
            "model": settings.groq_model, "google_sign_in": bool(settings.google_client_id),
            "storage": settings.storage_backend, "push": push_ready()}


app.include_router(citizen.router)
app.include_router(departments.router)
app.include_router(staff.router)

# Static pages. Note: photos are NOT served as static files; only through checked API endpoints.
app.mount("/assets", StaticFiles(directory=settings.frontend_dir / "assets"), name="assets")

mimetypes.add_type("image/webp", ".webp")  # missing from the slim image

# The landing page is a separate React build (web/ -> frontend/landing). If it has not been built,
# "/" falls back to the verify page so the citizen portal always works.
LANDING_DIR = settings.frontend_dir / "landing"
if (LANDING_DIR / "assets").is_dir():
    app.mount("/landing/assets", StaticFiles(directory=LANDING_DIR / "assets"), name="landing-assets")
if (LANDING_DIR / "brand").is_dir():
    app.mount("/landing/brand", StaticFiles(directory=LANDING_DIR / "brand"), name="landing-brand")

PAGES = {"/": "landing/index.html", "/verify": "verify.html", "/report": "report.html", "/track": "track.html",
         "/staff": "staff-login.html", "/admin": "admin.html", "/central": "central.html"}


def _page(name: str):
    def handler():
        path = settings.frontend_dir / name
        if not path.is_file():
            path = settings.frontend_dir / "verify.html"
        return FileResponse(path, headers={"Cache-Control": "no-cache"})
    return handler


for _path, _file in PAGES.items():
    app.add_api_route(_path, _page(_file), methods=["GET"], include_in_schema=False)
