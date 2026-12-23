"""Tests for password hashing, registration and login (Stage 2)."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, update

from database.db import get_session
from database.models import Notification, StatusHistory, User
from services.auth_service import (
    DuplicateEmailError,
    DuplicateRegistrationNumberError,
    InactiveAccountError,
    InvalidCredentialsError,
    ValidationError,
    authenticate,
    hash_password,
    normalize_email,
    register_donor,
    register_ngo,
    verify_password,
)
from tests.conftest import donor_kwargs, make_registration_number, make_test_email, ngo_kwargs


# ---------------------------------------------------------------------------
# Password hashing and validation (no database needed)
# ---------------------------------------------------------------------------
def test_hash_password_returns_bcrypt_hash_and_verifies():
    hashed = hash_password("StrongPass123")
    assert hashed.startswith("$2")
    assert hashed != "StrongPass123"
    assert verify_password("StrongPass123", hashed) is True
    assert verify_password("WrongPass123", hashed) is False


@pytest.mark.parametrize(
    "bad_password",
    ["short1", "allletters", "12345678", "", "a1" * 40],
)
def test_weak_passwords_are_rejected(bad_password):
    with pytest.raises(ValidationError):
        hash_password(bad_password)


def test_verify_password_handles_bad_hash_or_long_input():
    assert verify_password("StrongPass123", "") is False
    assert verify_password("StrongPass123", "not-a-hash") is False
    assert verify_password("a1" * 60, hash_password("StrongPass123")) is False


def test_normalize_email_trims_and_lowercases():
    assert normalize_email("  User.Name@Example.COM ") == "user.name@example.com"
    for bad in ["", "no-at-sign", "a@b", "a b@c.com", "a@b\n.com"]:
        with pytest.raises(ValidationError):
            normalize_email(bad)


# ---------------------------------------------------------------------------
# Donor registration and login
# ---------------------------------------------------------------------------
def test_register_donor_creates_user_profile_and_history(test_accounts):
    email = make_test_email("donor")
    test_accounts.append(email)

    user = register_donor(**donor_kwargs(email.upper()))

    assert user.id is not None
    assert user.email == email
    assert user.role == "donor"
    assert user.is_active is True
    assert user.password_hash != "DonorPass123"
    assert user.donor_profile is not None
    assert user.donor_profile.organization_name == "Test Kitchen"
    assert user.donor_profile.donor_type == "restaurant"
    assert user.donor_profile.city == "Pune"
    assert user.phone == "+919876543210"

    with get_session() as session:
        history = session.scalar(
            select(StatusHistory).where(
                StatusHistory.user_id == user.id,
                StatusHistory.entity_type == "user",
            )
        )
        assert history is not None
        assert history.new_status == "active"
        assert history.changed_by == user.id


def test_register_donor_rejects_duplicate_email_with_different_case(test_accounts):
    email = make_test_email("duplicate")
    test_accounts.append(email)
    register_donor(**donor_kwargs(email))

    duplicate = email.upper()
    test_accounts.append(duplicate)
    with pytest.raises(DuplicateEmailError):
        register_donor(**donor_kwargs(duplicate, full_name="Other Donor"))


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"full_name": "  "},
        {"donor_type": "spaceship"},
        {"organization_name": ""},
        {"city": ""},
        {"address": ""},
        {"latitude": 91},
        {"longitude": -181},
        {"latitude": None, "longitude": None},
        {"latitude": 0, "longitude": 0},
        {"pincode": "!!"},
        {"phone": "12"},
    ],
)
def test_register_donor_validates_input(test_accounts, overrides):
    params = donor_kwargs(make_test_email("invalid"))
    params.update(overrides)
    test_accounts.append(params["email"])
    with pytest.raises(ValidationError):
        register_donor(**params)


def test_authenticate_updates_last_login_and_rejects_bad_input(test_accounts):
    email = make_test_email("login")
    test_accounts.append(email)
    user = register_donor(**donor_kwargs(email))

    logged_in = authenticate(f"  {email.upper()} ", "DonorPass123")
    assert logged_in.id == user.id
    assert logged_in.last_login_at is not None
    assert logged_in.donor_profile is not None

    with pytest.raises(InvalidCredentialsError):
        authenticate(email, "WrongPass123")
    with pytest.raises(InvalidCredentialsError):
        authenticate("fb_test_missing_" + email, "DonorPass123")
    with pytest.raises(InvalidCredentialsError):
        authenticate("", "")


def test_authenticate_rejects_inactive_account(test_accounts):
    email = make_test_email("inactive")
    test_accounts.append(email)
    user = register_donor(**donor_kwargs(email))

    with get_session() as session:
        session.execute(update(User).where(User.id == user.id).values(is_active=False))

    with pytest.raises(InactiveAccountError):
        authenticate(email, "DonorPass123")


# ---------------------------------------------------------------------------
# NGO registration and verification submission
# ---------------------------------------------------------------------------
def test_register_ngo_submits_pending_verification(test_accounts):
    email = make_test_email("ngo")
    test_accounts.append(email)
    kwargs = ngo_kwargs(email)

    user = register_ngo(**kwargs)

    assert user.id is not None
    assert user.role == "ngo"
    assert user.is_active is True
    assert user.ngo_profile is not None
    profile = user.ngo_profile
    assert profile.verification_status == "pending"
    assert profile.registration_number == kwargs["registration_number"].upper()
    assert profile.verification_details == kwargs["verification_details"]
    assert profile.service_area_km == 25
    assert profile.daily_capacity_portions == 100
    assert profile.is_accepting is True
    assert profile.verified_by is None
    assert profile.verified_at is None

    with get_session() as session:
        history = session.scalar(
            select(StatusHistory).where(
                StatusHistory.user_id == user.id,
                StatusHistory.entity_type == "ngo_verification",
            )
        )
        assert history is not None
        assert history.previous_status is None
        assert history.new_status == "pending"
        assert history.changed_by == user.id
        assert history.donation_id is None
        assert history.allocation_id is None

        notice = session.scalar(
            select(Notification).where(
                Notification.user_id == user.id,
                Notification.notification_type == "verification",
            )
        )
        assert notice is not None
        assert notice.is_read is False

    logged_in = authenticate(email, "NgoPass123")
    assert logged_in.id == user.id
    assert logged_in.ngo_profile is not None
    assert logged_in.ngo_profile.verification_status == "pending"


def test_register_ngo_rejects_duplicate_registration_number(test_accounts):
    first_email = make_test_email("ngo1")
    second_email = make_test_email("ngo2")
    test_accounts.extend([first_email, second_email])
    registration_number = make_registration_number()

    register_ngo(**ngo_kwargs(first_email, registration_number=registration_number))
    with pytest.raises(DuplicateRegistrationNumberError):
        register_ngo(**ngo_kwargs(second_email, registration_number=registration_number.lower()))

    with get_session() as session:
        count = session.scalar(
            select(func.count(User.id)).where(
                func.lower(User.email).in_([first_email.lower(), second_email.lower()])
            )
        )
    assert count == 1


def test_register_ngo_rejects_duplicate_email(test_accounts):
    email = make_test_email("ngodup")
    test_accounts.append(email)
    register_ngo(**ngo_kwargs(email))

    with pytest.raises(DuplicateEmailError):
        register_ngo(**ngo_kwargs(email.upper()))


@pytest.mark.parametrize(
    "overrides",
    [
        {"registration_number": ""},
        {"verification_details": ""},
        {"verification_details": "short"},
        {"service_area_km": 0},
        {"service_area_km": 201},
        {"daily_capacity_portions": 0},
        {"daily_capacity_portions": -5},
        {"latitude": 95},
        {"longitude": 200},
        {"organization_name": ""},
        {"city": ""},
    ],
)
def test_register_ngo_validates_input(test_accounts, overrides):
    email = make_test_email("ngoinvalid")
    test_accounts.append(email)
    with pytest.raises(ValidationError):
        register_ngo(**ngo_kwargs(email, **overrides))
