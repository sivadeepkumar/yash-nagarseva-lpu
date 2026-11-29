# CLAUDE.md: NagarSeva project brief

You are continuing an existing, working project. Read this whole file before changing anything.

## 1. What this project is

**NagarSeva** is an AI-assisted citizen grievance platform (problem statement DG-01, Digital Governance).
Citizens report civic problems (potholes, garbage, drains, streetlights, water). AI identifies the problem
and the right department, builds structured metadata, removes duplicates, and sends each complaint to
**exactly one** department.

The work is split into 3 phases:

| Phase | Meaning | Status |
|---|---|---|
| 1 | Citizen sign-in: **Google** (real) or mobile OTP + Aadhaar number with consent (demo mode) | DONE |
| 2 | Complaint (3 fields) → AI analysis → metadata JSON → duplicate check → route to one department inbox | DONE |
| 3 | Department admin reviews (genuine or not), assigns, resolves with "after" photo, updates status; triage desk; transfers; citizen timeline + reopen | DONE |
| + | Central monitoring dashboard for senior officials (`/central`) | DONE |

## 2. Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (typed `Mapped[...]` models), psycopg 3, GeoAlchemy2
- **Database:** PostgreSQL 16 + PostGIS 3.4 (geography points, `ST_DWithin` for duplicates, `ST_Covers` for wards)
- **AI:** Groq API (OpenAI-compatible) via `httpx`, model from `GROQ_MODEL` (default `qwen/qwen3.8-27b`), JSON mode,
  `reasoning_effort: "none"`. Keyword fallback when no key or on error.
- **Images:** private object storage via `app/storage.py`. Docker uses **MinIO** (`cgr.dev/chainguard/minio`, official
  MinIO images are no longer published) with its data folder bind-mounted at `./images`. URI format
  `s3://grievance-images/YYYY/MM/IMG-XXXXXXXXXX.jpg` (re-encoded JPEG, EXIF stripped). `STORAGE_BACKEND=local` keeps the
  old `images/YYYY/MM/...` files. Never served publicly; only through endpoints that check who is asking.
- **Migrations:** Alembic (`backend/migrations`), run automatically by `init_db()` on start-up.
  `0001_baseline` = schema before Phase 3, `0002_phase3`, `0003_mobile`, `0004_google_signin`. A test checks models == migrations.
- **Citizen Google sign-in** (2026-11-29, user's decision): Google Identity Services button on `/verify` (script
  loaded only when `GOOGLE_CLIENT_ID` is set), `google_sign_in` 7.x in the app (`serverClientId` = same web Client ID,
  read from `GET /api/auth/config`). Server checks the ID token with `google-auth` (`auth.verify_google_token`), stores
  `google_sub` + masked email only. No client secret, no redirect flow.
- **Staff auth:** argon2 password hashes, httpOnly SameSite=Strict cookie `ns_staff` (only its SHA-256 is stored),
  writes need header `X-Requested-With: nagarseva`. Lockout after 5 wrong passwords (15 min).
- **Frontend (app pages):** plain HTML + CSS + vanilla JS in `frontend/`, served by FastAPI. No build step.
  Leaflet 1.9.4 is vendored in `frontend/assets/leaflet/` (map tiles from OpenStreetMap).
- **Landing page (`/`), brand "CivicAI by NagarSeva":** React 19 + TypeScript + Vite + Tailwind CSS 4 + React Three Fiber
  (three.js, drei) + motion + Lenis + lucide-react, in `web/` (decided with the user 2026-11-29). `npm run build` writes to
  `frontend/landing/` (git-ignored); the Dockerfile's `web` stage builds it into the image. Dev: `cd web && npm run dev`
  (port 5173, proxies the API and app pages to :8000). The 3D city is procedural (`web/src/scene/CityScene.tsx`); no
  downloaded models. Landing copy must match real behaviour (`web/src/lib/content.ts` mirrors `departments.py`).
  If `frontend/landing/` is missing, `/` falls back to the verify page.
- **Run:** Docker Compose (`db` = postgis/postgis:16-3.4, `minio`, `api` = backend/Dockerfile target `app`). Port 8000.
  **Everything runs in Docker only, tests included** (user's requirement).

## 3. Folder map

```
nagarseva/
├── CLAUDE.md                     # this file
├── README.md                     # user-facing setup guide
├── docker-compose.yml            # db + minio + api
├── docker-compose.test.yml       # throwaway db + minio + tests
├── .env.example                  # copy to .env
├── images/                       # MinIO data folder (photos), bind-mounted
├── data/                         # put wards.geojson here (optional)
├── scripts/load_wards.py         # loads ward polygons into `wards` table
├── scripts/create_staff.py       # create / list / reset / deactivate staff accounts
├── backend/
│   ├── Dockerfile                # stages: base, test, app (default)
│   ├── requirements.txt, requirements-dev.txt, pytest.ini, alembic.ini
│   ├── migrations/versions/      # 0001_baseline, 0002_phase3
│   ├── app/
│   │   ├── main.py               # app + lifespan (storage, migrations, demo staff, hourly auto-close) + pages
│   │   ├── config.py             # Settings (frozen dataclass) from env vars
│   │   ├── db.py                 # engine, SessionLocal, Base, get_db, init_db (alembic upgrade head)
│   │   ├── models.py             # all tables (see section 5)
│   │   ├── auth.py               # Phase 1: citizen OTP, Aadhaar Verhoeff, demo vault, current_citizen
│   │   ├── staff_auth.py         # Phase 3: staff login/logout, current_staff, require(roles), seed_demo_staff
│   │   ├── storage.py            # put/get/delete/exists for s3:// (MinIO) and images/ (local) URIs
│   │   ├── image_utils.py        # process_and_save(): validate, store, sha256, phash, blur, brightness, EXIF
│   │   ├── ai.py                 # analyze(description, image_data_urls) -> dict; Groq + keyword fallback
│   │   ├── pipeline.py           # submit_complaint(): Phase 2; citizen_view()
│   │   ├── workflow.py           # ALLOWED transitions, ACTION_FROM, STATUS_TEXT, SLA deadline, reopen window
│   │   ├── casework.py           # Phase 3: permissions, every action, list/kpis/detail views, central summary
│   │   ├── notify.py             # send_sms(): demo = log line with masked mobile
│   │   ├── departments.py        # CATEGORIES -> department, DEPARTMENTS, SEVERITIES, OPEN_STATUSES, ROLES
│   │   ├── schema/complaint_metadata.schema.json
│   │   └── routers/
│   │       ├── citizen.py        # /api/auth/*, /api/me, /api/complaints..., reopen
│   │       ├── staff.py          # /api/staff/... (cookie auth)
│   │       └── departments.py    # /api/departments/{CODE}/... guarded by X-Department-Key (integrations)
│   └── tests/
│       ├── conftest.py           # env vars BEFORE app import; session fixture wipes + migrates the test DB
│       ├── helpers.py            # Citizen, staff(), act(), resolve(), new_spot() ...
│       ├── test_flow.py, test_ai.py, test_phase3.py
└── frontend/
    ├── verify.html, report.html, track.html         # citizen (verify was index.html, now at /verify)
    ├── landing/                                     # build output of web/ (git-ignored)
    ├── staff-login.html, admin.html, central.html   # staff
    └── assets/{style.css, app.js (citizen), staff.js, admin.js, leaflet/}
```

## 4. How to run (Docker only)

```bash
cp .env.example .env          # set GROQ_API_KEY, APP_SECRET, S3_SECRET_KEY, DEMO_STAFF_PASSWORD
docker compose up -d --build  # http://localhost:8000 , staff at /staff , API docs at /docs
```

**Tests** run in their own throwaway stack (empty PostGIS + MinIO). The suite WIPES its database, so never point
it at the real one.

```bash
docker compose -f docker-compose.test.yml run --rm tests      # mounts ./backend, no rebuild needed
docker compose -f docker-compose.test.yml down -v
```

All backend tests pass (38). Mobile: `cd mobile && ./flutter.sh test` (9). **Keep them passing and add tests for every new feature.** Frontend files are copied into the
`api` image, so run `docker compose up -d --build api` after changing them.

Make a test Aadhaar number:
`docker compose exec api python -c "from app.auth import verhoeff_check_digit as v; b='73914856201'; print(b+v(b))"`.

## 5. Data model (current)

| Table | Purpose / key columns |
|---|---|
| `citizens` | citizen_ref (CIT-00001), mobile, mobile_masked (both NULL for Google-only citizens), mobile_otp_verified, aadhaar_verified, aadhaar_vault_token, sign_in_method (`mobile`/`google`), google_sub (unique), email_masked, google_verified |
| `aadhaar_vault` | DEMO vault: token + HMAC of Aadhaar (never the number). Enforces one Aadhaar ↔ one mobile |
| `otp_challenges` | mobile, otp_hash (HMAC), expires_at, attempts, used |
| `sessions` | bearer token → citizen_id, expires_at |
| `complaints` | complaint_id (GRV-YYYY-MM-NNNNNN from `complaint_seq`), citizen_id, description, category, **department (current owner)**, severity, confidence, latitude, longitude, location (geography POINT), ward, status, routing_status, is_duplicate, master_complaint_id, reporter_count, **metadata (JSONB, attribute name `meta`)**, created_at, updated_at |
| `complaint_images` | image_id, complaint_pk, path ("images/2026/11/IMG-x.jpg"), sha256, phash, width, height, captured_at, exif_lat, exif_lng |
| `status_history` | complaint_pk, status, note, actor, at (the audit trail) |
| `notifications` | department, complaint_id, type, created_at, read_at (department inbox / outbox) |
| `wards` | ward_code, name, geom (geography MULTIPOLYGON) |
| `staff_users` | username, password_hash (argon2), display_name, role, department (null for CENTRAL, TRIAGE for triage), active, failed_logins, locked_until |
| `staff_sessions` | token_hash (sha256 of cookie) → staff_id, expires_at |
| `transfer_requests` | complaint_pk, from/to_department, reason, status PENDING/APPROVED/DENIED (max one PENDING per complaint, partial unique index), requested_by, decided_by |

Phase 3 columns: `complaints.version` (optimistic lock), `assigned_to` (staff FK), `routed_at`, `sla_deadline`,
`resolved_at`, `reopen_count`; `complaint_images.kind` (`citizen` | `after`), `uploaded_by`;
`status_history.citizen_note` (shown to the citizen; `note` is internal).

Schema changes go through **Alembic**: change `models.py`, add a migration in `backend/migrations/versions/`,
and keep `test_models_match_migrations` passing.

### Metadata JSON (stored in `complaints.metadata`, validated by the schema)
Top-level keys: `complaint_id, created_at, citizen, complaint, classification, location, images, ai_flags, duplicate, routing, status, review`.
- `classification.department` = AI-recommended department. `routing.department` / `complaints.department` = actual owner.
- `review` is `null` until Phase 3 fills it: `{reviewed_by, reviewed_at, verdict: GENUINE|NOT_GENUINE|DUPLICATE, reason, assigned_worker,
  assigned_at, started_at, after_image_id, after_image_uri, resolution_note, resolved_at, resolved_by, after_photo_notes,
  reopened_at, reopen_reason, reopen_count}`; for a linked duplicate it copies the master's outcome + `follows_master`.
  It is reset to `null` when a transfer is approved. Citizens get a filtered copy (no staff usernames, no storage paths).
- `routing.category` = current category (triage may correct it); `routing.transfer`, `routing.assigned_by` record re-routing.
- `sla = {hours, started_at, deadline}`.
- Always change metadata through `casework.refresh_meta()` (rebuilds the column-mirrored parts and validates).
- If you add fields, update `schema/complaint_metadata.schema.json` in the same change.
- **JSONB gotcha:** SQLAlchemy does not detect in-place mutation of `c.meta`. Always build a new dict and reassign (`m = dict(c.meta); ...; c.meta = m`).

### Status values
`REGISTERED, UNDER_REVIEW, ASSIGNED, IN_PROGRESS, RESOLVED, REJECTED, REOPENED, CLOSED`.
`OPEN_STATUSES` (can absorb duplicates) = REGISTERED, UNDER_REVIEW, ASSIGNED, IN_PROGRESS, REOPENED.

### Routing statuses
`AUTO_ASSIGNED` (to department), `NEEDS_TRIAGE` (department = TRIAGE), `LINKED_DUPLICATE` (no alert, master reporter_count +1),
`MANUALLY_ASSIGNED` (triage officer chose the category → department), `TRANSFERRED` (approved transfer).

### Workflow (Phase 3)
Allowed transitions live only in `app/workflow.py` (`ALLOWED`, `ACTION_FROM`); anything else → 409.
Actions live only in `app/casework.py` and each one: locks the row, checks the client's `version` (409 if stale),
checks visibility (404) and permission (403), checks the transition, writes `status_history` (actor = username),
refreshes + validates metadata, bumps `version`, and copies status/department/outcome to linked duplicates.
Roles: DEPT_ADMIN (own department), FIELD_WORKER (only complaints assigned to them), TRIAGE_OFFICER (department TRIAGE +
complaints with a pending transfer), CENTRAL_ADMIN (read all; only acts on transfers).

## 6. Business rules: do not break these

1. **Only signed-in citizens** can file complaints: either mobile OTP + Aadhaar verified (returning users log in with OTP
   only), **or** a Google account with a verified email (`auth.is_verified`). Changed by the user on 2026-11-29:
   Google alone is enough, no Aadhaar needed. Staff see which one ("Verified ✓ (OTP + Aadhaar)" vs "Google account ✓").
2. **Aadhaar number is never stored or logged** anywhere except as an HMAC in `aadhaar_vault`. Admins only ever see "Verified ✓". Never return `aadhaar_vault_token` to citizens (see `citizen_view`).
   For Google citizens store only `google_sub` and `email_masked`, never the full email or tokens; never return `google_sub`.
3. **AI suggests, rules decide, humans confirm.** AI never rejects a complaint. Low confidence (< `AUTO_ASSIGN_MIN_CONFIDENCE`, default 0.70), unclear category, photo/text mismatch, legitimacy RED, or AI unavailable → `NEEDS_TRIAGE`.
4. **Duplicate rule:** same category AND within `DUPLICATE_RADIUS_M` (100 m) AND original in OPEN_STATUSES. Duplicates link to the master, send **no** new department alert, increase `reporter_count` (severity bumps at 3 and 6).
5. **One owner department per complaint, always.** Only the owner's inbox is notified. A department can only read its own complaints (enforced server-side, never only in the UI).
6. **Photos are private.** Never mount `images/` as public static files. Serve only via authenticated endpoints that check ownership.
7. **Metadata JSON is validated against the schema on every write.**
8. Department routing comes only from `departments.py`. Don't hard-code department names elsewhere (the frontend has a label map in `assets/app.js`; keep it in sync).

## 7. Existing API

Citizen (Bearer token from `/api/auth/verify`):
- `POST /api/auth/request-otp {mobile}` → `{sent, mobile_masked, needs_aadhaar, demo_otp?}`
- `POST /api/auth/verify {mobile, otp, aadhaar?, consent}` → `{token, citizen_ref, sign_in_method, mobile_masked, email_masked, contact_masked, verified}`
- `GET /api/auth/config` → `{google_client_id (null = Google off), otp_demo_mode}`
- `POST /api/auth/google {credential}` (Google ID token) → same as verify; 401 bad/unverified token, 404 when Google is off
- `GET /api/me` (same fields as verify, without token)
- `POST /api/complaints` (multipart: description, latitude, longitude, accuracy_m?, landmark?, photos[1..3]) → metadata (citizen view)
- `GET /api/complaints`, `GET /api/complaints/{id}` → citizen view + `timeline, rejection_reason, resolution_note, after_images, can_reopen, reopen_until, sla_deadline`
- `POST /api/complaints/{id}/reopen {reason}` (on a duplicate it reopens the master)
- `GET /api/complaints/{id}/images/{image_id}` (own photos, plus the master's after photo for duplicate reporters)

Staff (cookie from `POST /api/staff/login {username,password}`; writes need `X-Requested-With: nagarseva`):
- `POST /api/staff/logout`, `GET /api/staff/me`, `GET /api/staff/meta` (departments, categories, SLA)
- `GET /api/staff/kpis`, `GET /api/staff/complaints?tab=new|review|assigned|in_progress|overdue|resolved|rejected|duplicates|open|all`
- `GET /api/staff/complaints/{id}` (detail + `allowed_actions`, `workers`, `nearby_open`, history; marks this desk's alerts read)
- `GET /api/staff/complaints/{id}/images/{image_id}`
- `POST /api/staff/complaints/{id}/genuine {version, worker?, note?}` · `/assign {version, worker}` · `/reject {version, reason}`
  · `/start {version}` · `/resolve` (multipart: version, note, photo) · `/transfer-request {version, to_department, reason}`
  · `/triage-assign {version, category, note?}` · `/link-duplicate {version, master_complaint_id}`
- `GET /api/staff/transfers?status=PENDING`, `POST /api/staff/transfers/{id}/approve|deny {note?}` (triage, central)
- `GET /api/staff/notifications` (DEPT_ADMIN, TRIAGE_OFFICER), `GET /api/staff/central/summary` (CENTRAL_ADMIN)

Integrations (header `X-Department-Key`, keys from `DEPARTMENT_API_KEYS`): unchanged, `GET /api/departments`,
`/api/departments/{CODE}/notifications`, `/complaints`, `/complaints/{id}/images/{image_id}`.

Pages: `/` (landing), `/verify`, `/report`, `/track`, `/staff`, `/admin`, `/central`. Health: `GET /api/health`.

## 8. Settings (.env)

`GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL, GROQ_TIMEOUT_S, APP_SECRET, DB_PASSWORD, DATABASE_URL, IMAGES_DIR, FRONTEND_DIR,
OTP_DEMO_MODE, OTP_TTL_S, OTP_MAX_ATTEMPTS, OTP_MAX_PER_HOUR, SESSION_TTL_H, DUPLICATE_RADIUS_M,
AUTO_ASSIGN_MIN_CONFIDENCE, REUSED_PHOTO_MAX_HAMMING, AFTER_PHOTO_MAX_HAMMING, MAX_IMAGES, MAX_IMAGE_MB, DEPARTMENT_API_KEYS,
STORAGE_BACKEND, S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY, S3_BUCKET, S3_SECURE, S3_REGION, STAFF_SESSION_TTL_H,
STAFF_COOKIE_SECURE, STAFF_MAX_FAILED_LOGINS, STAFF_LOCK_MINUTES, SEED_DEMO_STAFF, DEMO_STAFF_PASSWORD, SLA_HOURS, REOPEN_WINDOW_DAYS,
GOOGLE_CLIENT_ID` (OAuth "Web application" client from the Google Cloud project behind Firebase `nagarseva-5952b`; setup in README 6b).
docker-compose sets `DATABASE_URL`, `STORAGE_BACKEND=s3`, `S3_ENDPOINT=minio:9000` for the api.
`settings` is created at import time, so tests must set env vars in `conftest.py` before importing the app.

## 9. Design and UI style

**Landing page (CivicAI, `web/`)** and the app pages use the "Morning Ward" palette from the logo, defined in `web/src/index.css` (`@theme`):
paper `#F4F6F1`, chalk `#FBFCFA`, ink `#0B1733`, slate `#4A5670`, cobalt `#1B4DDB`, sky `#4DA8F0`, teal `#0E9F87`,
leaf `#5DB33A`, ember `#F2683A`. Status story: ember = Reported, cobalt = In progress, leaf = Resolved. Type: Sora
(variable) + Instrument Serif italic for accent words. Logo files in `web/public/brand/`.

**App pages (`frontend/`)** use the same palette and fonts (restyled 2026-11-29). `frontend/assets/style.css` defines the
tokens; the old variable names (`--forest`, `--terra`, `--line`, `--paper`, ...) are kept as aliases so inline styles in
pages and scripts follow the new palette. Fonts are self-hosted in `frontend/assets/fonts/` (OFL licences included), the
logo in `frontend/assets/brand/`. Every page uses the same header (`<a class="brand">` with the logo mark; staff pages
add `<span class="tag">Staff</span>` and link to `/staff`). Keep the existing class names (`card, step-label, num, btn,
alert, badge, sev, chip, status, kpi, tabs, panel, timeline, result-grid, pre.json`): the JS builds markup with them.
Step numbers (`.num`, `.num.m`, `.num.s`) are small "galaxy" orbs in Instrument Serif italic. The report page's photo
step has a live in-browser camera (`getUserMedia`, no API or key; needs https or localhost, otherwise it falls back to
the phone's camera app via `capture="environment"`) and a gallery picker; it sends `capture_info` with `source`
camera|gallery, and a device position only if the citizen used "Use my location".
Headings: `.eyebrow` above `h1`, `<em>` inside `h1` for the serif accent word, `.sec-title` for card headings.
Severity and status always show their text, never colour alone. Charts (central dashboard) keep the colour-blind-checked
pair: on time `#2E6DB4`, overdue `#B2472A`. Simple plain-English copy for citizens.

## 10. Status and next steps

Phase 3 and the central dashboard are built and tested (see sections 5 and 7). Decisions made with the user (2026-11-28):
Groq vision model (not local Hugging Face models), MinIO for photos, in-app citizen updates (SMS only logged), Docker only.

Known limits / ideas (ask before starting):
- CSV export per department (not requested yet).
- Real SMS provider in `notify.send_sms()` and `auth.create_otp()` (then `OTP_DEMO_MODE=false`).
- Real UIDAI Aadhaar authentication in `auth.verify_aadhaar_with_uidai()`: needs government approval, licensed AUA/KUA,
  consent, voluntary use with a non-Aadhaar option, and a UIDAI-compliant Aadhaar Data Vault with HSM.
- Pin the MinIO image by digest for production; on Linux `chown -R 65532 images`.
- Move AI analysis to a background job queue if Groq latency becomes a problem.
- Replace the Python loop in `find_reused_photo()` with an indexed approach when photos exceed ~50k.
- Transfer approval keeps the old category; triage can re-categorise only complaints on the Triage Desk.

## 10b. Mobile app (Flutter, `mobile/`)

One app, two modes: **citizen** (sign in with Google or OTP + Aadhaar, report, my complaints, reopen) and **field worker** (token login, my jobs,
start, resolve with after photo, offline queue). Admin/triage/central stay on the web. Decisions (2026-11-28):
internal testing only (APK + TestFlight later), app id `com.nagarseva.app`, languages en/hi/te, push built but OFF
now ON (Firebase project `nagarseva-5952b` on the owner's personal Gmail; app config in git-ignored `mobile/push.json`, server key in git-ignored `secrets/firebase-service-account.json`), server address set at build (`--dart-define=API_BASE=...`) and editable
in the app. Flutter runs in Docker via `mobile/flutter.sh` (image `ghcr.io/cirruslabs/flutter:stable`); iOS builds
need Xcode on the Mac (not installed yet).

Backend support added for the app:
- `POST /api/staff/token-login` (FIELD_WORKER only) → bearer token; `current_staff` accepts `Authorization: Bearer`
  (no CSRF header needed for bearer). `POST /api/staff/logout` accepts bearer too. `POST /api/auth/logout` (citizen).
- `POST /api/devices` (citizen) and `POST /api/staff/devices` `{token, platform, lang, remove?}` → `device_tokens`
  table (migration `0003_mobile`). One token belongs to whoever logged in last.
- `notify.tell_citizen()` / `tell_worker()`: SMS log + FCM push queued on the session and sent **after commit**
  (`after_commit` listener, background thread). Push texts in en/hi/te in `notify.TEXTS`. Off unless
  `PUSH_ENABLED=true`, `FCM_PROJECT_ID` set and `secrets/firebase-service-account.json` exists (mounted read-only).
- `capture_info` form field (JSON list, one per photo: source camera|gallery, latitude, longitude, accuracy_m,
  taken_at) on `POST /api/complaints` and `/resolve`. Stored as `images[].app_capture` /
  `review.after_photo_capture`, used for the photo-distance check when EXIF GPS is missing. App-reported, never proof.
- `CORS_ORIGINS` (optional, only to preview the app in a browser).

Signing: APKs use a fixed git-ignored key (`mobile/android/key.properties` + `android/app/nagarseva-internal.jks`,
created 2026-11-29, SHA-1 in `mobile/README.md`). Google sign-in on Android depends on that SHA-1 being added to the
Firebase Android app. Without the files Gradle falls back to a throwaway debug key. Never commit them.
Web Google button only works on `http://localhost` or `https://` origins (Google's rule); the app works on any address.

Offline rule: the app queues `start` / `resolve`, re-reads the job before sending, retries once on a pure version
bump, and shows any other refusal to the worker ("Not sent"). Never weaken the server's checks for the app.

## 11. Working rules for Claude Code

- Ask before: adding a new framework or build step, changing business rules in section 6, deleting data, or changing the Groq model.
- Small, reviewable commits with clear messages. Run the tests before saying something is done.
- Never commit `.env` or anything under `images/` except `.gitkeep`.
- Never print OTPs, tokens, Aadhaar numbers or API keys in logs (the demo OTP in the API response is allowed only when `OTP_DEMO_MODE=true`).
- Keep copy simple: the users are citizens and municipal staff, not engineers.
