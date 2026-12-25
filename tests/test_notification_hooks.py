"""Tests for automatic notifications from business events (Stage 6 Module 2).

Covers donation, allocation and admin hooks, plus failure isolation,
duplicate prevention and authorization checks.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import update

from database.db import get_session
from database.models import Donation, User
from database.seed import seed_admin
from services.admin_service import (
    AdminPermissionError,
    AdminValidationError,
    approve_ngo,
    reject_ngo,
    toggle_user_active,
    update_ngo_profile,
)
from services.allocation_service import (
    AllocationNotFoundError,
    AllocationPermissionError,
    AllocationStateError,
    AllocationValidationError,
    accept_donation,
    cancel_allocation,
    mark_collected,
    mark_distributed,
    schedule_pickup,
)
from services.auth_service import register_donor, register_ngo
from services.donation_service import (
    DonationStateError,
    cancel_donation,
    create_donation,
    expire_overdue_donations,
    get_donation,
)
from services.notification_service import (
    get_user_notifications,
    send_notification_safely,
)
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _admin(test_accounts, label="hookadmin"):
    email = make_test_email(label)
    test_accounts.append(email)
    admin, _ = seed_admin(email, "Hook Admin", "AdminPass123")
    return admin


def _donor(test_accounts, label="hookdonor"):
    email = make_test_email(label)
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _ngo(test_accounts, *, verified=True, admin=None, **overrides):
    email = make_test_email("hookngo")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email, **overrides))
    if verified:
        if admin is None:
            admin = _admin(test_accounts)
        approve_ngo(admin.id, ngo.id)
    return ngo


def _donation(donor_id, quantity=100, **overrides):
    now = _now()
    values = {
        "donor_id": donor_id,
        "food_name": "Hook test meals",
        "category": "cooked_meals",
        "food_type": "vegetarian",
        "quantity": quantity,
        "unit": "portions",
        "preparation_time": now - timedelta(hours=1),
        "last_consumption_time": now + timedelta(hours=6),
        "pickup_address": "1 Test Road",
        "storage_instructions": "Keep covered and cool.",
    }
    values.update(overrides)
    return create_donation(**values)


def _notifications(user_id):
    return get_user_notifications(user_id=user_id)


def _with_title(user_id, title):
    return [n for n in _notifications(user_id) if n.title == title]


# ---------------------------------------------------------------------------
# Donation hooks
# ---------------------------------------------------------------------------

def test_cancel_donation_notifies_each_affected_ngo(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)
    alloc1 = accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=30)
    alloc2 = accept_donation(ngo_id=ngo2.id, donation_id=donation.id, quantity=20)

    cancel_donation(donation.id, donor.id, "Food spoiled")

    for ngo, alloc in ((ngo1, alloc1), (ngo2, alloc2)):
        rows = _with_title(ngo.id, "Allocation cancelled")
        assert len(rows) == 1
        notif = rows[0]
        assert notif.user_id == ngo.id
        assert notif.notification_type == "allocation"
        assert notif.donation_id == donation.id
        assert notif.allocation_id == alloc.id
        assert "Food spoiled" in notif.message

    # The donor is not notified about their own cancellation.
    assert _with_title(donor.id, "Allocation cancelled") == []


def test_expire_overdue_donation_notifies_donor_once(test_accounts):
    donor = _donor(test_accounts)
    donation = _donation(donor.id, quantity=10)

    # Move the last consumption time into the past to trigger the sweep.
    with get_session() as session:
        session.execute(
            update(Donation)
            .where(Donation.id == donation.id)
            .values(last_consumption_time=_now() - timedelta(minutes=5))
        )

    expired = expire_overdue_donations(donor.id)
    assert expired >= 1

    rows = _with_title(donor.id, "Donation expired")
    assert len(rows) == 1
    notif = rows[0]
    assert notif.user_id == donor.id
    assert notif.notification_type == "expiry"
    assert notif.donation_id == donation.id
    assert notif.allocation_id is None

    # Running the sweep again must not create a duplicate notification.
    expire_overdue_donations(donor.id)
    assert len(_with_title(donor.id, "Donation expired")) == 1


# ---------------------------------------------------------------------------
# Allocation hooks
# ---------------------------------------------------------------------------

def test_allocation_lifecycle_notifies_donor(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    other_donor = _donor(test_accounts, label="hookotherdonor")
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)

    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)

    accepted = _with_title(donor.id, "Donation allocated")
    assert len(accepted) == 1
    assert accepted[0].user_id == donor.id
    assert accepted[0].notification_type == "allocation"
    assert accepted[0].donation_id == donation.id
    assert accepted[0].allocation_id == alloc.id
    assert _with_title(other_donor.id, "Donation allocated") == []

    schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=2))
    scheduled = _with_title(donor.id, "Pickup scheduled")
    assert len(scheduled) == 1
    assert scheduled[0].notification_type == "pickup"
    assert scheduled[0].donation_id == donation.id
    assert scheduled[0].allocation_id == alloc.id

    mark_collected(alloc.id, ngo.id)
    collected = _with_title(donor.id, "Food collected")
    assert len(collected) == 1
    assert collected[0].notification_type == "allocation"
    assert collected[0].donation_id == donation.id
    assert collected[0].allocation_id == alloc.id

    mark_distributed(alloc.id, ngo.id)
    distributed = _with_title(donor.id, "Food distributed")
    assert len(distributed) == 1
    assert distributed[0].notification_type == "allocation"
    assert distributed[0].donation_id == donation.id
    assert distributed[0].allocation_id == alloc.id

    # The NGO does not receive donor-facing event notifications.
    assert _with_title(ngo.id, "Food collected") == []
    assert _with_title(ngo.id, "Food distributed") == []


def test_cancel_allocation_notifies_donor_with_reason(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=50)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=15)

    cancel_allocation(alloc.id, ngo.id, "Vehicle broke down")

    rows = _with_title(donor.id, "Allocation cancelled")
    assert len(rows) == 1
    notif = rows[0]
    assert notif.user_id == donor.id
    assert notif.notification_type == "allocation"
    assert notif.donation_id == donation.id
    assert notif.allocation_id == alloc.id
    assert "Vehicle broke down" in notif.message


def test_same_type_notifications_for_different_donations_are_not_duplicates(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation1 = _donation(donor.id, quantity=10)
    donation2 = _donation(donor.id, quantity=10)
    alloc1 = accept_donation(ngo_id=ngo.id, donation_id=donation1.id, quantity=5)
    alloc2 = accept_donation(ngo_id=ngo.id, donation_id=donation2.id, quantity=5)

    schedule_pickup(alloc1.id, ngo.id, _now() + timedelta(hours=1))
    schedule_pickup(alloc2.id, ngo.id, _now() + timedelta(hours=2))

    rows = _with_title(donor.id, "Pickup scheduled")
    assert {n.donation_id for n in rows} == {donation1.id, donation2.id}
    assert {n.allocation_id for n in rows} == {alloc1.id, alloc2.id}


# ---------------------------------------------------------------------------
# Admin hooks
# ---------------------------------------------------------------------------

def test_admin_verification_notifications(test_accounts):
    admin = _admin(test_accounts)
    ngo_ok = _ngo(test_accounts, verified=False)
    ngo_bad = _ngo(test_accounts, verified=False)

    approve_ngo(admin.id, ngo_ok.id)
    approved = _with_title(ngo_ok.id, "NGO verification approved")
    assert len(approved) == 1
    assert approved[0].user_id == ngo_ok.id
    assert approved[0].notification_type == "verification"
    assert approved[0].donation_id is None
    assert approved[0].allocation_id is None
    assert _with_title(ngo_bad.id, "NGO verification approved") == []

    reject_ngo(admin.id, ngo_bad.id, "Registration papers unclear")
    rejected = _with_title(ngo_bad.id, "NGO verification rejected")
    assert len(rejected) == 1
    assert rejected[0].user_id == ngo_bad.id
    assert rejected[0].notification_type == "verification"
    assert "Registration papers unclear" in rejected[0].message

    # Approving twice fails and must not add a second notification.
    with pytest.raises(AdminValidationError):
        approve_ngo(admin.id, ngo_ok.id)
    assert len(_with_title(ngo_ok.id, "NGO verification approved")) == 1


def test_toggle_user_active_notifies_affected_user(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)

    toggle_user_active(admin.id, donor.id)
    deactivated = _with_title(donor.id, "Account deactivated")
    assert len(deactivated) == 1
    assert deactivated[0].user_id == donor.id
    assert deactivated[0].notification_type == "system"

    toggle_user_active(admin.id, donor.id)
    activated = _with_title(donor.id, "Account activated")
    assert len(activated) == 1
    assert activated[0].user_id == donor.id
    assert activated[0].notification_type == "system"

    # The admin does not get a notification about another user's account.
    assert _with_title(admin.id, "Account deactivated") == []
    assert _with_title(admin.id, "Account activated") == []


def test_new_donation_notifies_only_eligible_ngos(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    eligible = _ngo(test_accounts, admin=admin)
    far_ngo = _ngo(test_accounts, admin=admin, latitude=19.5, longitude=74.5)
    paused = _ngo(test_accounts, admin=admin)
    update_ngo_profile(paused.id, is_accepting=False)
    pending_ngo = _ngo(test_accounts, verified=False)
    inactive = _ngo(test_accounts, admin=admin)
    with get_session() as session:
        session.execute(
            update(User).where(User.id == inactive.id).values(is_active=False)
        )

    donation = _donation(donor.id, quantity=12, food_name="Fresh soup")

    # Scope to this donation: other tests may create donations in parallel.
    def _alerts(user_id):
        return [
            n
            for n in _notifications(user_id)
            if n.title == "New donation available" and n.donation_id == donation.id
        ]

    rows = _alerts(eligible.id)
    assert len(rows) == 1
    notif = rows[0]
    assert notif.user_id == eligible.id
    assert notif.notification_type == "donation"
    assert notif.donation_id == donation.id
    assert notif.allocation_id is None
    assert "Fresh soup" in notif.message

    # Out-of-area, paused, unverified, inactive and non-NGO users are skipped.
    for other in (far_ngo, paused, pending_ngo, inactive, donor, admin):
        assert _alerts(other.id) == []


def test_ngo_registration_creates_verification_notification(test_accounts):
    ngo = _ngo(test_accounts, verified=False)
    rows = _with_title(ngo.id, "Verification request submitted")
    assert len(rows) == 1
    assert rows[0].notification_type == "verification"
    assert rows[0].donation_id is None
    assert rows[0].allocation_id is None

    admin = _admin(test_accounts)
    approve_ngo(admin.id, ngo.id)
    assert len(_with_title(ngo.id, "NGO verification approved")) == 1
    # The admin does not get the NGO's own verification notifications.
    assert _with_title(admin.id, "Verification request submitted") == []
    assert _with_title(admin.id, "NGO verification approved") == []


# ---------------------------------------------------------------------------
# Failed and unauthorized operations
# ---------------------------------------------------------------------------

def test_failed_business_operations_create_no_notifications(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)

    # Failed acceptance: quantity too large.
    with pytest.raises(AllocationValidationError):
        accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=50)
    assert _with_title(donor.id, "Donation allocated") == []

    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)
    assert len(_with_title(donor.id, "Donation allocated")) == 1

    # Failed pickup schedule: time in the past.
    with pytest.raises(AllocationValidationError):
        schedule_pickup(alloc.id, ngo.id, _now() - timedelta(hours=1))
    assert _with_title(donor.id, "Pickup scheduled") == []

    # Failed collection: pickup was never scheduled.
    with pytest.raises(AllocationStateError):
        mark_collected(alloc.id, ngo.id)
    assert _with_title(donor.id, "Food collected") == []

    # Failed collection: quantity greater than accepted.
    schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=1))
    with pytest.raises(AllocationValidationError):
        mark_collected(alloc.id, ngo.id, actual_collected_quantity=15)
    assert _with_title(donor.id, "Food collected") == []

    # Failed donation cancel: pickup is already scheduled.
    with pytest.raises(DonationStateError):
        cancel_donation(donation.id, donor.id, "Changed my mind")
    assert _with_title(ngo.id, "Allocation cancelled") == []

    # Failed admin action: self deactivation.
    with pytest.raises(AdminValidationError):
        toggle_user_active(admin.id, admin.id)
    assert _with_title(admin.id, "Account deactivated") == []
    assert get_donation(donation.id, donor.id).status == "partially_allocated"


def test_unauthorized_operations_create_no_notifications(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    pending_ngo = _ngo(test_accounts, verified=False)
    donation = _donation(donor.id, quantity=30)

    alloc = accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=10)
    assert len(_with_title(donor.id, "Donation allocated")) == 1

    # Another NGO cannot manage this allocation.
    with pytest.raises(AllocationNotFoundError):
        schedule_pickup(alloc.id, ngo2.id, _now() + timedelta(hours=1))
    with pytest.raises(AllocationNotFoundError):
        mark_collected(alloc.id, ngo2.id)
    with pytest.raises(AllocationNotFoundError):
        cancel_allocation(alloc.id, ngo2.id, "Not mine")

    # A donor and an unverified NGO cannot accept donations.
    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=donor.id, donation_id=donation.id, quantity=5)
    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=pending_ngo.id, donation_id=donation.id, quantity=5)

    # Non-admins cannot verify NGOs.
    with pytest.raises(AdminPermissionError):
        approve_ngo(donor.id, pending_ngo.id)
    with pytest.raises(AdminPermissionError):
        reject_ngo(ngo1.id, pending_ngo.id, "Self review attempt")
    with pytest.raises(AdminPermissionError):
        toggle_user_active(donor.id, donor.id)

    assert len(_with_title(donor.id, "Donation allocated")) == 1
    assert _with_title(donor.id, "Pickup scheduled") == []
    assert _with_title(ngo2.id, "Pickup scheduled") == []
    assert _with_title(pending_ngo.id, "NGO verification approved") == []
    assert _with_title(pending_ngo.id, "NGO verification rejected") == []
    assert _with_title(donor.id, "Account deactivated") == []
    # ngo2 only has its setup approval notification; no event from the
    # rejected actions was addressed to it.
    ngo2_titles = {n.title for n in _notifications(ngo2.id)}
    assert "Pickup scheduled" not in ngo2_titles
    assert "Allocation cancelled" not in ngo2_titles


# ---------------------------------------------------------------------------
# Failure isolation and duplicates
# ---------------------------------------------------------------------------

def test_notification_failure_logs_and_does_not_break_primary_operations(
    test_accounts, monkeypatch, caplog
):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    pending_ngo = _ngo(test_accounts, verified=False)
    donation = _donation(donor.id, quantity=10)

    def _boom(**kwargs):
        raise RuntimeError("secret failure detail")

    caplog.set_level(logging.WARNING, logger="services.notification_service")
    with monkeypatch.context() as m:
        m.setattr("services.notification_service.create_notification", _boom)

        alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=5)
        assert alloc.status == "accepted"

        profile = approve_ngo(admin.id, pending_ngo.id)
        assert profile.verification_status == "verified"

        cancelled = cancel_donation(donation.id, donor.id, "No longer needed")
        assert cancelled.status == "cancelled"

    # Primary operations were saved despite every notification failing.
    saved = get_donation(donation.id, donor.id)
    assert saved.status == "cancelled"
    # Cancelling closes the donation; quantity_remaining keeps the value from
    # before cancellation (5 accepted out of 10).
    assert saved.quantity_remaining == Decimal("5.00")
    assert _with_title(donor.id, "Donation allocated") == []
    assert _with_title(pending_ngo.id, "NGO verification approved") == []
    assert _with_title(ngo.id, "Allocation cancelled") == []

    # Failures were logged with the event name, not silently swallowed.
    assert "Notification failed for event allocation.accepted" in caplog.text
    assert "Notification failed for event admin.ngo_approved" in caplog.text
    assert "Notification failed for event donation.cancelled" in caplog.text
    # No notification text or exception detail leaks into the log.
    assert "An NGO has accepted" not in caplog.text
    assert "No longer needed" not in caplog.text
    assert "secret failure detail" not in caplog.text

    # Notifications work again once the failure is gone.
    toggle_user_active(admin.id, donor.id)
    assert len(_with_title(donor.id, "Account deactivated")) == 1


def test_send_notification_safely_skips_duplicates(test_accounts):
    donor = _donor(test_accounts)
    first = send_notification_safely(
        event="test.event",
        user_id=donor.id,
        title="Same event",
        message="First message",
        notification_type="info",
    )
    second = send_notification_safely(
        event="test.event",
        user_id=donor.id,
        title="Same event",
        message="Second message",
        notification_type="info",
    )
    assert first is not None and second is not None
    assert first.id == second.id
    assert len(_with_title(donor.id, "Same event")) == 1
