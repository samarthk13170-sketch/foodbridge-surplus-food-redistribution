"""Create the FoodBridge administrator account from settings.

Usage (from the project root):
    python database/seed.py

Settings come from `.env` locally or from Streamlit secrets in the cloud:
    ADMIN_EMAIL, ADMIN_FULL_NAME, ADMIN_PASSWORD

The script is safe to run again. If the admin account already exists, it is
left unchanged (the existing password is not reset). Passwords are hashed with
bcrypt and are never printed.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

# Allow running this file directly: python database/seed.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_session  # noqa: E402
from database.models import StatusHistory, User  # noqa: E402
from services.auth_service import (  # noqa: E402
    ValidationError,
    hash_password,
    normalize_email,
)
from utils.config import MissingSettingError, get_required_setting  # noqa: E402


def seed_admin(email: str, full_name: str, password: str) -> tuple[User, bool]:
    """Create the admin account if it does not exist.

    Returns (user, created). Raises ValidationError for bad input or when the
    email already belongs to a non-admin account.
    """
    email = normalize_email(email)
    full_name = (full_name or "").strip()
    if not full_name:
        raise ValidationError("Admin full name is required.")
    if len(full_name) > 150:
        raise ValidationError("Admin full name must be 150 characters or fewer.")
    password_hash = hash_password(password)

    with get_session() as session:
        existing = session.scalar(select(User).where(func.lower(User.email) == email))
        if existing is not None:
            if existing.role != "admin":
                raise ValidationError(
                    "This admin email is already used by a non-admin account."
                )
            return existing, False

        admin = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            phone=None,
            role="admin",
            is_active=True,
        )
        session.add(admin)
        try:
            session.flush()
        except IntegrityError:
            raise ValidationError("The admin account could not be created.") from None

        session.add(
            StatusHistory(
                entity_type="user",
                user_id=admin.id,
                previous_status=None,
                new_status="active",
                changed_by=admin.id,
                note="Administrator account seeded.",
            )
        )
        return admin, True


def main() -> int:
    try:
        email = get_required_setting("ADMIN_EMAIL")
        full_name = get_required_setting("ADMIN_FULL_NAME")
        password = get_required_setting("ADMIN_PASSWORD")
    except MissingSettingError as exc:
        print(f"Admin seed failed: {exc}")
        return 1

    try:
        user, created = seed_admin(email, full_name, password)
    except ValidationError as exc:
        print(f"Admin seed failed: {exc}")
        return 1
    except Exception as exc:  # Keep database details off the screen.
        print(f"Admin seed failed: {exc.__class__.__name__}. Check the database connection.")
        return 1

    if created:
        print(f"Admin account created for {user.email} (id {user.id}).")
        print("The password is stored in your settings (never printed here).")
    else:
        print(f"Admin account already exists for {user.email} (id {user.id}). No changes made.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
