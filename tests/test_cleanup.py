"""Safety tests for the fb_test_ data cleanup helper."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select

from database.db import get_session
from database.models import Allocation, Donation, Notification, User
from services.admin_service import approve_ngo
from services.allocation_service import accept_donation
from services.auth_service import register_donor, register_ngo
from services.donation_service import create_donation
from database.seed import seed_admin
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs
from tests.conftest import _cleanup_test_data


def _delete_user(user_id: int) -> None:
    with get_session() as session:
        session.execute(delete(User).where(User.id == user_id))


def test_cleanup_deletes_test_data_and_dependent_rows(test_accounts):
    from datetime import datetime, timedelta, timezone

    admin_email = make_test_email("cleanupadmin")
    test_accounts.append(admin_email)
    admin, _ = seed_admin(admin_email, "Cleanup Admin", "AdminPass123")

    donor_email = make_test_email("cleanupdonor")
    ngo_email = make_test_email("cleanupngo")
    test_accounts.extend([donor_email, ngo_email])
    donor = register_donor(**donor_kwargs(donor_email))
    ngo = register_ngo(**ngo_kwargs(ngo_email))
    approve_ngo(admin.id, ngo.id)

    now = datetime.now(timezone.utc)
    donation = create_donation(
        donor_id=donor.id,
        food_name="Cleanup test meal",
        category="cooked_meals",
        food_type="vegetarian",
        quantity=5,
        unit="portions",
        preparation_time=now - timedelta(hours=1),
        last_consumption_time=now + timedelta(hours=4),
        pickup_address="1 Test Road",
        storage_instructions="Keep covered and cool.",
    )
    allocation = accept_donation(
        ngo_id=ngo.id, donation_id=donation.id, quantity=2
    )
    with get_session() as session:
        session.add(
            Notification(
                user_id=donor.id,
                title="Test notice",
                message="Test notice message.",
                notification_type="info",
            )
        )

    _cleanup_test_data()

    with get_session() as session:
        assert session.get(User, admin.id) is None
        assert session.get(User, donor.id) is None
        assert session.get(User, ngo.id) is None
        assert session.get(Donation, donation.id) is None
        assert session.get(Allocation, allocation.id) is None
        assert (
            session.scalars(
                select(Notification).where(Notification.user_id == donor.id)
            ).all()
            == []
        )

    # Calling cleanup again is safe.
    _cleanup_test_data()


def test_cleanup_does_not_delete_lookalike_email():
    # LIKE wildcards must not match a real email such as fbxtestq...
    email = f"fbxtestq{uuid.uuid4().hex[:10]}@example.com"
    assert not email.startswith("fb_test_")
    user = register_donor(**donor_kwargs(email))
    try:
        _cleanup_test_data()
        with get_session() as session:
            assert session.get(User, user.id) is not None
    finally:
        _delete_user(user.id)
