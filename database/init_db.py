"""Create the FoodBridge tables in the configured cloud PostgreSQL database.

Works with Supabase PostgreSQL and Neon PostgreSQL.

Usage (from the project root):
    python database/init_db.py

The script is safe to run again. It does not delete existing data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import quote

import psycopg
from sqlalchemy.engine import make_url

# Allow running this file directly: python database/init_db.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import check_connection  # noqa: E402
from utils.config import get_database_url  # noqa: E402

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

EXPECTED_TABLES = {
    "allocations",
    "donation_rejections",
    "donations",
    "ngo_profiles",
    "notifications",
    "status_history",
    "users",
    "donor_profiles",
}


def to_libpq_url(sqlalchemy_url: str) -> str:
    """Convert sqlalchemy+psycopg URL to a plain PostgreSQL URL for psycopg."""
    url = make_url(sqlalchemy_url)
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


def hide_password(message: str, password: str | None) -> str:
    """Remove the database password from an error message before printing."""
    if not password:
        return message
    for secret in {password, quote(password, safe="")}:
        message = message.replace(secret, "***")
    return message


def main() -> int:
    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")

    try:
        sqlalchemy_url = get_database_url()
    except Exception as exc:
        print(f"Setup failed: {exc}")
        return 1

    password = make_url(sqlalchemy_url).password
    dsn = to_libpq_url(sqlalchemy_url)

    try:
        # psycopg with no parameters uses the simple query protocol, which
        # accepts the whole schema.sql script (including BEGIN ... COMMIT).
        with psycopg.connect(
            dsn,
            autocommit=True,
            connect_timeout=15,
            application_name="foodbridge-init",
        ) as connection:
            connection.execute(schema_sql)

            rows = connection.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name = ANY(%s)
                ORDER BY table_name
                """,
                (list(EXPECTED_TABLES),),
            ).fetchall()

        info = check_connection()

    except Exception as exc:
        safe_message = hide_password(str(exc), password)
        print(f"Database setup failed: {exc.__class__.__name__}: {safe_message}")
        print(
            "Check that DATABASE_URL is the pooled Supabase or Neon "
            "connection string and that the password is correct."
        )
        return 1

    found = {row[0] for row in rows}
    missing = EXPECTED_TABLES - found

    print(f"Connected to database '{info['database']}' as '{info['db_user']}'.")
    print("Tables found:", ", ".join(sorted(found)))

    if missing:
        print("Missing tables:", ", ".join(sorted(missing)))
        return 1

    print("FoodBridge schema is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
