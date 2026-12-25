"""Copy FoodBridge tables from a source database to Supabase PostgreSQL.

Usage (from the project root):
    python database/migrate_to_supabase.py

Settings (Streamlit secrets, environment variables or `.env`; never printed):
    SOURCE_DATABASE_URL - existing database with FoodBridge data (for example
                          the Neon connection string)
    TARGET_DATABASE_URL - new Supabase PostgreSQL connection string

The script:
1. Checks that the target FoodBridge tables are empty (or do not exist yet).
   It stops before changing anything when the target already has rows.
2. Applies `database/schema.sql` to the target (tables, indexes, triggers).
3. Copies all rows table by table in foreign-key order, inside one
   transaction.
4. Resets BIGSERIAL sequences and compares row counts.

Connection notes:
- Use the Supabase session pooler (port 5432) or the direct connection for
  this one-time script. The transaction pooler (port 6543) also works.
- Passwords and connection URLs are never printed. Error messages are
  masked.
- Run `database/seed.py` with the target URL only if the target has no admin
  account (a normal migration copies the existing admin).
"""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import quote

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

# Allow running this file directly: python database/migrate_to_supabase.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import (  # noqa: E402
    MissingSettingError,
    get_required_setting,
    normalize_database_url,
)

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

# Tables in foreign-key copy order with their exact column lists.
TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "users": (
        "id", "email", "password_hash", "full_name", "phone", "role",
        "is_active", "last_login_at", "created_at", "updated_at",
    ),
    "donor_profiles": (
        "user_id", "organization_name", "donor_type", "contact_person",
        "address", "city", "state", "pincode", "latitude", "longitude",
        "created_at", "updated_at",
    ),
    "ngo_profiles": (
        "user_id", "organization_name", "registration_number",
        "contact_person", "address", "city", "state", "pincode",
        "latitude", "longitude", "service_area_km",
        "daily_capacity_portions", "is_accepting", "verification_status",
        "verification_details", "verification_notes", "verified_by",
        "verified_at", "created_at", "updated_at",
    ),
    "donations": (
        "id", "donor_id", "food_name", "description", "category",
        "food_type", "quantity_total", "quantity_remaining", "unit",
        "portions_total", "preparation_time", "last_consumption_time",
        "pickup_address", "pickup_latitude", "pickup_longitude",
        "contact_name", "contact_phone", "storage_instructions",
        "handling_instructions", "image_data", "image_mime_type",
        "image_original_name", "status", "cancellation_reason",
        "created_at", "updated_at",
    ),
    "allocations": (
        "id", "donation_id", "ngo_id", "quantity", "portions", "status",
        "pickup_scheduled_at", "pickup_completed_at", "distributed_at",
        "accepted_at", "cancelled_at", "cancellation_reason",
        "created_at", "updated_at",
    ),
    "donation_rejections": (
        "id", "donation_id", "ngo_id", "reason", "created_at",
    ),
    "status_history": (
        "id", "entity_type", "donation_id", "allocation_id", "user_id",
        "previous_status", "new_status", "changed_by", "note", "created_at",
    ),
    "notifications": (
        "id", "user_id", "title", "message", "notification_type",
        "donation_id", "allocation_id", "is_read", "read_at", "created_at",
    ),
}

COPY_ORDER = tuple(TABLE_COLUMNS)

# Tables with a BIGSERIAL "id" column and the column used for ordering.
SERIAL_TABLES = (
    "users",
    "donations",
    "allocations",
    "donation_rejections",
    "status_history",
    "notifications",
)

ORDER_COLUMNS = {
    "users": "id",
    "donor_profiles": "user_id",
    "ngo_profiles": "user_id",
    "donations": "id",
    "allocations": "id",
    "donation_rejections": "id",
    "status_history": "id",
    "notifications": "id",
}


def to_libpq_url(sqlalchemy_url: str) -> str:
    """Convert a SQLAlchemy psycopg URL to a plain PostgreSQL DSN."""
    url = make_url(sqlalchemy_url)
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


def hide_password(message: str, *passwords: str | None) -> str:
    """Remove every given password (plain and URL-encoded) from a message."""
    for password in passwords:
        if not password:
            continue
        for secret in {password, quote(password, safe="")}:
            message = message.replace(secret, "***")
    return message


def existing_tables(connection, table_names) -> set[str]:
    rows = connection.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name = ANY(%s)
        """,
        (list(table_names),),
    ).fetchall()
    return {row[0] for row in rows}


def table_row_count(connection, table_name: str) -> int:
    query = sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table_name))
    return int(connection.execute(query).fetchone()[0])


def main() -> int:
    try:
        source_url = normalize_database_url(
            get_required_setting("SOURCE_DATABASE_URL")
        )
        target_url = normalize_database_url(
            get_required_setting("TARGET_DATABASE_URL")
        )
    except MissingSettingError as exc:
        print(f"Migration failed: {exc}")
        return 1
    except Exception as exc:
        print(f"Migration failed: {exc.__class__.__name__}")
        return 1

    source_password = make_url(source_url).password
    target_password = make_url(target_url).password
    source_dsn = to_libpq_url(source_url)
    target_dsn = to_libpq_url(target_url)

    try:
        schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        with psycopg.connect(
            source_dsn,
            connect_timeout=20,
            application_name="foodbridge-migrate-source",
        ) as source:
            with psycopg.connect(
                target_dsn,
                autocommit=True,
                connect_timeout=20,
                application_name="foodbridge-migrate-target",
            ) as target:
                # 1. Source must already contain all 8 FoodBridge tables.
                source_tables = existing_tables(source, COPY_ORDER)
                missing_source = set(COPY_ORDER) - source_tables
                if missing_source:
                    print(
                        "Migration failed: source database is missing tables: "
                        + ", ".join(sorted(missing_source))
                    )
                    return 1

                # 2. Target must be empty. Refuse before changing anything.
                target_tables = existing_tables(target, COPY_ORDER)
                non_empty = {}
                for table in COPY_ORDER:
                    if table in target_tables:
                        count = table_row_count(target, table)
                        if count:
                            non_empty[table] = count
                if non_empty:
                    details = ", ".join(
                        f"{table}={count}" for table, count in non_empty.items()
                    )
                    print(
                        "Migration cancelled: target database already has "
                        f"rows ({details}). Nothing was changed."
                    )
                    return 1

                # 3. Create tables, indexes and triggers on the target.
                target.execute(schema_sql)

                # 4. Copy rows and reset sequences in one transaction.
                copied: dict[str, int] = {}
                source_counts = {
                    table: table_row_count(source, table) for table in COPY_ORDER
                }

                with target.transaction():
                    for table in COPY_ORDER:
                        columns = TABLE_COLUMNS[table]
                        column_list = sql.SQL(", ").join(
                            sql.Identifier(column) for column in columns
                        )
                        order_column = sql.Identifier(ORDER_COLUMNS[table])
                        copy_out = sql.SQL(
                            "COPY (SELECT {} FROM {} ORDER BY {}) TO STDOUT"
                        ).format(
                            column_list,
                            sql.Identifier(table),
                            order_column,
                        )
                        copy_in = sql.SQL("COPY {} ({}) FROM STDIN").format(
                            sql.Identifier(table), column_list
                        )
                        with source.cursor() as source_cursor, target.cursor() as target_cursor:
                            with source_cursor.copy(copy_out) as source_copy:
                                with target_cursor.copy(copy_in) as target_copy:
                                    for data in source_copy:
                                        target_copy.write(data)
                        copied[table] = table_row_count(target, table)

                    for table in SERIAL_TABLES:
                        query = sql.SQL(
                            "SELECT setval(pg_get_serial_sequence(%s, 'id'), "
                            "COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {}"
                        ).format(sql.Identifier(table))
                        target.execute(query, (table,))

                    mismatches = {
                        table: (source_counts[table], copied[table])
                        for table in COPY_ORDER
                        if source_counts[table] != copied[table]
                    }
                    if mismatches:
                        raise RuntimeError(
                            "Row count mismatch after copy: "
                            + ", ".join(
                                f"{table} source={src} target={dst}"
                                for table, (src, dst) in mismatches.items()
                            )
                        )
    except Exception as exc:
        safe_message = hide_password(
            str(exc), source_password, target_password
        )
        print(
            f"Migration failed: {exc.__class__.__name__}: {safe_message}"
        )
        print(
            "Check that SOURCE_DATABASE_URL and TARGET_DATABASE_URL are correct "
            "pooled PostgreSQL connection strings and that both databases are "
            "reachable."
        )
        return 1

    print("Copied rows to Supabase PostgreSQL:")
    for table in COPY_ORDER:
        print(f"  {table}: {copied[table]}")
    print("Sequences reset. FoodBridge migration to Supabase is complete.")
    print("Update DATABASE_URL to the Supabase connection string, then run:")
    print("  python database/init_db.py   (verifies the 8 tables)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
