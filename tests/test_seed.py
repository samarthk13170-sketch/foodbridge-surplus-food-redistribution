"""Tests for the admin seed function (Stage 2)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from database.db import get_session
from database.models import StatusHistory
from database.seed import seed_admin
from services.auth_service import (
    InvalidCredentialsError,
    ValidationError,
    authenticate,
    register_donor,
    verify_password,
)
from tests.conftest import donor_kwargs, make_test_email


def test_seed_admin_creates_admin_and_is_idempotent(test_accounts):
    email = make_test_email("admin")
    test_accounts.append(email)

    admin, created = seed_admin(email, "Test Admin", "AdminPass123")
    assert created is True
    assert admin.role == "admin"
    assert admin.is_active is True
    assert admin.password_hash != "AdminPass123"
    assert verify_password("AdminPass123", admin.password_hash) is True

    logged_in = authenticate(email, "AdminPass123")
    assert logged_in.id == admin.id
    assert logged_in.role == "admin"

    with get_session() as session:
        history = session.scalar(
            select(StatusHistory).where(
                StatusHistory.user_id == admin.id,
                StatusHistory.entity_type == "user",
            )
        )
        assert history is not None
        assert history.new_status == "active"

    again, created_again = seed_admin(email.upper(), "Other Name", "OtherPass123")
    assert created_again is False
    assert again.id == admin.id
    assert again.full_name == "Test Admin"
    # The existing password is not changed by a second seed run.
    assert verify_password("AdminPass123", again.password_hash) is True
    with pytest.raises(InvalidCredentialsError):
        authenticate(email, "OtherPass123")


def test_seed_admin_refuses_non_admin_email(test_accounts):
    email = make_test_email("notadmin")
    test_accounts.append(email)
    register_donor(**donor_kwargs(email))

    with pytest.raises(ValidationError):
        seed_admin(email, "Test Admin", "AdminPass123")


@pytest.mark.parametrize(
    "email,full_name,password",
    [
        ("bad-email", "Admin", "AdminPass123"),
        ("fb_test_bad@example.com", "  ", "AdminPass123"),
        ("fb_test_bad@example.com", "Admin", "short"),
        ("fb_test_bad@example.com", "Admin", "allletters"),
    ],
)
def test_seed_admin_validates_input(email, full_name, password):
    with pytest.raises(ValidationError):
        seed_admin(email, full_name, password)
