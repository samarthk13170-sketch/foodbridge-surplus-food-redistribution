"""Shared pytest fixtures for FoodBridge tests.

Integration tests use the configured database and remove the test accounts
they create. Test emails start with `fb_test_` so they are easy to spot.
Cleanup only deletes users whose email starts with that exact prefix.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

TEST_PG_PORT = int(os.getenv("FOODBRIDGE_TEST_PG_PORT", "55434"))
TEST_PG_USER = "postgres"
TEST_DB_NAME = "foodbridge_test"
TEST_PG_DATA_DIR = Path(
    os.getenv("FOODBRIDGE_TEST_PG_DATA", str(Path(tempfile.gettempdir()) / "foodbridge_test_pg_v2"))
)
TEST_DATABASE_URL = os.getenv(
    "FOODBRIDGE_TEST_DATABASE_URL",
    f"postgresql+psycopg://{TEST_PG_USER}@127.0.0.1:{55434}/{TEST_DB_NAME}",
)

# Tests must never use the production Supabase database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL


def _pg_tool(name: str) -> str:
    found = shutil.which(name) or shutil.which(f"{name}.exe")
    if found:
        return found
    for pattern in (
        rf"C:\Program Files\PostgreSQL\*\bin\{name}.exe",
        rf"C:\Program Files (x86)\PostgreSQL\*\bin\{name}.exe",
    ):
        import glob

        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[-1]
    raise RuntimeError(f"PostgreSQL tool not found: {name}")


def _run(command, *, check=True, env=None):
    return subprocess.run(
        command,
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )


def _pg_ready() -> bool:
    try:
        result = _run(
            [_pg_tool("pg_isready"), "-h", "127.0.0.1", "-p", str(TEST_PG_PORT), "-q"],
            check=False,
        )
        return result.returncode == 0
    except Exception:
        return False


def _start_local_postgres() -> None:
    if _pg_ready():
        return

    # Stop a stale local server before trying to start a new one.
    _run(
        [_pg_tool("pg_ctl"), "-D", str(TEST_PG_DATA_DIR), "-m", "immediate", "stop"],
        check=False,
    )
    time.sleep(1)

    if not (TEST_PG_DATA_DIR / "PG_VERSION").exists():
        TEST_PG_DATA_DIR.parent.mkdir(parents=True, exist_ok=True)
        _run(
            [
                _pg_tool("initdb"),
                "-D",
                str(TEST_PG_DATA_DIR),
                "-U",
                TEST_PG_USER,
                "-A",
                "trust",
                "-E",
                "UTF8",
                "--no-locale",
            ]
        )

    log_file = TEST_PG_DATA_DIR / "foodbridge-test.log"
    _run(
        [
            _pg_tool("pg_ctl"),
            "-D",
            str(TEST_PG_DATA_DIR),
            "-o",
            f"-p {TEST_PG_PORT} -h 127.0.0.1",
            "-l",
            str(log_file),
            "start",
        ]
    )

    for _ in range(50):
        if _pg_ready():
            return
        time.sleep(0.2)
    raise RuntimeError("Local PostgreSQL did not become ready")


def _ensure_test_database() -> None:
    _start_local_postgres()
    created = _run(
        [
            _pg_tool("createdb"),
            "-h",
            "127.0.0.1",
            "-p",
            str(TEST_PG_PORT),
            "-U",
            TEST_PG_USER,
            TEST_DB_NAME,
        ],
        check=False,
    )
    if created.returncode != 0 and "already exists" not in (created.stderr or ""):
        raise RuntimeError(f"Could not create test database: {created.stderr.strip()}")

    env = os.environ.copy()
    env["DATABASE_URL"] = TEST_DATABASE_URL
    init_result = _run(
        [sys.executable, str(Path(__file__).resolve().parent.parent / "database" / "init_db.py")],
        env=env,
    )
    if init_result.returncode != 0:
        raise RuntimeError(f"Could not initialize test schema: {init_result.stderr.strip()}")


_ensure_test_database()

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

TEST_EMAIL_PREFIX = "fb_test_"
# Escape the underscores so SQL LIKE treats them as literal characters.
TEST_EMAIL_PATTERN = "fb\\_test\\_%"


def _delete_test_users(session, emails: list[str] | None = None) -> None:
    """Delete test users and their dependent rows inside one session.

    When `emails` is given, only emails that start with `fb_test_` are
    considered. This prevents accidental deletion of real accounts.
    """
    from sqlalchemy import delete, func, or_, select

    from database.models import Allocation, Donation, Notification, User

    if emails is None:
        user_filter = User.email.ilike(TEST_EMAIL_PATTERN, escape="\\")
    else:
        cleaned = sorted(
            {
                email.strip().lower()
                for email in emails
                if email and email.strip().lower().startswith(TEST_EMAIL_PREFIX)
            }
        )
        if not cleaned:
            return
        user_filter = func.lower(User.email).in_(cleaned)

    user_ids = list(session.scalars(select(User.id).where(user_filter)))
    if not user_ids:
        return

    donation_ids = list(
        session.scalars(select(Donation.id).where(Donation.donor_id.in_(user_ids)))
    )
    notification_conditions = [Notification.user_id.in_(user_ids)]
    if donation_ids:
        notification_conditions.append(Notification.donation_id.in_(donation_ids))
    session.execute(delete(Notification).where(or_(*notification_conditions)))

    # Allocations block donation and user deletion (ON DELETE RESTRICT).
    # status_history, notifications, donation_rejections and profile rows
    # cascade or clear their references on user/donation delete.
    allocation_conditions = [Allocation.ngo_id.in_(user_ids)]
    if donation_ids:
        allocation_conditions.append(Allocation.donation_id.in_(donation_ids))
    session.execute(delete(Allocation).where(or_(*allocation_conditions)))

    if donation_ids:
        session.execute(delete(Donation).where(Donation.id.in_(donation_ids)))
    session.execute(delete(User).where(User.id.in_(user_ids)))


def _cleanup_test_data():
    """Remove all fb_test_ users and their related data."""
    from database.db import get_session

    with get_session() as session:
        _delete_test_users(session)


@pytest.fixture
def test_accounts():
    """Track emails created by a test and delete them afterwards."""
    _cleanup_test_data()
    emails: list[str] = []
    yield emails

    from database.db import get_session

    with get_session() as session:
        _delete_test_users(session, emails)
    _cleanup_test_data()


def make_test_email(label: str) -> str:
    return f"{TEST_EMAIL_PREFIX}{label}_{uuid.uuid4().hex[:10]}@example.com"


def make_registration_number() -> str:
    return f"TEST-REG-{uuid.uuid4().hex[:10].upper()}"


def donor_kwargs(email: str, **overrides) -> dict:
    values = {
        "email": email,
        "password": "DonorPass123",
        "full_name": "Test Donor",
        "phone": "+91 98765 43210",
        "organization_name": "Test Kitchen",
        "donor_type": "restaurant",
        "contact_person": "Test Contact",
        "address": "1 Test Road",
        "city": "Pune",
        "state": "Maharashtra",
        "pincode": "411001",
        "latitude": 18.5204,
        "longitude": 73.8567,
    }
    values.update(overrides)
    return values


def ngo_kwargs(email: str, **overrides) -> dict:
    values = {
        "email": email,
        "password": "NgoPass123",
        "full_name": "Test NGO User",
        "phone": "+91 91234 56780",
        "organization_name": "Test Help Foundation",
        "registration_number": make_registration_number(),
        "contact_person": "NGO Contact",
        "address": "2 Test Street",
        "city": "Pune",
        "state": "Maharashtra",
        "pincode": "411002",
        "latitude": 18.5308,
        "longitude": 73.8478,
        "service_area_km": 25,
        "daily_capacity_portions": 100,
        "verification_details": "Registered under the Societies Act, 2020. Certificate on file.",
    }
    values.update(overrides)
    return values
