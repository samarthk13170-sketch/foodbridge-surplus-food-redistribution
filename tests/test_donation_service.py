"""Integration tests for donor donation management (Stage 3).

These tests use the configured Neon database and remove the test accounts and
their donations afterwards through the `test_accounts` fixture.
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from PIL import Image
from sqlalchemy import select

from database.db import get_session
from database.models import Allocation, Donation, StatusHistory
from services.auth_service import register_donor, register_ngo
from utils.time_utils import IST, to_utc
from services.donation_service import (
    DonationNotFoundError,
    DonationPermissionError,
    DonationStateError,
    DonationValidationError,
    can_cancel_donation,
    cancel_donation,
    create_donation,
    expire_overdue_donations,
    get_donation,
    get_status_history,
    list_donations,
    update_donation,
)
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs


def _now() -> datetime:
    return datetime.now(timezone.utc)


def donation_kwargs(**overrides) -> dict:
    now = _now()
    values = {
        "food_name": "Vegetable biryani",
        "category": "cooked_meals",
        "food_type": "vegetarian",
        "quantity": 10,
        "unit": "portions",
        "preparation_time": now - timedelta(hours=1),
        "last_consumption_time": now + timedelta(hours=5),
        "pickup_address": "12 Kitchen Lane, Pune",
        "pickup_latitude": 18.5204,
        "pickup_longitude": 73.8567,
        "storage_instructions": "Keep in a covered container below 5 C.",
        "handling_instructions": "Reheat before serving.",
        "description": "Freshly cooked for an event.",
    }
    values.update(overrides)
    return values


@pytest.fixture
def donor(test_accounts):
    email = make_test_email("donor")
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _create(donor, **overrides) -> Donation:
    return create_donation(donor_id=donor.id, **donation_kwargs(**overrides))


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def test_create_donation_saves_fields_and_history(donor):
    donation = _create(donor)

    assert donation.id is not None
    assert donation.status == "available"
    assert donation.quantity_total == Decimal("10.00")
    assert donation.quantity_remaining == Decimal("10.00")
    assert donation.portions_total == Decimal("10.00")
    assert donation.food_name == "Vegetable biryani"

    history = get_status_history(donation.id, donor.id)
    assert len(history) == 1
    assert history[0].previous_status is None
    assert history[0].new_status == "available"
    assert history[0].changed_by == donor.id


def test_create_and_edit_treat_naive_times_as_ist(donor):
    now_ist = datetime.now(IST).replace(tzinfo=None, microsecond=0)
    prep = now_ist - timedelta(hours=1)
    last = now_ist + timedelta(hours=5)

    donation = _create(
        donor,
        preparation_time=prep,
        last_consumption_time=last,
    )
    assert donation.preparation_time == to_utc(prep)
    assert donation.last_consumption_time == to_utc(last)
    assert donation.last_consumption_time - donation.preparation_time == timedelta(
        hours=6
    )

    updated = update_donation(
        donation.id,
        donor.id,
        **donation_kwargs(preparation_time=prep, last_consumption_time=last),
    )
    assert updated.preparation_time == to_utc(prep)
    assert updated.last_consumption_time == to_utc(last)


def test_create_donation_uses_donor_profile_coordinates_when_missing(donor):
    donation = create_donation(
        donor_id=donor.id,
        **donation_kwargs(pickup_latitude=None, pickup_longitude=None),
    )
    assert donation.pickup_latitude == pytest.approx(18.5204)
    assert donation.pickup_longitude == pytest.approx(73.8567)
    assert donation.contact_name == donor.full_name


def test_create_donation_estimates_portions_for_non_portion_units(donor):
    donation = _create(donor, unit="kg", quantity=5, estimated_portions=20)
    assert donation.portions_total == Decimal("20.00")

    # For portions the portions total always equals the quantity.
    same = _create(donor, unit="portions", quantity=7, estimated_portions=99)
    assert same.portions_total == Decimal("7.00")

    # Without an estimate the quantity value is used.
    fallback = create_donation(
        donor_id=donor.id, **donation_kwargs(unit="boxes", quantity=3)
    )
    assert fallback.portions_total == Decimal("3.00")


def test_create_donation_rejects_invalid_inputs(donor):
    with pytest.raises(DonationValidationError):
        _create(donor, food_name="")
    with pytest.raises(DonationValidationError):
        _create(donor, category="pizza")
    with pytest.raises(DonationValidationError):
        _create(donor, food_type="vegan")
    with pytest.raises(DonationValidationError):
        _create(donor, unit="tonnes")
    with pytest.raises(DonationValidationError):
        _create(donor, quantity=0)
    with pytest.raises(DonationValidationError):
        _create(donor, quantity=-5)
    with pytest.raises(DonationValidationError):
        _create(donor, storage_instructions="")
    with pytest.raises(DonationValidationError):
        _create(donor, pickup_address="")
    with pytest.raises(DonationValidationError):
        _create(donor, pickup_latitude=0, pickup_longitude=0)
    with pytest.raises(DonationValidationError):
        _create(donor, pickup_latitude=120)
    with pytest.raises(DonationValidationError):
        _create(donor, contact_phone="abc")


def test_create_donation_validates_time_window(donor):
    now = _now()
    with pytest.raises(DonationValidationError):
        _create(donor, preparation_time=now + timedelta(hours=1))
    with pytest.raises(DonationValidationError):
        _create(
            donor,
            preparation_time=now - timedelta(hours=1),
            last_consumption_time=now - timedelta(hours=2),
        )
    with pytest.raises(DonationValidationError):
        _create(donor, last_consumption_time=now - timedelta(minutes=1))
    with pytest.raises(DonationValidationError):
        _create(donor, last_consumption_time=None)


def test_only_donors_can_create_donations(test_accounts):
    ngo_email = make_test_email("ngodonation")
    test_accounts.append(ngo_email)
    ngo = register_ngo(**ngo_kwargs(ngo_email))
    with pytest.raises(DonationPermissionError):
        _create(ngo)
    with pytest.raises(DonationPermissionError):
        create_donation(donor_id=999999999, **donation_kwargs())


def test_create_donation_prepares_image(donor):
    buffer = io.BytesIO()
    Image.new("RGB", (2000, 1500), color=(200, 30, 30)).save(buffer, format="PNG")
    raw = buffer.getvalue()

    donation = create_donation(
        donor_id=donor.id,
        **donation_kwargs(),
        image_bytes=raw,
        image_mime_type="image/png",
        image_original_name="biryani.png",
    )
    assert donation.image_data is not None
    assert len(donation.image_data) <= 512000
    assert donation.image_mime_type == "image/jpeg"
    assert donation.image_original_name == "biryani.png"

    with Image.open(io.BytesIO(donation.image_data)) as stored:
        assert stored.width <= 1024
        assert stored.height <= 1024


def test_create_donation_rejects_bad_image(donor):
    with pytest.raises(DonationValidationError):
        create_donation(
            donor_id=donor.id,
            **donation_kwargs(),
            image_bytes=b"not an image",
            image_mime_type="image/png",
        )
    with pytest.raises(DonationValidationError):
        create_donation(
            donor_id=donor.id,
            **donation_kwargs(),
            image_bytes=b"\x89PNG\r\n",
            image_mime_type="application/pdf",
        )


# ---------------------------------------------------------------------------
# Read, ownership and filters
# ---------------------------------------------------------------------------
def test_list_and_filter_own_donations(donor, test_accounts):
    other_email = make_test_email("donorother")
    test_accounts.append(other_email)
    other = register_donor(**donor_kwargs(other_email))

    meals = _create(donor, food_name="Meals", category="cooked_meals")
    bread = _create(donor, food_name="Bread", category="bakery")
    _create(other, food_name="Other donor food", category="bakery")

    all_items = list_donations(donor.id)
    assert {d.id for d in all_items} == {meals.id, bread.id}

    by_category = list_donations(donor.id, category="bakery")
    assert [d.id for d in by_category] == [bread.id]

    by_status = list_donations(donor.id, status="available", category="cooked_meals")
    assert [d.id for d in by_status] == [meals.id]

    assert list_donations(donor.id, status="cancelled") == []
    assert list_donations(donor.id, category="dairy") == []

    with pytest.raises(DonationValidationError):
        list_donations(donor.id, category="not_a_category")
    with pytest.raises(DonationValidationError):
        list_donations(donor.id, status="lost")


def test_donor_cannot_read_or_manage_another_donors_donation(donor, test_accounts):
    other_email = make_test_email("donorother2")
    test_accounts.append(other_email)
    other = register_donor(**donor_kwargs(other_email))

    donation = _create(donor)

    with pytest.raises(DonationNotFoundError):
        get_donation(donation.id, other.id)
    with pytest.raises(DonationNotFoundError):
        get_status_history(donation.id, other.id)
    with pytest.raises(DonationNotFoundError):
        update_donation(donation.id, other.id, **donation_kwargs(food_name="Hacked"))
    with pytest.raises(DonationNotFoundError):
        cancel_donation(donation.id, other.id, "Not mine")

    # The donation is unchanged.
    fresh = get_donation(donation.id, donor.id)
    assert fresh.food_name == "Vegetable biryani"
    assert fresh.status == "available"


# ---------------------------------------------------------------------------
# Edit
# ---------------------------------------------------------------------------
def test_edit_available_donation_updates_fields_and_history(donor):
    donation = _create(donor)
    updated = update_donation(
        donation.id,
        donor.id,
        **donation_kwargs(
            food_name="Paneer biryani",
            category="cooked_meals",
            food_type="non_vegetarian",
            quantity=15,
            unit="kg",
            estimated_portions=30,
            pickup_address="99 New Road, Pune",
        ),
    )
    assert updated.food_name == "Paneer biryani"
    assert updated.food_type == "non_vegetarian"
    assert updated.quantity_total == Decimal("15.00")
    assert updated.quantity_remaining == Decimal("15.00")
    assert updated.unit == "kg"
    assert updated.portions_total == Decimal("30.00")
    assert updated.pickup_address == "99 New Road, Pune"
    assert updated.status == "available"

    history = get_status_history(donation.id, donor.id)
    assert [h.new_status for h in history] == ["available", "available"]
    assert history[-1].previous_status == "available"
    assert "updated" in history[-1].note.lower()


def test_edit_can_remove_image(donor):
    buffer = io.BytesIO()
    Image.new("RGB", (100, 100)).save(buffer, format="JPEG")
    donation = create_donation(
        donor_id=donor.id,
        **donation_kwargs(),
        image_bytes=buffer.getvalue(),
        image_mime_type="image/jpeg",
    )
    assert donation.image_data is not None

    updated = update_donation(donation.id, donor.id, remove_image=True, **donation_kwargs())
    assert updated.image_data is None
    assert updated.image_mime_type is None


def test_edit_rejects_invalid_values_and_keeps_original(donor):
    donation = _create(donor)
    with pytest.raises(DonationValidationError):
        update_donation(donation.id, donor.id, **donation_kwargs(quantity=0))
    with pytest.raises(DonationValidationError):
        update_donation(donation.id, donor.id, **donation_kwargs(last_consumption_time=_now()))
    fresh = get_donation(donation.id, donor.id)
    assert fresh.food_name == "Vegetable biryani"
    assert fresh.quantity_total == Decimal("10.00")


def test_edit_blocked_after_collection_or_distribution(donor, test_accounts):
    email = make_test_email("ngoalloc")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))

    collected = _create(donor)
    distributed = _create(donor)

    with get_session() as session:
        session.add(
            Allocation(
                donation_id=collected.id,
                ngo_id=ngo.id,
                quantity=Decimal("4.00"),
                portions=Decimal("4.00"),
                status="collected",
                pickup_completed_at=_now(),
            )
        )
        session.add(
            Allocation(
                donation_id=distributed.id,
                ngo_id=ngo.id,
                quantity=Decimal("10.00"),
                portions=Decimal("10.00"),
                status="distributed",
                pickup_completed_at=_now(),
                distributed_at=_now(),
            )
        )
        collected.status = "partially_allocated"
        collected.quantity_remaining = Decimal("6.00")
        distributed.status = "distributed"
        distributed.quantity_remaining = Decimal("0.00")

    with pytest.raises(DonationStateError):
        update_donation(collected.id, donor.id, **donation_kwargs(food_name="Changed"))
    with pytest.raises(DonationStateError):
        update_donation(distributed.id, donor.id, **donation_kwargs(food_name="Changed"))
    with pytest.raises(DonationStateError):
        cancel_donation(collected.id, donor.id, "Changed my mind")

    assert get_donation(collected.id, donor.id).food_name == "Vegetable biryani"
    assert get_donation(distributed.id, donor.id).food_name == "Vegetable biryani"


def test_edit_partially_allocated_donation_respects_allocated_quantity(
    donor, test_accounts
):
    email = make_test_email("ngoalloc2")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))

    donation = _create(donor)
    with get_session() as session:
        session.add(
            Allocation(
                donation_id=donation.id,
                ngo_id=ngo.id,
                quantity=Decimal("4.00"),
                portions=Decimal("4.00"),
                status="accepted",
            )
        )
        row = session.scalar(select(Donation).where(Donation.id == donation.id))
        row.quantity_remaining = Decimal("6.00")
        row.status = "partially_allocated"

    # Reducing below the allocated quantity is rejected.
    with pytest.raises(DonationValidationError):
        update_donation(donation.id, donor.id, **donation_kwargs(quantity=3))

    # Raising the quantity keeps the allocated amount reserved.
    updated = update_donation(donation.id, donor.id, **donation_kwargs(quantity=12))
    assert updated.quantity_total == Decimal("12.00")
    assert updated.quantity_remaining == Decimal("8.00")
    assert updated.status == "partially_allocated"

    # Setting the total equal to the allocated amount makes it fully allocated.
    full = update_donation(donation.id, donor.id, **donation_kwargs(quantity=4))
    assert full.quantity_remaining == Decimal("0.00")
    assert full.status == "fully_allocated"
    assert can_cancel_donation(full) is False


def test_edit_blocked_for_expired_cancelled_and_other_statuses(donor):
    now = _now()
    expired = _create(donor)
    with get_session() as session:
        row = session.scalar(select(Donation).where(Donation.id == expired.id))
        row.last_consumption_time = now - timedelta(minutes=5)

    with pytest.raises(DonationStateError):
        update_donation(expired.id, donor.id, **donation_kwargs(food_name="Changed"))

    cancelled = _create(donor)
    cancel_donation(cancelled.id, donor.id, "Kept for another use")
    with pytest.raises(DonationStateError):
        update_donation(cancelled.id, donor.id, **donation_kwargs(food_name="Changed"))
    with pytest.raises(DonationStateError):
        cancel_donation(cancelled.id, donor.id, "Again")


# ---------------------------------------------------------------------------
# Cancel
# ---------------------------------------------------------------------------
def test_cancel_available_donation_sets_status_reason_and_history(donor):
    donation = _create(donor)
    cancelled = cancel_donation(donation.id, donor.id, "Food kept for staff meals")

    assert cancelled.status == "cancelled"
    assert cancelled.cancellation_reason == "Food kept for staff meals"

    history = get_status_history(donation.id, donor.id)
    assert [(h.previous_status, h.new_status) for h in history] == [
        (None, "available"),
        ("available", "cancelled"),
    ]
    assert "Food kept for staff meals" in history[-1].note

    # A cancelled donation is not editable.
    with pytest.raises(DonationStateError):
        update_donation(donation.id, donor.id, **donation_kwargs())


def test_cancel_requires_reason(donor):
    donation = _create(donor)
    with pytest.raises(DonationValidationError):
        cancel_donation(donation.id, donor.id, "")
    with pytest.raises(DonationValidationError):
        cancel_donation(donation.id, donor.id, "x")
    assert get_donation(donation.id, donor.id).status == "available"


def test_cancel_partially_allocated_cancels_open_allocations(donor, test_accounts):
    email = make_test_email("ngocancel")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))

    donation = _create(donor)
    with get_session() as session:
        allocation = Allocation(
            donation_id=donation.id,
            ngo_id=ngo.id,
            quantity=Decimal("4.00"),
            portions=Decimal("4.00"),
            status="accepted",
        )
        session.add(allocation)
        row = session.scalar(select(Donation).where(Donation.id == donation.id))
        row.quantity_remaining = Decimal("6.00")
        row.status = "partially_allocated"
        session.flush()
        allocation_id = allocation.id

    cancelled = cancel_donation(donation.id, donor.id, "No longer available")
    assert cancelled.status == "cancelled"

    with get_session() as session:
        allocation = session.get(Allocation, allocation_id)
        assert allocation.status == "cancelled"
        assert allocation.cancelled_at is not None
        assert "No longer available" in allocation.cancellation_reason
        allocation_history = session.scalars(
            select(StatusHistory).where(StatusHistory.allocation_id == allocation_id)
        ).all()
        assert allocation_history[-1].new_status == "cancelled"


def test_cancel_blocked_when_pickup_scheduled(donor, test_accounts):
    email = make_test_email("ngosched")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))

    donation = _create(donor)
    with get_session() as session:
        session.add(
            Allocation(
                donation_id=donation.id,
                ngo_id=ngo.id,
                quantity=Decimal("4.00"),
                portions=Decimal("4.00"),
                status="pickup_scheduled",
                pickup_scheduled_at=_now() + timedelta(hours=1),
            )
        )
        row = session.scalar(select(Donation).where(Donation.id == donation.id))
        row.quantity_remaining = Decimal("6.00")
        row.status = "partially_allocated"

    with pytest.raises(DonationStateError):
        cancel_donation(donation.id, donor.id, "Changed my mind")
    assert get_donation(donation.id, donor.id).status == "partially_allocated"


# ---------------------------------------------------------------------------
# Expiry sweep
# ---------------------------------------------------------------------------
def test_expiry_sweep_marks_overdue_donations_expired(donor):
    overdue = _create(donor)
    fresh = _create(donor)
    with get_session() as session:
        row = session.scalar(select(Donation).where(Donation.id == overdue.id))
        row.last_consumption_time = _now() - timedelta(minutes=10)

    count = expire_overdue_donations(donor.id)
    assert count >= 1
    assert get_donation(overdue.id, donor.id).status == "expired"
    assert get_donation(fresh.id, donor.id).status == "available"

    history = get_status_history(overdue.id, donor.id)
    assert history[-1].new_status == "expired"
    assert history[-1].changed_by is None

    with pytest.raises(DonationStateError):
        cancel_donation(overdue.id, donor.id, "Too late")
