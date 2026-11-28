"""Phase 3: staff roles, workflow, triage, transfers, duplicates, reopen, SLA, central dashboard."""
import subprocess
import sys
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text, update

from app import ai
from app.casework import auto_close
from app.db import SessionLocal, engine
from app.main import app
from app.models import Complaint, Notification
from app.workflow import ALLOWED, now
from helpers import Citizen, act, detail, fake_groq, make_photo, near, new_spot, resolve, staff


@pytest.fixture(scope="module")
def client(app_client):
    return app_client


@pytest.fixture
def garbage(monkeypatch):
    monkeypatch.setattr(ai, "analyze", fake_groq("garbage_pile"))


def notes_for(cid: str, dept: str | None = None, type_: str | None = None) -> list[Notification]:
    with SessionLocal() as db:
        q = select(Notification).where(Notification.complaint_id == cid)
        if dept:
            q = q.where(Notification.department == dept)
        if type_:
            q = q.where(Notification.type == type_)
        return list(db.scalars(q))


def set_cols(cid: str, **values):
    with SessionLocal() as db:
        db.execute(update(Complaint).where(Complaint.complaint_id == cid).values(**values))
        db.commit()


# ------------------------------------------------------------------ schema
def test_models_match_migrations(client):
    """Alembic migrations and the SQLAlchemy models describe the same tables."""
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from app.db import Base

    def include(obj, name, type_, reflected, compare_to):
        return not (type_ == "table" and name in ("spatial_ref_sys",))

    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"include_object": include, "compare_type": False})
        diff = compare_metadata(ctx, Base.metadata)
    assert diff == [], diff


# ------------------------------------------------------------------ login and roles
def test_staff_login_and_guards(client):
    cl = TestClient(app)
    assert cl.post("/api/staff/login", json={"username": "roads.admin", "password": "wrong-pass"}).status_code == 401
    assert cl.post("/api/staff/login", json={"username": "nobody", "password": "whatever1"}).status_code == 401
    assert cl.get("/api/staff/me").status_code == 401

    admin = staff(app, "roads.admin")
    me = admin.get("/api/staff/me").json()
    assert me["role"] == "DEPT_ADMIN" and me["department"] == "ROADS"
    # writes without the CSRF header are refused
    bare = TestClient(app, cookies=admin.cookies)
    assert bare.post("/api/staff/complaints/GRV-2026-01-000001/start", json={"version": 1}).status_code == 403
    # a citizen token never opens the staff API
    cit = Citizen(client)
    assert client.get("/api/staff/me", headers=cit.h).status_code == 401
    # logout ends the session
    assert admin.post("/api/staff/logout").status_code == 200
    assert admin.get("/api/staff/me").status_code == 401


def test_lockout_after_wrong_passwords(client):
    cl = TestClient(app)
    for _ in range(5):
        assert cl.post("/api/staff/login", json={"username": "water.worker2", "password": "nope-nope"}).status_code == 401
    r = cl.post("/api/staff/login", json={"username": "water.worker2", "password": "test-pass-123"})
    assert r.status_code == 429


def test_create_staff_script(client):
    r = subprocess.run([sys.executable, "/app/scripts/create_staff.py", "meena.t", "--name", "Meena T",
                        "--role", "FIELD_WORKER", "--department", "DRAINAGE", "--password-stdin"],
                       input="a-strong-password\n", capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    w = staff(app, "meena.t", "a-strong-password")
    assert w.get("/api/staff/me").json()["department"] == "DRAINAGE"
    bad = subprocess.run([sys.executable, "/app/scripts/create_staff.py", "x.y", "--role", "DEPT_ADMIN",
                          "--department", "SPACE", "--password-stdin"], input="a-strong-password\n",
                         capture_output=True, text=True)
    assert bad.returncode != 0


# ------------------------------------------------------------------ isolation
def test_department_and_worker_isolation(client, garbage):
    m = Citizen(client).submit(new_spot())
    cid = m["complaint_id"]
    assert m["current_department"] == "SANITATION"

    san, roads = staff(app, "sanitation.admin"), staff(app, "roads.admin")
    w1, w2 = staff(app, "sanitation.worker1"), staff(app, "sanitation.worker2")
    central = staff(app, "central.admin")

    assert cid in [x["complaint_id"] for x in san.get("/api/staff/complaints?tab=new").json()]
    assert cid not in [x["complaint_id"] for x in roads.get("/api/staff/complaints?tab=all").json()]
    assert roads.get(f"/api/staff/complaints/{cid}").status_code == 404
    assert act(roads, cid, "genuine", version=1).status_code == 404
    img = m["images"][0]["image_id"]
    assert roads.get(f"/api/staff/complaints/{cid}/images/{img}").status_code == 404
    assert san.get(f"/api/staff/complaints/{cid}/images/{img}").status_code == 200

    # staff never see the Aadhaar vault token
    d = detail(san, cid)
    assert "aadhaar_vault_token" not in d["metadata"]["citizen"]
    assert d["metadata"]["citizen"]["aadhaar_verified"] is True
    assert set(d["allowed_actions"]) >= {"mark_genuine", "reject", "request_transfer"}

    # field workers see only work assigned to them
    assert w1.get(f"/api/staff/complaints/{cid}").status_code == 404
    assert act(san, cid, "genuine", worker="sanitation.worker1").status_code == 200
    assert w1.get(f"/api/staff/complaints/{cid}").status_code == 200
    assert w2.get(f"/api/staff/complaints/{cid}").status_code == 404
    assert cid in [x["complaint_id"] for x in w1.get("/api/staff/complaints?tab=assigned").json()]
    # a worker can't review or reject, and can't be assigned from another department
    assert act(w1, cid, "reject", reason="not my job at all").status_code == 403
    assert act(san, cid, "assign", worker="roads.worker1").status_code == 400

    # central admin can read everything but not act on complaints
    assert central.get(f"/api/staff/complaints/{cid}").status_code == 200
    assert act(central, cid, "start").status_code == 403
    assert central.get("/api/staff/central/summary").status_code == 200
    assert san.get("/api/staff/central/summary").status_code == 403


# ------------------------------------------------------------------ lifecycle
def test_full_lifecycle_and_reopen(client, garbage):
    cit = Citizen(client)
    m = cit.submit(new_spot())
    cid = m["complaint_id"]
    san, w1 = staff(app, "sanitation.admin"), staff(app, "sanitation.worker1")

    r = act(san, cid, "genuine", note="Visible on the photo")
    assert r.status_code == 200 and r.json()["status"] == "UNDER_REVIEW"
    assert r.json()["metadata"]["review"]["verdict"] == "GENUINE"
    assert act(san, cid, "assign", worker="sanitation.worker1").json()["status"] == "ASSIGNED"
    assert act(w1, cid, "start").json()["status"] == "IN_PROGRESS"

    # resolve needs an after photo and a note, and the photo must be new
    assert resolve(w1, cid, None).status_code == 400
    assert resolve(w1, cid, make_photo(), note="ok").status_code == 400
    r = resolve(w1, cid, cit.photos[cid])
    assert r.status_code == 400 and "already used" in r.json()["detail"]
    r = resolve(w1, cid, make_photo())
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "RESOLVED"
    rev = d["metadata"]["review"]
    assert rev["resolved_by"] == "sanitation.worker1" and rev["after_image_uri"] and rev["resolution_note"]
    assert [h["actor"] for h in d["history"]][-4:] == ["sanitation.admin", "sanitation.admin",
                                                       "sanitation.worker1", "sanitation.worker1"]
    after = [i for i in d["images"] if i["kind"] == "after"]
    assert len(after) == 1

    # citizen sees the fix, the after photo, and may reopen
    v = cit.get(cid)
    assert v["status"] == "RESOLVED" and v["resolution_note"] and v["can_reopen"]
    assert [t["status"] for t in v["timeline"]] == ["REGISTERED", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED"]
    assert v["review"]["verdict"] == "GENUINE" and "reviewed_by" not in v["review"]  # no staff usernames
    assert "aadhaar_vault_token" not in v["citizen"]
    ai_id = v["after_images"][0]["image_id"]
    assert client.get(f"/api/complaints/{cid}/images/{ai_id}", headers=cit.h).status_code == 200

    before = len(notes_for(cid, "SANITATION"))
    r = cit.reopen(cid, "no")
    assert r.status_code == 400  # reason too short
    r = cit.reopen(cid)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "REOPENED"
    assert r.json()["classification"]["severity"] == "HIGH"  # MEDIUM + 1
    assert len(notes_for(cid, "SANITATION")) == before + 1
    assert len(notes_for(cid, "SANITATION", "reopened")) == 1
    assert cit.reopen(cid).status_code == 409  # not RESOLVED any more
    d = detail(san, cid)
    assert d["department"] == "SANITATION" and d["status"] == "REOPENED"
    assert "assign" in d["allowed_actions"]


def test_blocked_transitions_and_rejection(client, garbage):
    cit = Citizen(client)
    cid = cit.submit(new_spot())["complaint_id"]
    san = staff(app, "sanitation.admin")
    assert act(san, cid, "start").status_code == 409
    assert resolve(san, cid, make_photo()).status_code == 409
    assert act(san, cid, "assign", worker="sanitation.worker1").status_code == 409  # review first
    assert act(san, cid, "reject", reason="").status_code == 400
    r = act(san, cid, "reject", reason="Photo shows private property, not a public road")
    assert r.status_code == 200 and r.json()["status"] == "REJECTED"
    for action, body in [("genuine", {}), ("start", {}), ("reject", {"reason": "again and again"})]:
        assert act(san, cid, action, **body).status_code == 409
    v = cit.get(cid)
    assert v["rejection_reason"] == "Photo shows private property, not a public road"
    assert v["timeline"][-1]["note"].startswith("Not accepted")
    assert cit.reopen(cid).status_code == 409


def test_transition_table_is_closed():
    """Every target status is a known status; final states have no way out."""
    assert ALLOWED["REJECTED"] == set() and ALLOWED["CLOSED"] == set()
    for targets in ALLOWED.values():
        assert targets <= set(ALLOWED)


def test_optimistic_lock(client, garbage):
    cid = Citizen(client).submit(new_spot())["complaint_id"]
    a1, a2 = staff(app, "sanitation.admin"), staff(app, "sanitation.admin")
    v = detail(a1, cid)["version"]
    assert act(a1, cid, "genuine", version=v).status_code == 200
    r = act(a2, cid, "reject", version=v, reason="Looks fake to me honestly")
    assert r.status_code == 409 and "someone else" in r.json()["detail"]
    assert detail(a2, cid)["status"] == "UNDER_REVIEW"


# ------------------------------------------------------------------ triage
def test_triage_reassignment_notifies_one_department(client):
    # no AI key in tests -> keyword fallback -> Triage Desk
    cit = Citizen(client)
    cid = cit.submit(new_spot(), desc="Something is wrong on our street, please check")["complaint_id"]
    tri, san, roads = staff(app, "triage.officer"), staff(app, "sanitation.admin"), staff(app, "roads.admin")
    assert cid in [x["complaint_id"] for x in tri.get("/api/staff/complaints?tab=new").json()]
    assert san.get(f"/api/staff/complaints/{cid}").status_code == 404
    assert act(san, cid, "triage-assign", version=1, category="pothole_road_damage").status_code == 404
    assert act(tri, cid, "triage-assign", category="unclear").status_code == 400

    detail(tri, cid)  # opening it marks the triage alert read
    assert all(n.read_at for n in notes_for(cid, "TRIAGE"))
    r = act(tri, cid, "triage-assign", category="pothole_road_damage", note="photo shows a pothole")
    assert r.status_code == 200 and r.json()["department"] == "ROADS"
    assert len(notes_for(cid, "ROADS")) == 1
    assert [n.department for n in notes_for(cid)] == ["TRIAGE", "ROADS"]
    d = detail(roads, cid)
    assert d["routing_status"] == "MANUALLY_ASSIGNED" and d["category"] == "pothole_road_damage"
    assert d["metadata"]["routing"]["assigned_by"] == "triage.officer"
    assert tri.get(f"/api/staff/complaints/{cid}").status_code == 404  # no longer on the triage desk
    assert "Roads" in cit.get(cid)["timeline"][-1]["note"]


def test_transfer_request_flow(client, garbage):
    cid = Citizen(client).submit(new_spot())["complaint_id"]
    san, roads = staff(app, "sanitation.admin"), staff(app, "roads.admin")
    tri, central = staff(app, "triage.officer"), staff(app, "central.admin")

    assert act(san, cid, "transfer-request", to_department="SANITATION", reason="move it please").status_code == 400
    assert act(san, cid, "transfer-request", to_department="ROADS", reason="no").status_code == 400
    assert act(san, cid, "transfer-request", to_department="ROADS", reason="It is a road cave-in").status_code == 200
    assert act(san, cid, "transfer-request", to_department="DRAINAGE", reason="or maybe drains").status_code == 409
    assert roads.get(f"/api/staff/complaints/{cid}").status_code == 404
    assert len(notes_for(cid, "TRIAGE", "transfer_request")) == 1

    pending = [t for t in tri.get("/api/staff/transfers").json() if t["complaint_id"] == cid]
    assert len(pending) == 1
    assert tri.get(f"/api/staff/complaints/{cid}").status_code == 200  # triage may read it to decide
    assert san.get("/api/staff/transfers").status_code == 403
    assert san.post(f"/api/staff/transfers/{pending[0]['id']}/approve", json={}).status_code == 403

    # deny: stays with Sanitation, Sanitation is told
    assert tri.post(f"/api/staff/transfers/{pending[0]['id']}/deny", json={"note": "Garbage is visible"}).status_code == 200
    assert tri.post(f"/api/staff/transfers/{pending[0]['id']}/deny", json={}).status_code == 409
    assert len(notes_for(cid, "SANITATION", "transfer_denied")) == 1
    assert detail(san, cid)["department"] == "SANITATION"

    # ask again; central admin approves
    assert act(san, cid, "transfer-request", to_department="ROADS", reason="Road cave-in, confirmed").status_code == 200
    tid = [t for t in central.get("/api/staff/transfers").json() if t["complaint_id"] == cid][0]["id"]
    assert central.post(f"/api/staff/transfers/{tid}/approve", json={}).status_code == 200
    assert len(notes_for(cid, "ROADS")) == 1 and notes_for(cid, "ROADS")[0].type == "transfer_in"
    assert san.get(f"/api/staff/complaints/{cid}").status_code == 404
    d = detail(roads, cid)
    assert d["status"] == "REGISTERED" and d["routing_status"] == "TRANSFERRED"
    assert d["metadata"]["routing"]["transfer"]["approved_by"] == "central.admin"


# ------------------------------------------------------------------ duplicates
def test_duplicates_follow_master(client, garbage):
    spot = new_spot()
    owner, c2, c3 = Citizen(client), Citizen(client), Citizen(client)
    master = owner.submit(spot)["complaint_id"]
    d2 = c2.submit(near(spot, 30))
    d3 = c3.submit(near(spot, 60))
    assert d2["duplicate"]["master_complaint_id"] == master and d3["duplicate"]["is_duplicate"]
    assert d2["timeline"][0]["note"].startswith("Already reported")

    san, w1 = staff(app, "sanitation.admin"), staff(app, "sanitation.worker1")
    dups = [x["complaint_id"] for x in san.get("/api/staff/complaints?tab=duplicates").json()]
    assert d2["complaint_id"] in dups and d3["complaint_id"] in dups
    assert act(san, d2["complaint_id"], "reject", reason="duplicate report here").status_code == 409
    m = detail(san, master)
    assert m["reporter_count"] == 3 and m["severity"] == "HIGH"  # bumped at 3 reporters
    assert len(m["linked_reports"]) == 2

    act(san, master, "genuine", worker="sanitation.worker1")
    assert c2.get(d2["complaint_id"])["status"] == "ASSIGNED"
    act(w1, master, "start")
    assert resolve(w1, master, make_photo()).status_code == 200
    for cit, d in ((c2, d2), (c3, d3)):
        v = cit.get(d["complaint_id"])
        assert v["status"] == "RESOLVED" and v["resolution_note"] and v["can_reopen"]
        img = v["after_images"][0]
        assert client.get(f"/api/complaints/{img['complaint_id']}/images/{img['image_id']}", headers=cit.h).status_code == 200
    # but a duplicate reporter can't open the original citizen's own photo
    orig_img = owner.get(master)["images"][0]["image_id"]
    assert client.get(f"/api/complaints/{master}/images/{orig_img}", headers=c2.h).status_code == 404

    # a duplicate reporter reopening reopens the original for everyone
    assert c3.reopen(d3["complaint_id"]).status_code == 200
    assert owner.get(master)["status"] == "REOPENED"
    assert c2.get(d2["complaint_id"])["status"] == "REOPENED"


def test_triage_links_duplicate_by_hand(client, garbage, monkeypatch):
    spot = new_spot()
    master = Citizen(client).submit(spot)["complaint_id"]
    monkeypatch.setattr(ai, "analyze", fake_groq("unclear", confidence=0.2))
    other = Citizen(client).submit(near(spot, 150), desc="Big mess near the market")["complaint_id"]
    tri = staff(app, "triage.officer")
    d = detail(tri, other)
    assert "link_duplicate" in d["allowed_actions"]
    assert master in [n["complaint_id"] for n in d["nearby_open"]]
    r = act(tri, other, "link-duplicate", master_complaint_id=master)
    assert r.status_code == 200
    san = staff(app, "sanitation.admin")
    assert detail(san, master)["reporter_count"] == 2
    assert detail(san, other)["is_duplicate"] is True
    assert tri.get(f"/api/staff/complaints/{other}").status_code == 404


# ------------------------------------------------------------------ reopen window, auto close, SLA
def test_reopen_window_and_auto_close(client, garbage):
    spot = new_spot()
    cit, dup_cit = Citizen(client), Citizen(client)
    cid = cit.submit(spot)["complaint_id"]
    dup = dup_cit.submit(near(spot, 20))["complaint_id"]
    san = staff(app, "sanitation.admin")
    act(san, cid, "genuine", worker="sanitation.worker2")
    assert resolve(san, cid, make_photo()).status_code == 200  # admin may resolve straight from ASSIGNED

    set_cols(cid, resolved_at=now() - timedelta(days=8))
    assert cit.reopen(cid).status_code == 409
    assert cit.get(cid)["can_reopen"] is False
    with SessionLocal() as db:
        assert auto_close(db) >= 1
    assert cit.get(cid)["status"] == "CLOSED"
    assert dup_cit.get(dup)["status"] == "CLOSED"


def test_sla_overdue_and_kpis(client, monkeypatch):
    monkeypatch.setattr(ai, "analyze", fake_groq("open_wire", severity="CRITICAL"))
    m = Citizen(client).submit(new_spot(), desc="Live wire hanging near the school")
    cid = m["complaint_id"]
    assert m["sla"]["hours"] == 24
    elec = staff(app, "electrical.admin")
    d = detail(elec, cid)
    assert d["overdue"] is False and d["sla_deadline"]
    k0 = elec.get("/api/staff/kpis").json()
    set_cols(cid, sla_deadline=now() - timedelta(hours=1))
    assert cid in [x["complaint_id"] for x in elec.get("/api/staff/complaints?tab=overdue").json()]
    k1 = elec.get("/api/staff/kpis").json()
    assert k1["overdue"] == k0["overdue"] + 1
    assert set(k1) == {"new", "overdue", "in_progress", "resolved_today"}


def test_central_summary(client):
    central = staff(app, "central.admin")
    s = central.get("/api/staff/central/summary").json()
    assert s["totals"]["complaints"] > 0
    assert {d["department"] for d in s["departments"]} >= {"ROADS", "SANITATION", "TRIAGE"}
    assert s["hotspots"] and {"lat", "lng", "count"} <= set(s["hotspots"][0])
    assert s["totals"]["reopen_rate"] is not None


def test_notifications_unread_count(client, garbage):
    cid = Citizen(client).submit(new_spot())["complaint_id"]
    san = staff(app, "sanitation.admin")
    n = san.get("/api/staff/notifications").json()
    assert any(i["complaint_id"] == cid and not i["read"] for i in n["items"])
    detail(san, cid)
    n2 = san.get("/api/staff/notifications").json()
    assert n2["unread"] == n["unread"] - 1
    assert staff(app, "sanitation.worker1").get("/api/staff/notifications").json() == {"unread": 0, "items": []}


def test_pages_served(client):
    for p in ("/", "/verify", "/report", "/track", "/staff", "/admin", "/central"):
        assert client.get(p).status_code == 200, p
    assert client.get("/api/health").json()["ok"]


def test_similar_after_photo_is_flagged_not_blocked(client, garbage):
    """A real 'after' photo from the same spot looks like the 'before' photo: accept it, but flag it."""
    import io
    import imagehash
    from PIL import Image, ImageDraw
    cit = Citizen(client)
    before = make_photo()
    cid = cit.submit(new_spot(), photo=before)["complaint_id"]
    base = Image.open(io.BytesIO(before)).convert("RGB")
    h0 = imagehash.phash(base)
    after = None
    for size in range(40, 400, 20):   # "fix" a growing patch until the photo is similar but not identical
        img = base.copy()
        ImageDraw.Draw(img).rectangle([150, 120, 150 + size, 120 + size], fill=(80, 80, 80))
        if 3 <= imagehash.phash(img) - h0 <= 6:
            buf = io.BytesIO(); img.save(buf, "JPEG"); after = buf.getvalue()
            break
    assert after, "could not build a similar photo"
    san = staff(app, "sanitation.admin")
    act(san, cid, "genuine", worker="sanitation.worker1")
    r = resolve(san, cid, after)
    assert r.status_code == 200, r.text
    assert any("very similar" in n for n in r.json()["metadata"]["review"]["after_photo_notes"])
