"""Read FoodBridge settings from Streamlit secrets or environment variables.

Order of lookup:
1. Streamlit secrets (cloud deployment and local .streamlit/secrets.toml)
2. Environment variables (.env file for local development)

Secrets and .env are ignored by Git. Never hard-code credentials in code.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the project .env file for local development. Real environment variables
# and Streamlit secrets still win over values from this file.
load_dotenv(PROJECT_ROOT / ".env")


class MissingSettingError(RuntimeError):
    """Raised when a required setting is missing."""


def _streamlit_secret(name: str) -> str | None:
    """Return a secret from Streamlit when the app runs inside Streamlit."""
    try:
        import streamlit as st

        secrets = st.secrets
        if name in secrets:
            return str(secrets[name]).strip()

        # Optional grouped form in secrets.toml:
        # [database]
        # url = "postgresql://..."
        if name == "DATABASE_URL" and "database" in secrets:
            section = secrets["database"]
            try:
                if "url" in section:
                    return str(section["url"]).strip()
            except Exception:
                pass
    except Exception:
        # No Streamlit runtime or no secrets file. Fall back to env vars.
        return None
    return None


def get_setting(name: str, default: str | None = None) -> str | None:
    """Return a setting from Streamlit secrets or the environment."""
    value = _streamlit_secret(name)
    if value:
        return value

    value = os.getenv(name)
    if value:
        return value.strip()

    return default


def get_required_setting(name: str) -> str:
    """Return a setting or raise a clear error when it is missing."""
    value = get_setting(name)
    if not value:
        raise MissingSettingError(
            f"{name} is not set. Add it to .env (local) or to Streamlit "
            "secrets (cloud deployment)."
        )
    return value


def normalize_database_url(url: str) -> str:
    """Make a Supabase/Neon PostgreSQL URL ready for SQLAlchemy with psycopg 3."""
    url = url.strip()

    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+psycopg://" + url[len("postgresql+psycopg2://"):]

    # Hosted Postgres providers require TLS. Add sslmode=require only if the
    # URL does not have it. Supabase hosts end in .supabase.co or
    # .supabase.com (the pooler host is *.pooler.supabase.com).
    hosted_tls_hosts = (
        ".neon.tech",
        ".supabase.co",
        ".supabase.com",
    )
    if any(host in url for host in hosted_tls_hosts) and "sslmode=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}sslmode=require"

    return url


def get_database_url() -> str:
    """Return the SQLAlchemy database URL."""
    return normalize_database_url(get_required_setting("DATABASE_URL"))
