"""Shared pytest fixtures for FoodBridge tests.

Integration tests use the configured Neon database and remove the test accounts
they create. Test emails start with `fb_test_` so they are easy to spot.
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

TEST_EMAIL_PREFIX = "fb_test_"


@pytest.fixture
def test_accounts():
    """Track emails created by a test and delete them afterwards."""
    emails: list[str] = []
    yield emails

    if not emails:
        return

    from sqlalchemy import delete, func, or_, select

    from database.db import get_session
    from database.models import Allocation, Donation, Notification, User

    with get_session() as session:
        user_ids = list(
            session.scalars(
                select(User.id).where(
                    func.lower(User.email).in_([email.lower() for email in emails])
                )
            )
        )
        if user_ids:
            donation_ids = list(
                session.scalars(
                    select(Donation.id).where(Donation.donor_id.in_(user_ids))
                )
            )
            # Remove notifications addressed to test users and notifications
            # about test donations (for example new-donation alerts sent to
            # other NGOs), so test data leaves no traces.
            notification_conditions = [Notification.user_id.in_(user_ids)]
            if donation_ids:
                notification_conditions.append(
                    Notification.donation_id.in_(donation_ids)
                )
            session.execute(
                delete(Notification).where(or_(*notification_conditions))
            )
            # Allocations block donation and user deletion (ON DELETE
            # RESTRICT). Remove test allocations first. status_history,
            # notifications and donation_rejections cascade or clear their
            # references.
            conditions = [Allocation.ngo_id.in_(user_ids)]
            if donation_ids:
                conditions.append(Allocation.donation_id.in_(donation_ids))
            session.execute(delete(Allocation).where(or_(*conditions)))
            if donation_ids:
                session.execute(delete(Donation).where(Donation.id.in_(donation_ids)))
        for email in emails:
            session.execute(
                delete(User).where(func.lower(User.email) == email.lower())
            )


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
