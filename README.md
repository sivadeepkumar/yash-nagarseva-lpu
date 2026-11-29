# NagarSeva: AI-Assisted Citizen Grievance Platform (DG-01)

A citizen reports a civic problem with **3 fields** (description, photo, location).
AI reads the photo and the text, the system builds a **structured metadata JSON**, checks for
**duplicates within 100 m**, and sends the complaint to **exactly one department**. The department
checks it is genuine, assigns a field worker, and closes it with an **"after" photo**. The citizen
sees every step and can **reopen** it within 7 days.

**Project brief (Civic_AI-by-NagarSeva):**

> Develop a practical AI-powered citizen grievance platform that analyzes text, images, and location to detect civic issues, verify complaints, prevent duplicates, prioritize cases, and assign them to the correct government departments. Include technical architecture, Hugging Face models, datasets, security, workflows, competitor research, and implem

| Phase | What happens | Status |
|---|---|---|
| 1. Sign in citizen | **Continue with Google**, then Aadhaar number with consent (first time only). No phone number | ✅ Google: real. Aadhaar: demo mode (format + checksum) |
| 2. AI + metadata | Groq vision model reads photo + text → category, department, severity, photo checks → JSON saved in PostgreSQL, photo saved in MinIO | ✅ |
| 2. Duplicates | Same category **and** within 100 m **and** original still open → linked, no new alert | ✅ |
| 3. Department portal | Review → genuine / not genuine → assign worker → start → resolve with after photo | ✅ |
| 3. Triage desk | Officer sends unclear complaints to the right department; approves transfers | ✅ |
| 3. Citizen updates | Timeline, rejection reason, after photo, reopen within 7 days | ✅ (in the app and by push; no SMS) |
| + Central dashboard | Totals, open vs overdue per department, hotspot map, reopen rate, average fix time | ✅ |
| + Mobile app (Flutter) | Citizens report + track; field workers do their jobs, offline too; English/Hindi/Telugu | ✅ Android test APK; iOS needs Xcode |

Everything runs in **Docker** (app, database, photo storage, and the tests).

---

## Mobile app

The Flutter app (Android + iOS) is in [`mobile/`](mobile/README.md): one app for **citizens** (verify, report,
track, reopen) and **field workers** (my jobs, start work, resolve with an after photo, works offline).
It is built in Docker:

```bash
cd mobile
./flutter.sh test
./flutter.sh build apk --release --dart-define=API_BASE=http://<this computer's Wi-Fi IP>:8000
```

Push notifications are built in but switched off until a Firebase project is set up (see `mobile/README.md`).

## 1. Quick start (one command)

**You need:** Docker Desktop (or Docker Engine + Compose v2). A Groq API key (https://console.groq.com/keys) for the AI.

```bash
./start_project.sh          # first run creates .env with random secrets and asks for the Groq key
```

It builds and starts the database, photo storage and app, waits until they are ready, and prints every link.

| Command | What it does |
|---|---|
| `./start_project.sh` | Start everything |
| `./start_project.sh --apk` | Start, then build the Android app for phones on this Wi-Fi → `releases/NagarSeva.apk` |
| `./start_project.sh --test` | Run backend + mobile tests |
| `./start_project.sh --logs` | Follow the app logs |
| `./start_project.sh --stop` | Stop (data is kept) |

`releases/NagarSeva.apk` is a ready-made Android test build. It points at `http://192.168.29.2:8000`;
change the address in the app (**Settings → Server address**) or rebuild with `--apk`.

| Page | Address | Who |
|---|---|---|
| Citizen portal | http://localhost:8000 | Public (verify → report → my complaints) |
| Staff login | http://localhost:8000/staff | Department admins, field workers, triage desk, central admin |
| Central dashboard | http://localhost:8000/central | Central admin |
| API docs | http://localhost:8000/docs | Developers |
| MinIO console | http://127.0.0.1:9001 | Server admin only (log in with `S3_ACCESS_KEY` / `S3_SECRET_KEY`) |

Useful commands:

```bash
docker compose logs -f api        # watch the app
docker compose down               # stop (data is kept)
docker compose down -v            # stop and DELETE the database (photos in ./images stay)
```

- No Groq key? The app still works with a keyword classifier, and every complaint goes to the Triage Desk.
- Phone camera and GPS need **HTTPS** on real devices. Put the app behind a reverse proxy with a certificate
  (Caddy, Nginx, Cloudflare Tunnel) and set `STAFF_COOKIE_SECURE=true`.

## 2. Demo accounts

With `SEED_DEMO_STAFF=true`, these accounts are created on start-up. They all use the password in
`DEMO_STAFF_PASSWORD` (in your `.env`).

| Username | Role | Sees |
|---|---|---|
| `roads.admin`, `sanitation.admin`, `drainage.admin`, `electrical.admin`, `water.admin` | Department admin | Every complaint of that department |
| `roads.worker1`, `roads.worker2`, … `water.worker2` | Field worker | Only jobs assigned to them |
| `triage.officer` | Triage desk | Complaints the AI was unsure about + transfer requests |
| `central.admin` | Central admin | Everything (read-only) + approves transfers |

For real use set `SEED_DEMO_STAFF=false` and create named accounts:

```bash
docker compose exec api python /app/scripts/create_staff.py ravi.k --name "Ravi Kumar" --role DEPT_ADMIN --department ROADS
docker compose exec api python /app/scripts/create_staff.py --list
docker compose exec api python /app/scripts/create_staff.py --reset-password ravi.k
docker compose exec api python /app/scripts/create_staff.py --deactivate ravi.k
```

## 3. Try the whole flow

1. **Citizen, sign in:** open http://localhost:8000 → *Report a problem* → **Continue with Google** (needs
   `GOOGLE_CLIENT_ID`, see [Google sign-in](#6b-google-sign-in-required)). The first time, enter a 12-digit Aadhaar
   that passes the checksum and tick consent; after that Google alone is enough. To get a test number:
   `docker compose exec api python -c "from app.auth import verhoeff_check_digit as v; b='73914856201'; print(b+v(b))"`
2. **Citizen, report:** description + 1-3 photos + location → you get the complaint ID, the department and the metadata JSON.
3. **Department admin** (`roads.admin` etc.): open the complaint → photos, map, AI result, photo checks →
   **Mark genuine** and pick a worker, or **Reject** with a reason (the citizen sees it), or **Request transfer**.
4. **Field worker** (`roads.worker1`, works on a phone): **Start work on site** → **Mark resolved** with an after photo and a note.
5. **Citizen:** *My complaints* shows the timeline, the after photo and a **Reopen** box for 7 days.
6. **Triage desk** (`triage.officer`): complaints the AI was unsure about. Pick the right problem type → it goes to one department.
7. **Central admin** (`central.admin`): city overview, hotspots, transfers.

## 4. How it works

### Phase 2: from submission to one department

1. **Photo** → re-encoded JPEG (EXIF removed from the stored copy) saved privately in MinIO:
   `s3://grievance-images/YYYY/MM/IMG-xxxx.jpg`. SHA-256 and perceptual hash recorded.
2. **Photo checks (no AI):** blurry, too dark, screenshot-like, photo GPS vs pin distance, **reused photo**.
3. **AI** (Groq `qwen/qwen3.8-27b`, one call, JSON mode): category, confidence, severity, is it a civic problem,
   does the photo match the text, screenshot, language, one-line summary, danger signals.
4. **Ward:** PostGIS point-in-polygon (when ward boundaries are loaded).
5. **Duplicate:** same category, ≤ 100 m (`ST_DWithin`), original still open → linked, reporter count +1
   (severity rises at 3 and 6 reporters), **no new alert**. The duplicate follows the original's status.
6. **Routing:** confidence ≥ 0.70 + photo matches text + photo not RED → `AUTO_ASSIGNED`. Anything else → `NEEDS_TRIAGE`.
   AI never rejects a complaint.
7. **Metadata JSON** validated against `backend/app/schema/complaint_metadata.schema.json`, saved, and **one** department alert.

### Phase 3: statuses

```
REGISTERED ─► UNDER_REVIEW ─► ASSIGNED ─► IN_PROGRESS ─► RESOLVED ─► CLOSED (after 7 days)
    │              │             │                          │
    └─► REJECTED ◄─┴─────────────┘                          └─► REOPENED (citizen, within 7 days)
```

All allowed moves are in `backend/app/workflow.py`. Anything else is refused (HTTP 409).

### No department collision

- Every complaint has **one owner department**. Only that department's alerts list gets it.
- Every check is done on the **server**: an admin of department A gets "not found" for department B's complaints;
  a field worker only sees jobs assigned to them.
- Ownership changes only through the **triage desk** or an **approved transfer**. The new department gets exactly one alert.
- **Optimistic locking:** each action sends the version the user saw. If someone else changed it first, the action is
  refused ("updated by someone else, reload").
- Every action is written to the history with the staff username; the metadata `review` block records the verdict,
  worker, after photo and resolution.

### SLA

Fix-by time per severity (`SLA_HOURS`, default CRITICAL 24 h, HIGH 48 h, MEDIUM 72 h, LOW 7 days).
The clock starts when the complaint reaches its department (restarts on triage, transfer and reopen).
Overdue complaints show in red and in the *Overdue* tab.

### After photo checks

The after photo goes through the same checks as citizen photos. A copy of any existing photo is refused.
An honest after photo from the same spot looks like the before photo, so a *similar* photo is accepted but
flagged for the admin ("check the fix is visible").

## 5. Folder structure

```
nagarseva/
├── docker-compose.yml          # db (PostGIS) + minio (photos) + api
├── docker-compose.test.yml     # throwaway stack for the tests
├── .env.example                # all settings
├── images/                     # MinIO data folder: photos live here on the server (not public)
├── backend/
│   ├── Dockerfile              # targets: app (default) and test
│   ├── alembic.ini, migrations/# database migrations (run automatically on start-up)
│   ├── app/
│   │   ├── main.py             # FastAPI app, pages, start-up, hourly auto-close
│   │   ├── config.py           # settings from environment
│   │   ├── auth.py             # Phase 1: citizen Google sign-in + Aadhaar (demo check), sessions
│   │   ├── staff_auth.py       # Phase 3: staff login (cookie), roles, demo accounts
│   │   ├── storage.py          # private photo storage (MinIO / local folder)
│   │   ├── image_utils.py      # photo validation, hashes, blur/dark, EXIF time + GPS
│   │   ├── ai.py               # Groq vision call (+ keyword fallback)
│   │   ├── pipeline.py         # Phase 2 pipeline
│   │   ├── workflow.py         # Phase 3 status rules + SLA
│   │   ├── casework.py         # Phase 3 actions, permissions, views, central summary
│   │   ├── notify.py           # push notifications to citizens and workers
│   │   ├── departments.py      # problem → department rules table
│   │   ├── models.py           # database tables
│   │   ├── schema/complaint_metadata.schema.json
│   │   └── routers/            # citizen.py, staff.py, departments.py (integration API)
│   └── tests/                  # 31 end-to-end tests
├── frontend/                   # index, report, track (citizen) · staff-login, admin, central (staff)
├── mobile/                     # Flutter app (citizens + field workers), built with ./flutter.sh in Docker
├── secrets/                    # private server files (Firebase key for push); never commit
└── scripts/                    # create_staff.py, load_wards.py
```

## 6. Settings (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `GROQ_API_KEY` | empty | Groq key. Empty = keyword fallback + triage |
| `GROQ_MODEL` | `qwen/qwen3.8-27b` | Must accept images (the `openai/gpt-oss-*` models do not) |
| `APP_SECRET` | change me | Hashes Aadhaar numbers |
| `DB_PASSWORD` | `nagarseva` | Database password |
| `S3_ACCESS_KEY` / `S3_SECRET_KEY` | — | MinIO login (secret ≥ 8 characters) |
| `S3_BUCKET` | `grievance-images` | Photo bucket |
| `DUPLICATE_RADIUS_M` | `100` | Duplicate radius in metres |
| `AUTO_ASSIGN_MIN_CONFIDENCE` | `0.70` | Below this → Triage Desk |
| `SLA_HOURS` | `CRITICAL=24,HIGH=48,MEDIUM=72,LOW=168` | Hours to fix |
| `REOPEN_WINDOW_DAYS` | `7` | Citizen can reopen this long after a fix |
| `SEED_DEMO_STAFF` / `DEMO_STAFF_PASSWORD` | `false` / empty | Create the demo accounts |
| `STAFF_COOKIE_SECURE` | `false` | `true` when served over HTTPS |
| `MAX_IMAGES` / `MAX_IMAGE_MB` | `3` / `8` | Upload limits |
| `DEPARTMENT_API_KEYS` | demo keys | Integration API keys, `CODE=key,CODE=key` |
| `GOOGLE_CLIENT_ID` | empty | **Required.** Google sign-in for citizens (web + app). Empty = citizens cannot sign in |

## 6b. Google sign-in (required)

Citizens sign in only with their Google account, and the first time they also give their Aadhaar number with
consent (one Aadhaar = one Google account). There is no phone number or OTP. We check Google's signed ID token on
the server and keep only the account id and a masked email (like `ra***@gmail.com`); never the password or the full
email. Staff see **"Verified ✓ (Google + Aadhaar)"**. Citizens get updates in the app and by push (no SMS).

Already set up (2026-11-29) in the Google Cloud project behind Firebase `nagarseva-5952b`: consent screen *CivicAI
by NagarSeva* (External, **Testing**), web client "NagarSeva web + app sign-in", Android client "NagarSeva Android
app", SHA fingerprints in Firebase. **While the app is in Testing, only Google accounts listed under Audience →
Test users can sign in** (max 100). To let everyone in, add a home page + privacy policy on an `https://` address
under Branding, then press **Publish app**.

To set it up again in another project:

1. **Google Auth Platform → Branding** (OAuth consent screen): app name *CivicAI by NagarSeva*, your support email,
   audience *External*. While it is in *Testing*, add the Google accounts that may sign in under **Audience → Test
   users**, or press **Publish app** (sign-in only asks for name and email, so Google does not need to review it).
2. **Clients → Create client → Web application.** Authorized JavaScript origins: `http://localhost:8000` and
   `http://localhost` (plus your `https://` address when you have one). No redirect URIs are needed.
3. Copy the Client ID (`…apps.googleusercontent.com`) into `.env` as `GOOGLE_CLIENT_ID=…`, then
   `docker compose up -d --force-recreate api`.
4. **Android app:** in the Firebase console → Project settings → the Android app `com.nagarseva.app` → **Add
   fingerprint**, add the SHA-1 and SHA-256 of the app signing key (see `mobile/README.md`). The app reads the
   Client ID from the server, so the APK does not need rebuilding when it changes.

> Google allows its web button only on `http://localhost` or an `https://` address. On a Wi-Fi address such as
> `http://192.168.1.20:8000` citizens cannot sign in on the website; use the phone app (works on any address)
> or serve the site over `https://`.

## 7. Integration API (other systems)

Each department has its own key in `DEPARTMENT_API_KEYS`; a key opens only its own department.

```bash
curl -H "X-Department-Key: sanitation-demo-key" http://localhost:8000/api/departments/SANITATION/notifications
curl -H "X-Department-Key: sanitation-demo-key" http://localhost:8000/api/departments/SANITATION/complaints
```

## 8. Tests (in Docker)

```bash
docker compose -f docker-compose.test.yml run --rm tests
docker compose -f docker-compose.test.yml down -v
```

The test stack has its own empty database and MinIO; your real data is never touched.
The 38 tests cover Phase 1 and 2 (Google sign-in + Aadhaar once, one Aadhaar per Google account, forged tokens, no full email stored, phone sign-in gone, photo storage, AI fallback, auto-assign, 100 m duplicates,
reused photos, department keys) and Phase 3: staff login and lockout, department and field-worker isolation,
every allowed and blocked status change, optimistic lock, triage reassignment (exactly one alert), transfer
request → deny → approve, after photo required and checked, reopen window, duplicates following their original,
auto-close, SLA overdue, central summary, that the migrations match the models, and the mobile-app endpoints
(worker token login, device registration, app photo stamps, push sent only after a successful save).

## 9. Ward boundaries (optional)

```bash
docker compose cp data/wards.geojson api:/tmp/wards.geojson
docker compose exec api python /app/scripts/load_wards.py /tmp/wards.geojson --code-field ward_no --name-field ward_name
```

## 10. Before going live (not done in this demo)

- **Aadhaar:** real authentication needs approval under the Aadhaar Authentication for Good Governance Rules,
  a licensed AUA/KUA, voluntary use with consent (keep a non-Aadhaar option), and a UIDAI-compliant Aadhaar
  Data Vault with HSM. This demo stores only an HMAC of the number, never the number itself.
- **Google sign-in:** publish the consent screen (needs an `https://` home page and privacy policy) so any Google
  account can sign in, and add your `https://` address to the web client's JavaScript origins.
- **MinIO image:** official MinIO images are no longer published; this uses Chainguard's free build
  (`cgr.dev/chainguard/minio:latest`, latest tag only). Pin a digest or use a paid image for production.
  On Linux servers, make `./images` writable by the MinIO user: `sudo chown -R 65532 images`.
- **HTTPS**, backups of the database and `./images`, rate limiting at the proxy, strong secrets,
  `SEED_DEMO_STAFF=false`.
- The reused-photo check compares hashes in Python; fine for tens of thousands of photos, use an index beyond that.
