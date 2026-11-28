"""Create a staff account for the admin portal.

Usage (inside Docker):
    docker compose exec api python /app/scripts/create_staff.py ravi.k --name "Ravi Kumar" \
        --role DEPT_ADMIN --department ROADS
    docker compose exec api python /app/scripts/create_staff.py priya --name "Priya" --role TRIAGE_OFFICER
    docker compose exec api python /app/scripts/create_staff.py chief --name "Commissioner" --role CENTRAL_ADMIN

Roles: DEPT_ADMIN, FIELD_WORKER (both need --department), TRIAGE_OFFICER, CENTRAL_ADMIN.
The password is asked for twice (not shown). Use --password-stdin to pipe it in.
Other commands:  --list   --deactivate USERNAME   --reset-password USERNAME
"""
import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import StaffUser  # noqa: E402
from app.staff_auth import create_staff, hash_password  # noqa: E402


def read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")
    pw = getpass.getpass("Password (min 8 characters): ")
    if pw != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")
    return pw


def main():
    ap = argparse.ArgumentParser(description="Manage NagarSeva staff accounts")
    ap.add_argument("username", nargs="?")
    ap.add_argument("--name", help="display name")
    ap.add_argument("--role")
    ap.add_argument("--department")
    ap.add_argument("--password-stdin", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--deactivate", metavar="USERNAME")
    ap.add_argument("--reset-password", metavar="USERNAME")
    a = ap.parse_args()

    init_db()
    with SessionLocal() as db:
        if a.list:
            for u in db.scalars(select(StaffUser).order_by(StaffUser.role, StaffUser.department, StaffUser.username)):
                print(f"{u.username:22} {u.role:15} {u.department or '-':13} {'active' if u.active else 'INACTIVE':8} {u.display_name}")
            return
        if a.deactivate or a.reset_password:
            name = (a.deactivate or a.reset_password).lower()
            u = db.scalar(select(StaffUser).where(StaffUser.username == name))
            if not u:
                sys.exit(f"No user '{name}'.")
            if a.deactivate:
                u.active = False
            else:
                u.password_hash = hash_password(read_password(a.password_stdin))
                u.failed_logins, u.locked_until = 0, None
            db.commit()
            print("Done.")
            return
        if not (a.username and a.role):
            ap.error("username and --role are required")
        try:
            u = create_staff(db, a.username, read_password(a.password_stdin), a.name or a.username, a.role,
                             a.department)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Created {u.username} ({u.role}{', ' + u.department if u.department else ''}).")


if __name__ == "__main__":
    main()
