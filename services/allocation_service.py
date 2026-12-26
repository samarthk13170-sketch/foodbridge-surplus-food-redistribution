"""Allocation services for FoodBridge NGOs and administrators.

Rules:
- Only a verified NGO can accept a donation.
- A donation can be accepted by multiple NGOs; total allocated quantity
  never exceeds donation.quantity_total.
- Concurrency protection uses SELECT ... FOR UPDATE on the donation row
  and the database trigger check_allocation_within_donation.
- Partial allocations are allowed (quantity <= remaining).
- Status transitions:
    accepted -> pickup_scheduled -> collected -> distributed
    accepted / pickup_scheduled -> cancelled (NGO or donor or admin)
    accepted / pickup_scheduled -> expired (system sweep)
- Donations with no remaining quantity become fully_allocated.
- NGOs cannot schedule pickup past the donation last consumption time.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from algorithms.distance import haversine_km
from database.db import get_session
from database.models import Allocation, Donation, StatusHistory, User
from services.auth_service import ValidationError as AuthValidationError
from services.donation_service import (
    CANCELLABLE_STATUSES,
    DONATION_STATUSES,
    DonationError,
    DonationNotFoundError,
    DonationPermissionError,
    DonationStateError,
    DonationValidationError,
    HOLDING_ALLOCATION_STATUSES,
    OPEN_STATUSES,
    STATUS_LABELS,
)
from services.donation_service import _compute_status as _donation_compute_status
from services.donation_service import _now as _now_utc
from services.donation_service import UNIT_LABELS
from services.notification_service import send_notification_safely
from utils.i18n import get_language, t, tf
from utils.time_utils import format_ist, to_utc

NGO_ACTIVE_ALLOCATION_STATUSES = ("accepted", "pickup_scheduled", "collected", "distributed")
ALLOCATION_STATUS_LABELS = {
    "accepted": "Accepted",
    "pickup_scheduled": "Pickup scheduled",
    "collected": "Collected",
    "distributed": "Distributed",
    "cancelled": "Cancelled",
    "expired": "Expired",
}


def _translated_status(status: str) -> str:
    if get_language() == "en":
        return status
    return t(ALLOCATION_STATUS_LABELS.get(status, status)).lower()


def _translated_unit(unit: str) -> str:
    if get_language() == "en":
        return unit
    return t(UNIT_LABELS.get(unit, unit))


NGO_OPEN_ALLOCATION_STATUSES = ("accepted", "pickup_scheduled")

MAX_PICKUP_FUTURE_DAYS = 30


class AllocationError(DonationError):
    """Base error for allocation operations."""


class AllocationValidationError(AllocationError):
    """An allocation field is missing or not valid."""


class AllocationPermissionError(AllocationError):
    """The signed-in user is not allowed to do this action."""


class AllocationStateError(AllocationError):
    """The allocation status does not allow this action."""


class AllocationNotFoundError(AllocationError):
    """The allocation does not exist or belongs to another NGO."""




# ---------------------------------------------------------------------------
# Donation discovery (for verified NGOs)
# ---------------------------------------------------------------------------
def list_available_donations(
    ngo_id,
    *,
    category=None,
    food_type=None,
    min_quantity=None,
    max_distance_km=None,
):
    """Return donations available for allocation by a verified NGO."""
    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        profile = ngo.ngo_profile

        from services.donation_service import CATEGORIES, FOOD_TYPES

        if category is not None and category not in CATEGORIES:
            raise AllocationValidationError(t("Select a valid food category filter."))
        if food_type is not None and food_type not in FOOD_TYPES:
            raise AllocationValidationError(t("Select a valid food type filter."))

        statement = select(Donation).where(
            Donation.status.in_(("available", "partially_allocated")),
            Donation.last_consumption_time > _now(),
            Donation.quantity_remaining > 0,
        )
        if category is not None:
            statement = statement.where(Donation.category == category)
        if food_type is not None:
            statement = statement.where(Donation.food_type == food_type)
        if min_quantity is not None:
            statement = statement.where(Donation.quantity_remaining >= min_quantity)

        statement = statement.order_by(Donation.last_consumption_time.asc(), Donation.created_at.desc())
        donations = list(session.scalars(statement).all())

        if max_distance_km is not None:
            filtered = []
            for d in donations:
                dist = haversine_km(
                    profile.latitude, profile.longitude,
                    d.pickup_latitude, d.pickup_longitude,
                )
                if dist <= max_distance_km:
                    filtered.append(d)
            donations = filtered

        return donations


def get_donation_for_ngo(donation_id, ngo_id):
    """Return a donation that an NGO can view. Raise if not found or not available."""
    with get_session() as session:
        _lock_ngo(session, ngo_id)
        donation = session.scalar(
            select(Donation).where(Donation.id == donation_id)
        )
        if donation is None:
            raise DonationNotFoundError(t("Donation not found."))
        return donation


def get_ngo_open_capacity(ngo_id):
    """Return the remaining daily capacity for an NGO."""
    with get_session() as session:
        _lock_ngo(session, ngo_id)
        return _ngo_open_capacity(session, ngo_id)


# ---------------------------------------------------------------------------
# Donation acceptance (with concurrency protection)
# ---------------------------------------------------------------------------
def accept_donation(
    *,
    ngo_id,
    donation_id,
    quantity,
    portions=None,
):
    """Accept a full or partial quantity of a donation by a verified NGO."""
    quantity = _parse_quantity(quantity, "Quantity")
    if portions is not None and (isinstance(portions, str) and not portions.strip()):
        portions = None
    if portions is not None:
        portions = _parse_quantity(portions, "Estimated portions")

    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        profile = ngo.ngo_profile
        if not profile.is_accepting:
            raise AllocationPermissionError(
                t("Your NGO is not currently accepting donations.")
            )
        donation = _lock_donation(session, donation_id)

        # Check remaining capacity.
        remaining_capacity = _ngo_open_capacity(session, ngo_id)
        if remaining_capacity <= 0:
            raise AllocationPermissionError(
                t("Your NGO has no remaining daily capacity.")
            )

        # Check if this NGO already has an active allocation on this donation.
        existing = session.scalar(
            select(Allocation).where(
                Allocation.donation_id == donation_id,
                Allocation.ngo_id == ngo_id,
                Allocation.status.in_(("accepted", "pickup_scheduled", "collected")),
            )
        )
        if existing is not None:
            raise AllocationStateError(
                t("Your NGO already has an active claim on this donation.")
            )

        # Check quantity_remaining.
        allocated = _allocated_quantity(session, donation_id)
        available = Decimal(donation.quantity_total) - allocated
        if quantity > available:
            raise AllocationValidationError(
                tf(
                    "Only {available} {unit} remaining for this donation.",
                    available=available,
                    unit=_translated_unit(donation.unit),
                )
            )

        # Default portions to quantity if not provided.
        if portions is None:
            portions = quantity

        # Check NGO capacity.
        if portions > remaining_capacity:
            raise AllocationPermissionError(
                tf(
                    "This exceeds your remaining daily capacity of {remaining} {unit}.",
                    remaining=remaining_capacity,
                    unit=_translated_unit("portions"),
                )
            )

        # Check travel feasibility (distance).
        dist = haversine_km(
            profile.latitude, profile.longitude,
            donation.pickup_latitude, donation.pickup_longitude,
        )
        if dist > profile.service_area_km:
            raise AllocationPermissionError(
                tf(
                    "This donation is {distance:.1f} km away, beyond your service area of {area} km.",
                    distance=dist,
                    area=profile.service_area_km,
                )
            )

        # Create the allocation.
        allocation = Allocation(
            donation_id=donation.id,
            ngo_id=ngo.id,
            quantity=quantity,
            portions=portions,
            status="accepted",
        )
        session.add(allocation)
        try:
            session.flush()
        except IntegrityError as exc:
            message = str(getattr(exc, "orig", exc)).lower()
            if "unique" in message or "ux_allocations_active" in message:
                raise AllocationStateError(
                    t("Your NGO already has an active claim on this donation.")
                ) from None
            if "allocation exceeds" in message or "check_violation" in message:
                raise AllocationValidationError(
                    t("This donation no longer has enough remaining quantity.")
                ) from None
            raise AllocationError(t("The allocation could not be created.")) from None

        # Update donation remaining quantity and status.
        new_remaining = Decimal(donation.quantity_remaining) - quantity
        donation.quantity_remaining = new_remaining
        allocation_statuses = session.scalars(
            select(Allocation.status).where(Allocation.donation_id == donation.id)
        ).all()
        new_status = _donation_compute_status(
            new_remaining,
            list(allocation_statuses),
        )
        previous_status = donation.status
        donation.status = new_status

        _add_history(
            session,
            "allocation",
            allocation_id=allocation.id,
            previous_status=None,
            new_status="accepted",
            changed_by=ngo.id,
            note=f"NGO accepted {quantity} {donation.unit} of the donation.",
        )
        if new_status != previous_status:
            _add_history(
                session,
                "donation",
                donation_id=donation.id,
                previous_status=previous_status,
                new_status=new_status,
                changed_by=ngo.id,
                note=f"NGO accepted {quantity} {donation.unit}.",
            )

        # Queue the donor notification. It is sent after this transaction
        # commits so it cannot affect the allocation or wait on row locks.
        notification = {
            "event": "allocation.accepted",
            "user_id": donation.donor_id,
            "title": "Donation allocated",
            "message": f"An NGO has accepted {quantity} {donation.unit} of your donation.",
            "notification_type": "allocation",
            "donation_id": donation.id,
            "allocation_id": allocation.id,
        }

        session.flush()
        result = allocation

    send_notification_safely(**notification)
    return result


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Pickup management
# ---------------------------------------------------------------------------
def list_ngo_allocations(ngo_id, *, status=None):
    """Return allocations owned by an NGO, newest first."""
    with get_session() as session:
        _lock_ngo(session, ngo_id)
        statement = select(Allocation).where(Allocation.ngo_id == ngo_id)
        if status is not None:
            if status not in ("accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"):
                raise AllocationValidationError(
                    t("Select a valid allocation status filter.")
                )
            statement = statement.where(Allocation.status == status)
        statement = statement.order_by(Allocation.created_at.desc(), Allocation.id.desc())
        return list(session.scalars(statement).all())


def get_allocation(allocation_id, ngo_id):
    """Return one allocation owned by the NGO. Raise if missing or not owned."""
    with get_session() as session:
        _lock_ngo(session, ngo_id)
        allocation = session.scalar(
            select(Allocation).where(
                Allocation.id == allocation_id, Allocation.ngo_id == ngo_id
            )
        )
        if allocation is None:
            raise AllocationNotFoundError(t("Allocation not found."))
        return allocation


def schedule_pickup(allocation_id, ngo_id, scheduled_at):
    """Schedule a pickup for an accepted allocation."""
    if scheduled_at is None:
        raise AllocationValidationError(t("Pickup date and time is required."))
    if not isinstance(scheduled_at, datetime):
        raise AllocationValidationError(
            t("Pickup date and time must be a valid date and time.")
        )
    # Naive values are user-entered IST wall-clock time. Convert to UTC.
    scheduled_utc = to_utc(scheduled_at)
    now = _now()
    if scheduled_utc <= now:
        raise AllocationValidationError(t("Pickup time must be in the future."))

    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        allocation = _get_owned_allocation(session, allocation_id, ngo_id)
        if allocation.status != "accepted":
            raise AllocationStateError(
                tf(
                    "This allocation is {status} and cannot be scheduled.",
                    status=_translated_status(allocation.status),
                )
            )

        donation = session.scalar(
            select(Donation).where(Donation.id == allocation.donation_id).with_for_update()
        )
        if donation is None:
            raise DonationNotFoundError(t("Donation not found."))
        if scheduled_utc > donation.last_consumption_time:
            raise AllocationValidationError(
                t("Pickup must be scheduled before the donation's last consumption time.")
            )

        previous = allocation.status
        allocation.status = "pickup_scheduled"
        allocation.pickup_scheduled_at = scheduled_utc
        session.flush()

        _add_history(
            session,
            "allocation",
            allocation_id=allocation.id,
            previous_status=previous,
            new_status="pickup_scheduled",
            changed_by=ngo.id,
            note=f"Pickup scheduled for {_format_time(scheduled_utc)}.",
        )

        # Queue the donor notification. It is sent after this transaction
        # commits so it cannot affect the update or wait on row locks.
        notification = {
            "event": "allocation.pickup_scheduled",
            "user_id": donation.donor_id,
            "title": "Pickup scheduled",
            "message": f"Pickup has been scheduled for your donation at {_format_time(scheduled_utc)}.",
            "notification_type": "pickup",
            "donation_id": donation.id,
            "allocation_id": allocation.id,
        }
        result = allocation

    send_notification_safely(**notification)
    return result


def mark_collected(allocation_id, ngo_id, actual_collected_quantity=None):
    """Mark an allocation as collected. Record actual collected quantity if provided."""
    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        allocation = _get_owned_allocation(session, allocation_id, ngo_id)
        if allocation.status != "pickup_scheduled":
            raise AllocationStateError(
                tf(
                    "This allocation is {status} and cannot be marked collected.",
                    status=_translated_status(allocation.status),
                )
            )

        donor_id = session.scalar(
            select(Donation.donor_id).where(Donation.id == allocation.donation_id)
        )

        original_quantity = Decimal(allocation.quantity)
        collected_qty = None
        if actual_collected_quantity is not None:
            try:
                collected_qty = Decimal(str(actual_collected_quantity)).quantize(Decimal("0.01"))
            except (InvalidOperation, ValueError):
                raise AllocationValidationError(
                    t("Collected quantity must be a number.")
                ) from None
            if collected_qty <= 0:
                raise AllocationValidationError(
                    t("Collected quantity must be greater than zero.")
                )
            if collected_qty > original_quantity:
                raise AllocationValidationError(
                    tf(
                        "Collected quantity cannot exceed the accepted quantity of {quantity}.",
                        quantity=original_quantity,
                    )
                )
            allocation.quantity = collected_qty

        previous = allocation.status
        allocation.status = "collected"
        allocation.pickup_completed_at = _now()
        session.flush()

        # Return any uncollected difference to the donation.
        if collected_qty is not None and collected_qty < original_quantity:
            donation = session.scalar(
                select(Donation).where(Donation.id == allocation.donation_id).with_for_update()
            )
            if donation is not None:
                released = original_quantity - collected_qty
                new_remaining = Decimal(donation.quantity_remaining) + released
                if new_remaining > Decimal(donation.quantity_total):
                    new_remaining = Decimal(donation.quantity_total)
                donation.quantity_remaining = new_remaining
                all_statuses = session.scalars(
                    select(Allocation.status).where(Allocation.donation_id == donation.id)
                ).all()
                new_donation_status = _donation_compute_status(
                    new_remaining, list(all_statuses)
                )
                if new_donation_status != donation.status:
                    prev_donation = donation.status
                    donation.status = new_donation_status
                    _add_history(
                        session,
                        "donation",
                        donation_id=donation.id,
                        previous_status=prev_donation,
                        new_status=new_donation_status,
                        changed_by=ngo.id,
                        note=f"Uncollected quantity ({released}) returned to the donation.",
                    )

        _add_history(
            session,
            "allocation",
            allocation_id=allocation.id,
            previous_status=previous,
            new_status="collected",
            changed_by=ngo.id,
            note="Food collected by NGO.",
        )

        notification = None
        if donor_id is not None:
            notification = {
                "event": "allocation.collected",
                "user_id": donor_id,
                "title": "Food collected",
                "message": "Your donation food has been collected by an NGO.",
                "notification_type": "allocation",
                "donation_id": allocation.donation_id,
                "allocation_id": allocation.id,
            }
        result = allocation

    if notification is not None:
        send_notification_safely(**notification)
    return result


def mark_distributed(allocation_id, ngo_id):
    """Mark an allocation as distributed. Updates donation status if all allocations are distributed."""
    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        allocation = _get_owned_allocation(session, allocation_id, ngo_id)
        if allocation.status != "collected":
            raise AllocationStateError(
                tf(
                    "This allocation is {status} and cannot be marked distributed.",
                    status=_translated_status(allocation.status),
                )
            )

        previous = allocation.status
        allocation.status = "distributed"
        allocation.distributed_at = _now()
        session.flush()

        # Check if all non-cancelled allocations for this donation are distributed.
        donation = session.scalar(
            select(Donation).where(Donation.id == allocation.donation_id).with_for_update()
        )
        if donation is not None:
            all_statuses = session.scalars(
                select(Allocation.status).where(Allocation.donation_id == donation.id)
            ).all()
            new_donation_status = _donation_compute_status(
                Decimal(donation.quantity_remaining), list(all_statuses)
            )
            if new_donation_status != donation.status:
                prev_donation = donation.status
                donation.status = new_donation_status
                _add_history(
                    session,
                    "donation",
                    donation_id=donation.id,
                    previous_status=prev_donation,
                    new_status=new_donation_status,
                    changed_by=ngo.id,
                    note="Allocation distributed.",
                )

        _add_history(
            session,
            "allocation",
            allocation_id=allocation.id,
            previous_status=previous,
            new_status="distributed",
            changed_by=ngo.id,
            note="Food distributed.",
        )

        notification = None
        if donation is not None:
            notification = {
                "event": "allocation.distributed",
                "user_id": donation.donor_id,
                "title": "Food distributed",
                "message": "Your donation food has been distributed to recipients.",
                "notification_type": "allocation",
                "donation_id": donation.id,
                "allocation_id": allocation.id,
            }
        result = allocation

    if notification is not None:
        send_notification_safely(**notification)
    return result


def cancel_allocation(allocation_id, ngo_id, reason):
    """Cancel an allocation by the NGO. Returns quantity to the donation."""
    reason_clean = _clean_text(reason, "Cancellation reason", required=True, min_len=3, max_len=500)
    assert reason_clean is not None

    with get_session() as session:
        ngo = _lock_ngo(session, ngo_id)
        allocation = _get_owned_allocation(session, allocation_id, ngo_id)
        if allocation.status not in ("accepted", "pickup_scheduled"):
            raise AllocationStateError(
                tf(
                    "This allocation is {status} and cannot be cancelled.",
                    status=_translated_status(allocation.status),
                )
            )

        previous = allocation.status
        allocation.status = "cancelled"
        allocation.cancelled_at = _now()
        allocation.cancellation_reason = reason_clean
        session.flush()

        # Return quantity to donation.
        donation = session.scalar(
            select(Donation).where(Donation.id == allocation.donation_id).with_for_update()
        )
        if donation is not None:
            new_remaining = Decimal(donation.quantity_remaining) + Decimal(allocation.quantity)
            donation.quantity_remaining = min(new_remaining, Decimal(donation.quantity_total))
            all_statuses = session.scalars(
                select(Allocation.status).where(Allocation.donation_id == donation.id)
            ).all()
            non_cancelled = [s for s in all_statuses if s != "cancelled"]
            new_donation_status = _donation_compute_status(
                donation.quantity_remaining,
                list(non_cancelled),
            )
            prev_donation = donation.status
            donation.status = new_donation_status
            if new_donation_status != prev_donation:
                _add_history(
                    session,
                    "donation",
                    donation_id=donation.id,
                    previous_status=prev_donation,
                    new_status=new_donation_status,
                    changed_by=ngo.id,
                    note="Allocation cancelled by NGO; quantity returned.",
                )

        _add_history(
            session,
            "allocation",
            allocation_id=allocation.id,
            previous_status=previous,
            new_status="cancelled",
            changed_by=ngo.id,
            note=f"Allocation cancelled by NGO: {reason_clean}",
        )

        # Queue the donor notification. It is sent after this transaction
        # commits so it cannot affect the cancellation or wait on row locks.
        notification = None
        if donation is not None:
            notification = {
                "event": "allocation.cancelled",
                "user_id": donation.donor_id,
                "title": "Allocation cancelled",
                "message": f"An NGO has cancelled their allocation: {reason_clean}",
                "notification_type": "allocation",
                "donation_id": donation.id,
                "allocation_id": allocation.id,
            }
        result = allocation

    if notification is not None:
        send_notification_safely(**notification)
    return result


def _format_time(value):
    return format_ist(value)


def _clean_text(value, field, *, required=False, min_len=0, max_len=None):
    cleaned = "" if value is None else str(value).strip()
    if not cleaned:
        if required:
            raise AllocationValidationError(
                tf("{field} is required.", field=t(field))
            )
        return None
    if len(cleaned) < min_len:
        raise AllocationValidationError(
            tf(
                "{field} must be at least {min_len} characters long.",
                field=t(field),
                min_len=min_len,
            )
        )
    if max_len is not None and len(cleaned) > max_len:
        raise AllocationValidationError(
            tf(
                "{field} must be {max_len} characters or fewer.",
                field=t(field),
                max_len=max_len,
            )
        )
    return cleaned


def _parse_quantity(value, field):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise AllocationValidationError(tf("{field} is required.", field=t(field)))
    try:
        number = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise AllocationValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not number.is_finite() or number <= 0:
        raise AllocationValidationError(
            tf("{field} must be greater than zero.", field=t(field))
        )
    if number > Decimal("9999999.99"):
        raise AllocationValidationError(
            tf(
                "{field} must be {maximum} or less.",
                field=t(field),
                maximum=Decimal("9999999.99"),
            )
        )
    return number


def _lock_ngo(session, ngo_id):
    user = session.scalar(
        select(User).where(User.id == ngo_id).with_for_update()
    )
    if user is None or user.role != "ngo" or not user.is_active:
        raise AllocationPermissionError(
            t("Only an active NGO account can manage allocations.")
        )
    profile = user.ngo_profile
    if profile is None or profile.verification_status != "verified":
        raise AllocationPermissionError(
            t("Your NGO must be verified before you can accept donations.")
        )
    return user


def _lock_donation(session, donation_id):
    donation = session.scalar(
        select(Donation).where(Donation.id == donation_id).with_for_update()
    )
    if donation is None:
        raise DonationNotFoundError(t("Donation not found."))
    if donation.status not in ("available", "partially_allocated", "fully_allocated"):
        raise DonationStateError(
            t("This donation is no longer available for allocation.")
        )
    if donation.last_consumption_time <= _now():
        raise DonationStateError(
            t("This donation has passed its last consumption time.")
        )
    return donation


def _get_owned_allocation(session, allocation_id, ngo_id):
    allocation = session.scalar(
        select(Allocation)
        .where(Allocation.id == allocation_id, Allocation.ngo_id == ngo_id)
        .with_for_update()
    )
    if allocation is None:
        raise AllocationNotFoundError(t("Allocation not found."))
    return allocation


def _allocated_quantity(session, donation_id):
    total = session.scalar(
        select(func.coalesce(func.sum(Allocation.quantity), 0)).where(
            Allocation.donation_id == donation_id,
            Allocation.status.in_(HOLDING_ALLOCATION_STATUSES),
        )
    )
    return Decimal(total or 0).quantize(Decimal("0.01"))


def _ngo_open_capacity(session, ngo_id):
    profile = session.scalar(
        select(User).where(User.id == ngo_id)
    ).ngo_profile
    used = session.scalar(
        select(func.coalesce(func.sum(Allocation.portions), 0)).where(
            Allocation.ngo_id == ngo_id,
            Allocation.status.in_(("accepted", "pickup_scheduled")),
        )
    )
    used = Decimal(used or 0).quantize(Decimal("0.01"))
    capacity = Decimal(profile.daily_capacity_portions)
    return capacity - used


def _add_history(session, entity_type, donation_id=None, allocation_id=None,
                 user_id=None, previous_status=None, new_status="", changed_by=None, note=""):
    session.add(
        StatusHistory(
            entity_type=entity_type,
            donation_id=donation_id,
            allocation_id=allocation_id,
            user_id=user_id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            note=note,
        )
    )
