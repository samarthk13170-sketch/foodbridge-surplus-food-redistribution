"""Stage 4 tests for admin dashboard, verification and user management."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from database.db import get_session
from database.models import StatusHistory
from database.seed import seed_admin
from services.admin_service import (
    AdminPermissionError,
    AdminValidationError,
    approve_ngo,
    get_admin_dashboard_stats,
    get_ngo_dashboard_stats,
    list_all_allocations,
    list_all_donations,
    list_all_users,
    list_ngos_by_status,
    list_pending_ngos,
    reject_ngo,
    toggle_user_active,
    update_ngo_profile,
)
from services.allocation_service import accept_donation
from services.auth_service import register_donor, register_ngo
from services.donation_service import create_donation, list_donations
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs


def _admin(test_accounts, label="admin"):
    email = make_test_email(label)
    test_accounts.append(email)
    admin, _ = seed_admin(email, "Test Admin", "AdminPass123")
    return admin


def _donor(test_accounts):
    email = make_test_email("admindonor")
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _ngo(test_accounts, **overrides):
    email = make_test_email("adminngo")
    test_accounts.append(email)
    return register_ngo(**ngo_kwargs(email, **overrides))


def _donation(donor_id, quantity=20):
    now = datetime.now(timezone.utc)
    return create_donation(
        donor_id=donor_id,
        food_name="Admin view meals",
        category="cooked_meals",
        food_type="vegetarian",
        quantity=quantity,
        unit="portions",
        preparation_time=now - timedelta(hours=1),
        last_consumption_time=now + timedelta(hours=6),
        pickup_address="1 Test Road",
        storage_instructions="Keep covered and cool.",
    )


def test_admin_read_functions_reject_non_admins(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts)

    for bad_id in (donor.id, ngo.id, 999999999):
        with pytest.raises(AdminPermissionError):
            get_admin_dashboard_stats(bad_id)
        with pytest.raises(AdminPermissionError):
            list_pending_ngos(bad_id)
        with pytest.raises(AdminPermissionError):
            list_ngos_by_status(bad_id, "pending")
        with pytest.raises(AdminPermissionError):
            list_all_users(bad_id)
        with pytest.raises(AdminPermissionError):
            list_all_donations(bad_id)
        with pytest.raises(AdminPermissionError):
            list_all_allocations(bad_id)

    # The active admin is allowed.
    stats = get_admin_dashboard_stats(admin.id)
    assert stats["total_users"] >= 3


def test_admin_stats_reflect_database_changes(test_accounts):
    admin = _admin(test_accounts)

    before = get_admin_dashboard_stats(admin.id)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts)
    donation = _donation(donor.id, quantity=10)
    after = get_admin_dashboard_stats(admin.id)

    assert after["total_users"] - before["total_users"] == 2
    assert after["total_donors"] - before["total_donors"] == 1
    assert after["total_ngos"] - before["total_ngos"] == 1
    assert after["pending_verifications"] - before["pending_verifications"] == 1
    assert after["total_donations"] - before["total_donations"] == 1
    assert after["available_donations"] - before["available_donations"] == 1
    assert after["total_listed_quantity"] - before["total_listed_quantity"] == 10.0

    approve_ngo(admin.id, ngo.id)
    accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=4)
    final = get_admin_dashboard_stats(admin.id)

    assert final["pending_verifications"] == after["pending_verifications"] - 1
    assert final["verified_ngos"] == after["verified_ngos"] + 1
    assert final["total_allocations"] == after["total_allocations"] + 1
    assert final["accepted_allocations"] == after["accepted_allocations"] + 1


def test_approve_and_reject_ngo_flow_records_history(test_accounts):
    admin = _admin(test_accounts)
    ngo1 = _ngo(test_accounts)
    ngo2 = _ngo(test_accounts)

    pending_ids = [u.id for u, _ in list_pending_ngos(admin.id)]
    assert ngo1.id in pending_ids and ngo2.id in pending_ids

    profile = approve_ngo(admin.id, ngo1.id)
    assert profile.verification_status == "verified"
    assert profile.verified_by == admin.id
    assert profile.verified_at is not None
    assert profile.verification_notes is None

    with pytest.raises(AdminValidationError):
        approve_ngo(admin.id, ngo1.id)

    listed = [u.id for u, _ in list_ngos_by_status(admin.id, "verified")]
    assert ngo1.id in listed

    with pytest.raises(AdminValidationError):
        reject_ngo(admin.id, ngo2.id, "")
    with pytest.raises(AdminValidationError):
        reject_ngo(admin.id, ngo2.id, "no")

    rejected = reject_ngo(admin.id, ngo2.id, "Registration papers unclear")
    assert rejected.verification_status == "rejected"
    assert rejected.verification_notes == "Registration papers unclear"
    assert rejected.verified_by == admin.id
    assert rejected.verified_at is not None

    rejected_ids = [u.id for u, _ in list_ngos_by_status(admin.id, "rejected")]
    assert ngo2.id in rejected_ids

    with get_session() as session:
        history = session.scalars(
            select(StatusHistory)
            .where(
                StatusHistory.entity_type == "ngo_verification",
                StatusHistory.user_id.in_([ngo1.id, ngo2.id]),
            )
            .order_by(StatusHistory.id)
        ).all()
        statuses = {(h.user_id, h.new_status) for h in history}
        assert (ngo1.id, "verified") in statuses
        assert (ngo2.id, "rejected") in statuses
        rejected_row = [h for h in history if h.user_id == ngo2.id and h.new_status == "rejected"][0]
        assert "Registration papers unclear" in rejected_row.note
        assert rejected_row.changed_by == admin.id

    with pytest.raises(AdminValidationError):
        list_ngos_by_status(admin.id, "unknown")
    with pytest.raises(AdminValidationError):
        approve_ngo(admin.id, _donor(test_accounts).id)


def test_ngo_cannot_approve_or_reject_applications(test_accounts):
    admin = _admin(test_accounts)
    ngo = _ngo(test_accounts)
    donor = _donor(test_accounts)

    for actor_id in (ngo.id, donor.id):
        with pytest.raises(AdminPermissionError):
            approve_ngo(actor_id, ngo.id)
        with pytest.raises(AdminPermissionError):
            reject_ngo(actor_id, ngo.id, "Self review attempt")

    # Application is still pending after the failed attempts.
    with get_session() as session:
        from database.models import NgoProfile

        status = session.scalar(
            select(NgoProfile.verification_status).where(NgoProfile.user_id == ngo.id)
        )
        assert status == "pending"


def test_toggle_user_active_rules(test_accounts):
    admin = _admin(test_accounts)
    second_admin = _admin(test_accounts, label="admin2")
    donor = _donor(test_accounts)

    updated = toggle_user_active(admin.id, donor.id)
    assert updated.is_active is False

    detail = list_all_users(admin.id, role="donor", is_active=False)
    assert donor.id in [u.id for u in detail]

    restored = toggle_user_active(admin.id, donor.id)
    assert restored.is_active is True

    with pytest.raises(AdminValidationError):
        toggle_user_active(admin.id, admin.id)
    with pytest.raises(AdminValidationError):
        toggle_user_active(admin.id, second_admin.id)
    with pytest.raises(AdminValidationError):
        toggle_user_active(admin.id, 999999999)

    with pytest.raises(AdminPermissionError):
        toggle_user_active(donor.id, donor.id)

    with get_session() as session:
        history = session.scalars(
            select(StatusHistory).where(
                StatusHistory.entity_type == "user",
                StatusHistory.user_id == donor.id,
            )
        ).all()
        assert any(h.changed_by == admin.id for h in history)


def test_admin_filters_for_users_donations_and_allocations(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts)
    approve_ngo(admin.id, ngo.id)
    donation = _donation(donor.id, quantity=10)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=4)

    donors = list_all_users(admin.id, role="donor")
    assert donor.id in [u.id for u in donors]
    assert ngo.id not in [u.id for u in donors]
    ngos = list_all_users(admin.id, role="ngo")
    assert ngo.id in [u.id for u in ngos]

    with pytest.raises(AdminValidationError):
        list_all_users(admin.id, role="invalid")

    filtered_donations = list_all_donations(
        admin.id, status="partially_allocated", category="cooked_meals"
    )
    assert donation.id in [d.id for d in filtered_donations]
    other_status = list_all_donations(admin.id, status="cancelled")
    assert donation.id not in [d.id for d in other_status]
    with pytest.raises(AdminValidationError):
        list_all_donations(admin.id, status="invalid")
    with pytest.raises(AdminValidationError):
        list_all_donations(admin.id, category="invalid")

    filtered_allocs = list_all_allocations(admin.id, status="accepted")
    assert alloc.id in [a.id for a in filtered_allocs]
    with pytest.raises(AdminValidationError):
        list_all_allocations(admin.id, status="invalid")


def test_ngo_dashboard_stats_are_scoped_to_the_ngo(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts)
    other_ngo = _ngo(test_accounts)
    approve_ngo(admin.id, ngo.id)
    approve_ngo(admin.id, other_ngo.id)
    donation = _donation(donor.id, quantity=50)
    accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=20)

    stats = get_ngo_dashboard_stats(ngo.id)
    assert stats["total_accepted"] == 1
    assert stats["open_capacity"] == 100.0 - 20.0
    assert stats["is_accepting"] is True
    assert stats["verification_status"] == "verified"

    other_stats = get_ngo_dashboard_stats(other_ngo.id)
    assert other_stats["total_accepted"] == 0

    with pytest.raises(AdminPermissionError):
        get_ngo_dashboard_stats(donor.id)


def test_update_ngo_profile_validates_and_restricts_roles(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts)

    profile = update_ngo_profile(
        ngo.id,
        city="Mumbai",
        service_area_km=30,
        daily_capacity_portions=150,
        is_accepting=False,
    )
    assert profile.city == "Mumbai"
    assert profile.service_area_km == Decimal("30.00")
    assert profile.daily_capacity_portions == Decimal("150.00")
    assert profile.is_accepting is False

    with pytest.raises(AdminValidationError):
        update_ngo_profile(ngo.id, latitude=120)
    with pytest.raises(AdminValidationError):
        update_ngo_profile(ngo.id, longitude=200)
    with pytest.raises(AdminValidationError):
        update_ngo_profile(ngo.id, service_area_km=500)
    with pytest.raises(AdminValidationError):
        update_ngo_profile(ngo.id, daily_capacity_portions=0)
    with pytest.raises(AdminValidationError):
        update_ngo_profile(ngo.id, organization_name="  ")

    with pytest.raises(AdminPermissionError):
        update_ngo_profile(donor.id, city="Pune")
    with pytest.raises(AdminPermissionError):
        update_ngo_profile(admin.id, city="Pune")


def test_update_ngo_profile_only_changes_target_and_keeps_verification(test_accounts):
    admin = _admin(test_accounts)
    ngo = _ngo(test_accounts)
    other_ngo = _ngo(test_accounts)
    approve_ngo(admin.id, ngo.id)

    updated = update_ngo_profile(
        ngo.id, city="Nagpur", is_accepting=False
    )
    assert updated.city == "Nagpur"
    assert updated.is_accepting is False
    assert updated.verification_status == "verified"

    with get_session() as session:
        from database.models import NgoProfile

        other = session.scalar(
            select(NgoProfile).where(NgoProfile.user_id == other_ngo.id)
        )
        assert other.city == "Pune"
        assert other.is_accepting is True
        assert other.verification_status == "pending"
