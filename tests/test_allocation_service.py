"""Stage 4 tests for NGO allocation, pickup and concurrency rules."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from database.db import get_session
from database.models import Allocation, Donation, StatusHistory
from database.seed import seed_admin
from services.admin_service import approve_ngo, update_ngo_profile
from services.allocation_service import (
    AllocationNotFoundError,
    AllocationPermissionError,
    AllocationStateError,
    AllocationValidationError,
    accept_donation,
    cancel_allocation,
    get_allocation,
    list_available_donations,
    list_ngo_allocations,
    mark_collected,
    mark_distributed,
    schedule_pickup,
)
from services.auth_service import register_donor, register_ngo
from services.donation_service import create_donation, get_donation
from utils.time_utils import IST, to_utc
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _admin(test_accounts):
    email = make_test_email("adminalloc")
    test_accounts.append(email)
    admin, _ = seed_admin(email, "Allocation Admin", "AdminPass123")
    return admin


def _donor(test_accounts):
    email = make_test_email("donoralloc")
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _ngo(test_accounts, *, verified=True, admin=None, **overrides):
    email = make_test_email("ngoalloc")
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
        "food_name": "Test meals",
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


def _holding_quantity(donation_id):
    with get_session() as session:
        total = session.scalar(
            select(func.coalesce(func.sum(Allocation.quantity), 0)).where(
                Allocation.donation_id == donation_id,
                Allocation.status.in_(
                    ("accepted", "pickup_scheduled", "collected", "distributed")
                ),
            )
        )
        return Decimal(total or 0)


def test_unverified_and_non_ngo_users_cannot_accept(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    pending_ngo = _ngo(test_accounts, verified=False)
    donation = _donation(donor.id, quantity=10)

    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=pending_ngo.id, donation_id=donation.id, quantity=5)
    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=donor.id, donation_id=donation.id, quantity=5)
    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=admin.id, donation_id=donation.id, quantity=5)

    saved = get_donation(donation.id, donor.id)
    assert saved.status == "available"
    assert saved.quantity_remaining == Decimal("10.00")


def test_full_and_partial_acceptance_updates_amounts_and_history(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)

    first = accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=40)
    assert first.status == "accepted"
    saved = get_donation(donation.id, donor.id)
    assert saved.status == "partially_allocated"
    assert saved.quantity_remaining == Decimal("60.00")

    second = accept_donation(ngo_id=ngo2.id, donation_id=donation.id, quantity=60)
    assert second.status == "accepted"
    saved = get_donation(donation.id, donor.id)
    assert saved.status == "fully_allocated"
    assert saved.quantity_remaining == Decimal("0.00")

    # Over-allocation on a fully allocated donation is rejected.
    ngo3 = _ngo(test_accounts, admin=admin)
    with pytest.raises((AllocationValidationError, AllocationPermissionError)):
        accept_donation(ngo_id=ngo3.id, donation_id=donation.id, quantity=1)

    with get_session() as session:
        history = session.scalars(
            select(StatusHistory).where(
                StatusHistory.donation_id == donation.id,
                StatusHistory.new_status == "partially_allocated",
            )
        ).all()
        assert history
        alloc_history = session.scalars(
            select(StatusHistory).where(StatusHistory.allocation_id == first.id)
        ).all()
        assert len(alloc_history) >= 1


def test_over_allocation_and_duplicate_claim_are_rejected(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)

    accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=60)
    with pytest.raises(AllocationValidationError):
        accept_donation(ngo_id=ngo2.id, donation_id=donation.id, quantity=50)
    with pytest.raises(AllocationStateError):
        accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=10)

    saved = get_donation(donation.id, donor.id)
    assert saved.quantity_remaining == Decimal("40.00")
    assert saved.status == "partially_allocated"


def test_concurrent_acceptance_cannot_over_allocate(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)

    barrier = threading.Barrier(2)

    def _worker(ngo_id):
        barrier.wait(timeout=30)
        try:
            accept_donation(ngo_id=ngo_id, donation_id=donation.id, quantity=60)
            return "ok"
        except Exception as exc:  # noqa: BLE001 - captured for assertion
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_worker, [ngo1.id, ngo2.id]))

    successes = [r for r in results if r == "ok"]
    failures = [r for r in results if r != "ok"]
    assert len(successes) == 1, results
    assert len(failures) == 1, results
    assert isinstance(
        failures[0],
        (AllocationValidationError, AllocationStateError, AllocationPermissionError),
    )

    reserved = _holding_quantity(donation.id)
    assert reserved == Decimal("60.00")
    assert reserved <= Decimal("100.00")
    saved = get_donation(donation.id, donor.id)
    assert saved.quantity_remaining == Decimal("40.00")


def test_daily_capacity_and_service_area_restrictions(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    small_ngo = _ngo(test_accounts, admin=admin, daily_capacity_portions=10)
    near_ngo = _ngo(test_accounts, admin=admin, service_area_km=5)
    donation = _donation(donor.id, quantity=100)

    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=small_ngo.id, donation_id=donation.id, quantity=20)

    far_donation = _donation(
        donor.id,
        quantity=20,
        pickup_latitude=19.5,
        pickup_longitude=74.5,
    )
    with pytest.raises(AllocationPermissionError):
        accept_donation(ngo_id=near_ngo.id, donation_id=far_donation.id, quantity=5)

    assert get_donation(donation.id, donor.id).status == "available"
    assert get_donation(far_donation.id, donor.id).status == "available"


def test_ngo_can_only_manage_own_allocations(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo1 = _ngo(test_accounts, admin=admin)
    ngo2 = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=50)

    alloc = accept_donation(ngo_id=ngo1.id, donation_id=donation.id, quantity=10)

    with pytest.raises(AllocationNotFoundError):
        get_allocation(alloc.id, ngo2.id)
    with pytest.raises(AllocationNotFoundError):
        schedule_pickup(alloc.id, ngo2.id, _now() + timedelta(hours=1))
    with pytest.raises(AllocationNotFoundError):
        mark_collected(alloc.id, ngo2.id)
    with pytest.raises(AllocationNotFoundError):
        cancel_allocation(alloc.id, ngo2.id, "Not mine")

    assert list_ngo_allocations(ngo2.id) == []
    assert [a.id for a in list_ngo_allocations(ngo1.id)] == [alloc.id]

    available = list_available_donations(ngo2.id)
    assert donation.id in [d.id for d in available]


def test_pickup_transitions_and_time_validation(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)

    with pytest.raises(AllocationValidationError):
        schedule_pickup(alloc.id, ngo.id, _now() - timedelta(hours=1))
    with pytest.raises(AllocationValidationError):
        schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=500))

    pickup_time = _now() + timedelta(hours=2)
    scheduled = schedule_pickup(alloc.id, ngo.id, pickup_time)
    assert scheduled.status == "pickup_scheduled"
    assert scheduled.pickup_scheduled_at is not None

    with pytest.raises(AllocationStateError):
        schedule_pickup(alloc.id, ngo.id, pickup_time + timedelta(hours=1))

    collected = mark_collected(alloc.id, ngo.id)
    assert collected.status == "collected"
    assert collected.pickup_completed_at is not None

    with pytest.raises(AllocationStateError):
        mark_collected(alloc.id, ngo.id)


def test_schedule_pickup_treats_naive_time_as_ist(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)

    now_ist = datetime.now(IST).replace(tzinfo=None, microsecond=0)
    pickup = now_ist + timedelta(hours=2)
    scheduled = schedule_pickup(alloc.id, ngo.id, pickup)
    assert scheduled.pickup_scheduled_at == to_utc(pickup)


def test_unverified_ngo_cannot_list_or_manage_allocations(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    verified_ngo = _ngo(test_accounts, admin=admin)
    pending_ngo = _ngo(test_accounts, verified=False)
    donation = _donation(donor.id, quantity=20)
    alloc = accept_donation(
        ngo_id=verified_ngo.id, donation_id=donation.id, quantity=5
    )

    with pytest.raises(AllocationPermissionError):
        list_available_donations(pending_ngo.id)
    with pytest.raises(AllocationPermissionError):
        list_ngo_allocations(pending_ngo.id)
    with pytest.raises(AllocationPermissionError):
        get_allocation(alloc.id, pending_ngo.id)
    with pytest.raises(AllocationPermissionError):
        list_available_donations(donor.id)


def test_collection_quantity_rules_and_distribution(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=40)

    # Cannot collect before pickup is scheduled.
    with pytest.raises(AllocationStateError):
        mark_collected(alloc.id, ngo.id)
    # Cannot distribute before collection.
    with pytest.raises(AllocationStateError):
        mark_distributed(alloc.id, ngo.id)

    schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=1))
    with pytest.raises(AllocationValidationError):
        mark_collected(alloc.id, ngo.id, actual_collected_quantity=45)

    collected = mark_collected(alloc.id, ngo.id, actual_collected_quantity=15)
    assert collected.quantity == Decimal("15.00")
    saved = get_donation(donation.id, donor.id)
    assert saved.quantity_remaining == Decimal("85.00")
    assert _holding_quantity(donation.id) == Decimal("15.00")

    distributed = mark_distributed(alloc.id, ngo.id)
    assert distributed.status == "distributed"
    assert distributed.distributed_at is not None
    saved = get_donation(donation.id, donor.id)
    # The distributed allocation no longer holds quantity and 85 remain free.
    assert saved.status == "available"
    assert saved.quantity_remaining == Decimal("85.00")


def test_distribution_marks_donation_distributed_when_complete(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=10)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)
    assert get_donation(donation.id, donor.id).status == "fully_allocated"

    schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=1))
    mark_collected(alloc.id, ngo.id)
    mark_distributed(alloc.id, ngo.id)

    saved = get_donation(donation.id, donor.id)
    assert saved.status == "distributed"
    assert saved.quantity_remaining == Decimal("0.00")


def test_cancel_allocation_requires_reason_and_returns_quantity(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=100)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=30)

    with pytest.raises(AllocationValidationError):
        cancel_allocation(alloc.id, ngo.id, " ")

    cancelled = cancel_allocation(alloc.id, ngo.id, "Vehicle broke down")
    assert cancelled.status == "cancelled"
    assert cancelled.cancellation_reason == "Vehicle broke down"
    assert cancelled.cancelled_at is not None

    saved = get_donation(donation.id, donor.id)
    assert saved.quantity_remaining == Decimal("100.00")
    assert saved.status == "available"

    # A cancelled claim frees the NGO to claim the same donation again.
    again = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)
    assert again.status == "accepted"


def test_not_accepting_ngo_can_still_manage_allocations(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=50)
    other_donation = _donation(donor.id, quantity=50)
    alloc = accept_donation(ngo_id=ngo.id, donation_id=donation.id, quantity=10)

    update_ngo_profile(ngo.id, is_accepting=False)

    # Existing allocations can still be viewed and managed.
    assert [a.id for a in list_ngo_allocations(ngo.id)] == [alloc.id]
    scheduled = schedule_pickup(alloc.id, ngo.id, _now() + timedelta(hours=1))
    assert scheduled.status == "pickup_scheduled"

    # New acceptance is blocked while is_accepting is false.
    with pytest.raises(AllocationPermissionError):
        accept_donation(
            ngo_id=ngo.id, donation_id=other_donation.id, quantity=5
        )
