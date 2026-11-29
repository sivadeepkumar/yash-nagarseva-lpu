# Learn NagarSeva (CivicAI): a beginner's guide

This page explains the project in plain words, for someone seeing it for the first time
(for example, a first-year engineering student). For setup steps, see [README.md](README.md).

---

## 1. What is it, in one line?

A website and mobile app where **citizens report civic problems** (potholes, garbage, blocked drains, broken
streetlights, water problems). **AI reads the complaint**, works out which **department** should fix it, and sends it there.
Staff then check it, fix it, and upload an "after" photo.

---

## 2. The big picture

```
 Citizen (website or phone app)
        │  description + photo + location
        ▼
 Backend server (Python, FastAPI)  ──►  AI (Groq cloud)  "What is this problem? How serious?"
        │
        ├─► Database (PostgreSQL + PostGIS): complaints, users, history
        ├─► Photo storage (MinIO): the pictures, kept private
        └─► The right department's inbox
                 │
                 ▼
 Staff dashboard (website): check → assign worker → fix → upload "after" photo → resolved
```

---

## 3. Tech stack (what we used and why)

| Part | What we used | In simple words |
|---|---|---|
| **Backend** | **Python 3.12 + FastAPI** | The "brain" on the server. It receives requests, checks rules and saves data. |
| Database | **PostgreSQL 16 + PostGIS** | Stores everything in tables. PostGIS adds maps and distances, for example "is there another complaint within 100 m?" |
| Talking to the database | **SQLAlchemy** + **Alembic** | SQLAlchemy lets Python code work with tables. Alembic keeps a history of table changes (called migrations). |
| Photo storage | **MinIO** | A private "Google Drive" for photos, running on our own server. |
| **Frontend (app pages)** | **Plain HTML + CSS + JavaScript** | The citizen pages and staff pages. No framework, so they are easy to read. |
| Maps | **Leaflet** + OpenStreetMap | The map where you drop a pin for the problem's location. |
| **Landing page** (home page `/`) | **React + TypeScript + Vite + Tailwind CSS + Three.js** | The fancy home page with the 3D city. |
| **Mobile app** | **Flutter** (Dart language) | One code base that builds an Android app (iPhone later). |
| Login (citizens) | **Google Sign-In** + Aadhaar (once) | Citizens sign in with Google. The first time, they also enter their Aadhaar number. |
| Login (staff) | Username + password | Passwords are stored as **argon2 hashes**, never as plain text. |
| Phone notifications | **Firebase Cloud Messaging** | Sends a "your complaint was resolved" message to the phone. |
| Running it all | **Docker + Docker Compose** | Packs the database, photo store and server into containers, so it runs the same on every computer. |

---

## 4. The AI part

- **Which model?** `qwen/qwen3.8-27b` (a Qwen model that can look at images and read text).
- **From where?** We call it through **Groq**, a cloud service that runs AI models very fast. We send the description and
  photos over the internet to Groq's API and get back a JSON answer. Nothing runs on our own computer.
- **What does it return?** The problem category, which department, how serious (LOW / MEDIUM / HIGH / CRITICAL),
  how confident it is, and warning flags (for example "the photo does not match the text").
- **What if Groq is down or there is no key?** A simple **keyword fallback** guesses the category from words like
  "pothole" or "garbage", and the complaint goes to a human to check.
- **Golden rule:** *AI suggests, rules decide, humans confirm.* AI never rejects a complaint on its own.
  If it is unsure (confidence below 70%), the complaint goes to a human **Triage Desk**.

---

## 5. Features (everything, in simple terms)

### For citizens
- **Sign in with Google**, and enter Aadhaar **only the first time**. We never store the Aadhaar number, only a
  scrambled version (a hash) to stop one person from making many accounts.
- **Report a problem in 3 steps:** describe it (you can type or speak), add 1 to 3 photos (live camera or gallery),
  and mark the location (GPS or a pin on the map).
- **AI sorts it** to the right department automatically.
- **Duplicate check:** if someone already reported the same kind of problem within 100 m, your report is joined to it
  instead of creating a new one. More reporters means higher priority.
- **Track my complaints:** a status timeline, the reason if it was rejected, and the "after" photo once it is fixed.
- **Reopen:** if it is not really fixed, you can reopen it within 7 days.
- **Notifications** on the phone app, and updates inside the app.

### For staff (website at `/staff`)
- **Department admin:** sees only their own department's complaints. They can mark it genuine or not genuine
  (with a reason), assign a field worker, ask to transfer it to another department, and watch deadlines.
- **Field worker:** sees only the jobs given to them. They press **Start work**, then **Resolve** by uploading an
  "after" photo. They can use the phone app, which also works offline and sends later.
- **Triage officer:** handles complaints the AI was unsure about, picks the right department, and approves or denies transfers.
- **Central admin** (`/central`): a city-wide dashboard with totals, overdue work per department, a hotspot map,
  reopen rate and average fix time.
- **SLA deadlines:** each complaint has a time limit by seriousness (CRITICAL 24 h, HIGH 48 h, MEDIUM 72 h, LOW 7 days).
  Late ones show in red.
- **No clashes:** if two staff members change the same complaint at the same time, the second one is told to reload.
  This uses a `version` number on each complaint (called *optimistic locking*).
- **Audit trail:** every action is recorded with who did it and when.

### Departments
Roads & Public Works · Sanitation & Solid Waste · Drainage & Sewerage · Electrical / Street Lighting · Water Supply ·
plus the **Triage Desk** for human review.

### Mobile app
- One app with **two modes**: **Citizen** (report and track) and **Field worker** (my jobs, start, resolve).
- Languages: **English, Hindi, Telugu**.
- Works with a weak network: worker actions are queued and sent when the internet comes back.

---

## 6. Folder map (where to look)

| Folder | What is inside |
|---|---|
| `backend/app/` | The Python server. Start with `main.py`, then `pipeline.py` (how a complaint is handled) and `ai.py`. |
| `backend/tests/` | Automatic tests that check the rules still work. |
| `frontend/` | The HTML pages: `report.html`, `track.html`, `admin.html`, `central.html`... |
| `web/` | The React landing page. |
| `mobile/` | The Flutter app (`lib/` holds the Dart code). |
| `docker-compose.yml` | Starts the database, MinIO and the server together. |

---

## 7. Questions a beginner might ask (with short answers)

**Basics**

1. **What problem does this solve?**
   Citizens don't know which office handles which problem, and complaints get lost. This app routes each complaint
   to exactly one correct department and lets everyone track it.
2. **What is a "stack"?**
   The set of tools used to build the app: the language, the framework, the database and so on (see section 3).
3. **What is frontend vs backend?**
   Frontend is what you see and click (HTML pages, the mobile app). Backend is the server code that stores data and applies rules.
4. **Why Python and FastAPI?**
   Python is easy to read and good for AI work. FastAPI is fast, simple, and makes API documentation automatically (at `/docs`).
5. **What is an API?**
   A set of web addresses the app calls to get or send data, for example `POST /api/complaints` to file a complaint.

**Database and storage**

6. **Why PostgreSQL and not Excel or MongoDB?**
   It is reliable, handles many users at once, and with PostGIS it can do map maths ("within 100 m").
7. **What is PostGIS?**
   An add-on that lets the database store map points and measure distances.
8. **Why aren't photos stored in the database?**
   Photos are big files. They go to MinIO (file storage), and the database only keeps the photo's address.
9. **Can anyone open the photos with a link?**
   No. Photos are only shown after checking who is asking: the citizen who sent them, or staff of the owning department.
10. **What is a migration?**
    A small script that changes the database tables step by step, so every computer ends up with the same tables.

**AI**

11. **Which AI model, and where does it run?**
    `qwen/qwen3.8-27b`, running on **Groq's cloud**. We call it over the internet with an API key.
12. **Why Groq?**
    It runs models very fast, and its API looks like OpenAI's, so it is easy to use.
13. **What if the AI is wrong?**
    Low-confidence or odd results go to a human Triage officer. Department staff also check every complaint before working on it.
14. **Can people cheat with an old or downloaded photo?**
    The server checks for re-used photos (using an image "fingerprint" called a *perceptual hash*), blurry or dark photos,
    and screenshots, then flags them for staff.

**Login and privacy**

15. **Why Google sign-in?**
    Citizens don't need a new password, and Google already confirms that the email is real.
16. **Why Aadhaar too?**
    To make sure each account is one real person (one Aadhaar = one account). It is asked only once.
17. **Do you save my Aadhaar number?**
    No. Only a one-way scrambled code (an HMAC hash) is kept. Staff only see "Verified ✓".
18. **What is password hashing?**
    Turning a password into a scrambled code that can't be turned back. We use **argon2** for staff passwords.

**Mobile app**

19. **Which technology is the mobile app built with?**
    **Flutter**, Google's toolkit that uses the **Dart** language. One code base works for Android and iPhone.
20. **Is it on the Play Store?**
    Not yet. It is shared as an APK file for internal testing.
21. **How do phone notifications work?**
    Through **Firebase Cloud Messaging (FCM)**. The server tells Firebase, and Firebase delivers the message to the phone.

**Running and testing**

22. **What is Docker and why use it?**
    Docker packs the app and everything it needs into "containers", so it works the same on any laptop or server.
    One command (`docker compose up`) starts it all.
23. **How do you know it works?**
    There are automatic tests (pytest for the backend, Flutter tests for the app) that run every main flow.
24. **What happens if two officers edit the same complaint at once?**
    The second one gets a "This complaint was updated by someone else, reload" message (optimistic locking).
25. **What is an SLA?**
    *Service Level Agreement*: the promised time to fix something. Here it depends on how serious the problem is.

**Future**

26. **What could be added next?**
    Real government Aadhaar checks (these need official approval), CSV export of reports, publishing the app on the stores,
    and background processing if the AI becomes slow.
