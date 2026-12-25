"""Pure tests for Supabase URL handling and migration helpers."""

from __future__ import annotations

from database.migrate_to_supabase import (
    COPY_ORDER,
    ORDER_COLUMNS,
    SERIAL_TABLES,
    TABLE_COLUMNS,
    hide_password,
    to_libpq_url,
)
from utils.config import normalize_database_url


def test_supabase_url_gets_psycopg_driver_and_tls():
    url = (
        "postgresql://postgres.abcdefgh:secret@aws-0-ap-south-1.pooler.supabase.com"
        ":6543/postgres"
    )
    normalized = normalize_database_url(url)
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=require" in normalized
    assert normalized.count("sslmode=") == 1


def test_supabase_direct_host_gets_tls_and_existing_ssl_is_kept():
    url = "postgres://postgres:pw@db.abcdefgh.supabase.co:5432/postgres?sslmode=disable"
    normalized = normalize_database_url(url)
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=disable" in normalized
    assert normalized.count("sslmode=") == 1


def test_neon_url_still_works():
    url = (
        "postgresql://user:pw@endpoint-pooler.region.aws.neon.tech"
        "/neondb?sslmode=require"
    )
    normalized = normalize_database_url(url)
    assert normalized.startswith("postgresql+psycopg://")
    assert normalized.count("sslmode=") == 1


def test_local_or_unknown_host_url_is_not_given_forced_tls():
    url = "postgresql://user:pw@localhost:5432/foodbridge"
    normalized = normalize_database_url(url)
    assert normalized == "postgresql+psycopg://user:pw@localhost:5432/foodbridge"


def test_migration_tables_are_all_eight_and_in_foreign_key_order():
    assert COPY_ORDER == (
        "users",
        "donor_profiles",
        "ngo_profiles",
        "donations",
        "allocations",
        "donation_rejections",
        "status_history",
        "notifications",
    )
    order = {table: index for index, table in enumerate(COPY_ORDER)}
    assert order["users"] < order["donor_profiles"]
    assert order["users"] < order["ngo_profiles"]
    assert order["users"] < order["donations"]
    assert order["donations"] < order["allocations"]
    assert order["allocations"] < order["notifications"]
    assert order["donations"] < order["donation_rejections"]
    assert order["donations"] < order["status_history"]
    assert set(TABLE_COLUMNS) == set(COPY_ORDER)
    assert set(ORDER_COLUMNS) == set(COPY_ORDER)
    assert set(SERIAL_TABLES) == {
        "users",
        "donations",
        "allocations",
        "donation_rejections",
        "status_history",
        "notifications",
    }
    for table, columns in TABLE_COLUMNS.items():
        assert columns, f"No columns for {table}"
        assert len(columns) == len(set(columns)), f"Duplicate column in {table}"
        assert ORDER_COLUMNS[table] in columns


def test_migration_hides_passwords_from_error_messages():
    message = "failed for postgresql://u:p%40ss@host/db with p@ss and p%40ss"
    masked = hide_password(message, "p@ss", "other")
    assert "p@ss" not in masked
    assert "p%40ss" not in masked
    assert "***" in masked
    assert hide_password("no secrets here", None) == "no secrets here"


def test_libpq_url_removes_sqlalchemy_driver_name():
    dsn = to_libpq_url("postgresql+psycopg://user:pw@host:6543/postgres?sslmode=require")
    assert dsn.startswith("postgresql://")
    assert "postgresql+psycopg://" not in dsn
