"""Donation management services for FoodBridge donors.

Rules:
- Only an active donor can create a donation.
- A donor can only read, edit or cancel their own donations.
- Donations are never deleted. Cancelling sets status to `cancelled`.
- Lifecycle (existing schema statuses):
    available -> partially_allocated -> fully_allocated -> distributed
    available / partially_allocated / fully_allocated -> cancelled (donor)
    available / partially_allocated / fully_allocated -> expired (time limit)
- A donation with an allocation that is `collected` or `distributed` is locked.
- Quantity edits can never go below the quantity already allocated.
- FoodBridge does not certify food safety. It only stores what the donor
  reports and checks the entered time window.
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.db import get_session
from database.models import Allocation, Donation, NgoProfile, StatusHistory, User
from services.auth_service import normalize_phone
from services.notification_service import send_notification_safely
from utils.i18n import t, tf
from utils.time_utils import to_utc

CATEGORIES = (
    "cooked_meals",
    "bakery",
    "fruits_vegetables",
    "dairy",
    "packaged_food",
    "beverages",
    "other",
)
CATEGORY_LABELS = {
    "cooked_meals": "Cooked meals",
    "bakery": "Bakery",
    "fruits_vegetables": "Fruits and vegetables",
    "dairy": "Dairy",
    "packaged_food": "Packaged food",
    "beverages": "Beverages",
    "other": "Other",
}

FOOD_TYPES = ("vegetarian", "non_vegetarian")
FOOD_TYPE_LABELS = {
    "vegetarian": "Vegetarian",
    "non_vegetarian": "Non-vegetarian",
}

UNITS = ("portions", "kg", "litres", "packets", "boxes", "other")
UNIT_LABELS = {
    "portions": "Portions",
    "kg": "Kilograms (kg)",
    "litres": "Litres",
    "packets": "Packets",
    "boxes": "Boxes",
    "other": "Other",
}

DONATION_STATUSES = (
    "available",
    "partially_allocated",
    "fully_allocated",
    "distributed",
    "expired",
    "cancelled",
)
STATUS_LABELS = {
    "available": "Available",
    "partially_allocated": "Partially allocated",
    "fully_allocated": "Fully allocated",
    "distributed": "Distributed",
    "expired": "Expired",
    "cancelled": "Cancelled",
}

OPEN_STATUSES = ("available", "partially_allocated", "fully_allocated")
EDITABLE_STATUSES = ("available", "partially_allocated")
CANCELLABLE_STATUSES = ("available", "partially_allocated")
ACTIVE_ALLOCATION_STATUSES = ("accepted", "pickup_scheduled", "collected")
HOLDING_ALLOCATION_STATUSES = ("accepted", "pickup_scheduled", "collected", "distributed")
LOCKING_ALLOCATION_STATUSES = ("collected", "distributed")
BLOCKING_CANCEL_ALLOCATION_STATUSES = ("pickup_scheduled", "collected", "distributed")
OPEN_ALLOCATION_STATUSES = ("accepted", "pickup_scheduled")

MAX_QUANTITY = Decimal("9999999.99")
MIN_QUANTITY = Decimal("0.01")
MAX_FUTURE_PREPARATION_MINUTES = 15
HANDLING_FALLBACK = "No special handling instructions provided by the donor."

IMAGE_MIME_TYPES = ("image/jpeg", "image/png", "image/webp")
IMAGE_MAX_BYTES = 512000
IMAGE_MAX_DIMENSION = 1024
IMAGE_MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class DonationError(Exception):
    """Base error for donation operations."""


class DonationValidationError(DonationError):
    """A donation field is missing or not valid."""


class DonationPermissionError(DonationError):
    """The signed-in user is not allowed to do this action."""


class DonationStateError(DonationError):
    """The donation status does not allow this action."""


class DonationNotFoundError(DonationError):
    """The donation does not exist or belongs to another donor."""


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _to_utc(value, field: str) -> datetime:
    """Return a timezone-aware UTC datetime.

    Naive values are user-entered wall-clock time in India Standard Time
    (Asia/Kolkata). Aware values are converted without changing their
    meaning. The result is always timezone-aware UTC for storage.
    """
    if value is None:
        raise DonationValidationError(tf("{field} is required.", field=t(field)))
    if not isinstance(value, datetime):
        raise DonationValidationError(
            tf("{field} must be a valid date and time.", field=t(field))
        )
    return to_utc(value)


def _clean_text(
    value,
    field: str,
    *,
    required: bool = False,
    min_len: int = 0,
    max_len: int | None = None,
) -> str | None:
    cleaned = "" if value is None else str(value).strip()
    if not cleaned:
        if required:
            raise DonationValidationError(
                tf("{field} is required.", field=t(field))
            )
        return None
    if len(cleaned) < min_len:
        raise DonationValidationError(
            tf(
                "{field} must be at least {min_len} characters long.",
                field=t(field),
                min_len=min_len,
            )
        )
    if max_len is not None and len(cleaned) > max_len:
        raise DonationValidationError(
            tf(
                "{field} must be {max_len} characters or fewer.",
                field=t(field),
                max_len=max_len,
            )
        )
    return cleaned


def _parse_quantity(value, field: str) -> Decimal:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise DonationValidationError(tf("{field} is required.", field=t(field)))
    try:
        number = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise DonationValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not number.is_finite() or number < MIN_QUANTITY:
        raise DonationValidationError(
            tf(
                "{field} must be at least {minimum}.",
                field=t(field),
                minimum=MIN_QUANTITY,
            )
        )
    if number > MAX_QUANTITY:
        raise DonationValidationError(
            tf(
                "{field} must be {maximum} or less.",
                field=t(field),
                maximum=MAX_QUANTITY,
            )
        )
    return number


def _parse_coordinate(value, field: str, low: float, high: float) -> float:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise DonationValidationError(tf("{field} is required.", field=t(field)))
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise DonationValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not math.isfinite(number) or not (low <= number <= high):
        raise DonationValidationError(
            tf(
                "{field} must be between {low:g} and {high:g}.",
                field=t(field),
                low=low,
                high=high,
            )
        )
    return number


@dataclass
class _DonationValues:
    food_name: str
    description: str | None
    category: str
    food_type: str
    quantity_total: Decimal
    unit: str
    portions_total: Decimal
    preparation_time: datetime
    last_consumption_time: datetime
    pickup_address: str
    pickup_latitude: float
    pickup_longitude: float
    contact_name: str | None
    contact_phone: str | None
    storage_instructions: str
    handling_instructions: str


def _validate_values(
    *,
    donor: User,
    food_name,
    category,
    food_type,
    quantity,
    unit,
    preparation_time,
    last_consumption_time,
    pickup_address,
    pickup_latitude,
    pickup_longitude,
    storage_instructions,
    description=None,
    estimated_portions=None,
    contact_name=None,
    contact_phone=None,
    handling_instructions=None,
) -> _DonationValues:
    food_name_clean = _clean_text(food_name, "Food name", required=True, max_len=200)
    assert food_name_clean is not None
    description_clean = _clean_text(description, "Description", max_len=2000)

    category_clean = (category or "").strip().lower()
    if category_clean not in CATEGORIES:
        raise DonationValidationError(t("Select a valid food category."))
    food_type_clean = (food_type or "").strip().lower()
    if food_type_clean not in FOOD_TYPES:
        raise DonationValidationError(t("Select vegetarian or non-vegetarian."))
    unit_clean = (unit or "").strip().lower()
    if unit_clean not in UNITS:
        raise DonationValidationError(t("Select a valid unit."))

    quantity_total = _parse_quantity(quantity, "Quantity")
    if unit_clean == "portions":
        portions_total = quantity_total
    elif estimated_portions is None or (
        isinstance(estimated_portions, str) and not estimated_portions.strip()
    ):
        portions_total = quantity_total
    else:
        portions_total = _parse_quantity(estimated_portions, "Estimated meal portions")

    now = _now()
    prep = _to_utc(preparation_time, "Preparation time")
    last = _to_utc(last_consumption_time, "Last consumption time")
    if prep > now + timedelta(minutes=MAX_FUTURE_PREPARATION_MINUTES):
        raise DonationValidationError(
            t(
                "Preparation time cannot be in the future. Enter when the food was prepared."
            )
        )
    if last <= prep:
        raise DonationValidationError(
            t("Last consumption time must be after the preparation time.")
        )
    if last <= now:
        raise DonationValidationError(
            t("Last consumption time must still be in the future for an open donation.")
        )

    pickup_address_clean = _clean_text(pickup_address, "Pickup address", required=True)
    assert pickup_address_clean is not None

    profile = donor.donor_profile
    lat_value = pickup_latitude
    if lat_value is None or (isinstance(lat_value, str) and not lat_value.strip()):
        if profile is None:
            raise DonationValidationError(t("Pickup latitude is required."))
        lat_value = profile.latitude
    lon_value = pickup_longitude
    if lon_value is None or (isinstance(lon_value, str) and not lon_value.strip()):
        if profile is None:
            raise DonationValidationError(t("Pickup longitude is required."))
        lon_value = profile.longitude
    lat = _parse_coordinate(lat_value, "Pickup latitude", -90.0, 90.0)
    lon = _parse_coordinate(lon_value, "Pickup longitude", -180.0, 180.0)
    if lat == 0 and lon == 0:
        raise DonationValidationError(
            t("Enter the real pickup latitude and longitude, not 0, 0.")
        )

    storage_clean = _clean_text(
        storage_instructions, "Storage instructions", required=True, max_len=2000
    )
    assert storage_clean is not None
    handling_clean = (
        _clean_text(handling_instructions, "Handling instructions", max_len=2000)
        or HANDLING_FALLBACK
    )

    contact_name_clean = _clean_text(contact_name, "Contact name", max_len=150)
    try:
        contact_phone_clean = normalize_phone(contact_phone)
    except Exception:
        raise DonationValidationError(
            t("Enter a valid phone number (7 to 15 digits, optional +).")
        ) from None
    if contact_name_clean is None:
        contact_name_clean = donor.full_name
    if contact_phone_clean is None:
        contact_phone_clean = donor.phone

    return _DonationValues(
        food_name=food_name_clean,
        description=description_clean,
        category=category_clean,
        food_type=food_type_clean,
        quantity_total=quantity_total,
        unit=unit_clean,
        portions_total=portions_total,
        preparation_time=prep,
        last_consumption_time=last,
        pickup_address=pickup_address_clean,
        pickup_latitude=lat,
        pickup_longitude=lon,
        contact_name=contact_name_clean,
        contact_phone=contact_phone_clean,
        storage_instructions=storage_clean,
        handling_instructions=handling_clean,
    )


# ---------------------------------------------------------------------------
# Image helper (resize + compress with Pillow, max 512000 bytes)
# ---------------------------------------------------------------------------
def prepare_image(
    file_bytes: bytes | None,
    mime_type: str | None,
    original_name: str | None = None,
) -> tuple[bytes, str, str | None] | None:
    """Resize and compress an uploaded image. Return (data, mime, name) or None."""
    if file_bytes is None:
        return None
    if not isinstance(file_bytes, (bytes, bytearray)) or len(file_bytes) == 0:
        raise DonationValidationError(t("The uploaded image file is empty."))
    if len(file_bytes) > IMAGE_MAX_UPLOAD_BYTES:
        raise DonationValidationError(t("Image is too large. Upload a file up to 10 MB."))
    mime = (mime_type or "").strip().lower()
    if mime not in IMAGE_MIME_TYPES:
        raise DonationValidationError(t("Image must be JPEG, PNG or WebP."))

    try:
        from PIL import Image, ImageOps, UnidentifiedImageError
    except ImportError:  # pragma: no cover - Pillow is a project requirement
        raise DonationValidationError(t("Image upload is not available right now.")) from None

    try:
        with Image.open(io.BytesIO(bytes(file_bytes))) as image:
            image = ImageOps.exif_transpose(image)
            image.load()
            if image.width < 1 or image.height < 1:
                raise DonationValidationError(t("The uploaded image is not valid."))
            image = image.convert("RGB")
            image.thumbnail((IMAGE_MAX_DIMENSION, IMAGE_MAX_DIMENSION))
            for quality in (85, 75, 65, 55, 45, 35, 25):
                buffer = io.BytesIO()
                image.save(buffer, format="JPEG", quality=quality, optimize=True)
                data = buffer.getvalue()
                if len(data) <= IMAGE_MAX_BYTES:
                    return data, "image/jpeg", _safe_image_name(original_name)
            raise DonationValidationError(
                t("Image could not be compressed below 500 KB. Try a smaller image.")
            )
    except DonationValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise DonationValidationError(
            t("The uploaded file is not a valid JPEG, PNG or WebP image.")
        ) from None


def _safe_image_name(name: str | None) -> str | None:
    cleaned = (name or "").strip()
    if not cleaned:
        return None
    cleaned = cleaned.replace("\\", "/").split("/")[-1]
    return cleaned[:255] or None


# ---------------------------------------------------------------------------
# Row-level helpers
# ---------------------------------------------------------------------------
def _lock_donor(session: Session, donor_id: int) -> User:
    donor = session.scalar(
        select(User).where(User.id == donor_id).with_for_update()
    )
    if donor is None or donor.role != "donor" or not donor.is_active:
        raise DonationPermissionError(
            t("Only an active donor account can manage donations.")
        )
    return donor


def _get_owned_donation(session: Session, donation_id: int, donor_id: int) -> Donation:
    donation = session.scalar(
        select(Donation)
        .where(Donation.id == donation_id, Donation.donor_id == donor_id)
        .with_for_update()
    )
    if donation is None:
        raise DonationNotFoundError(t("Donation not found."))
    return donation


def _allocation_statuses(session: Session, donation_id: int) -> list[str]:
    return list(
        session.scalars(
            select(Allocation.status).where(Allocation.donation_id == donation_id)
        )
    )


def _allocated_quantity(session: Session, donation_id: int) -> Decimal:
    total = session.scalar(
        select(func.coalesce(func.sum(Allocation.quantity), 0)).where(
            Allocation.donation_id == donation_id,
            Allocation.status.in_(HOLDING_ALLOCATION_STATUSES),
        )
    )
    return Decimal(total or 0).quantize(Decimal("0.01"))


def _compute_status(quantity_remaining: Decimal, allocation_statuses: list[str]) -> str:
    if quantity_remaining <= 0:
        non_cancelled = [s for s in allocation_statuses if s != "cancelled"]
        if non_cancelled and all(s == "distributed" for s in non_cancelled):
            return "distributed"
        return "fully_allocated"
    if any(s in ACTIVE_ALLOCATION_STATUSES for s in allocation_statuses):
        return "partially_allocated"
    return "available"


def _add_history(
    session: Session,
    donation: Donation,
    previous_status: str | None,
    new_status: str,
    changed_by: int | None,
    note: str,
) -> None:
    session.add(
        StatusHistory(
            entity_type="donation",
            donation_id=donation.id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            note=note,
        )
    )


# ---------------------------------------------------------------------------
# Expiry sweep
# ---------------------------------------------------------------------------
def expire_overdue_donations(donor_id: int | None = None) -> int:
    """Mark open donations past their last consumption time as expired.

    Open allocations (accepted / pickup_scheduled) are also expired and their
    quantity is returned to the donation. Returns the number of donations
    marked expired.
    """
    now = _now()
    expired_count = 0
    pending_notifications: list[tuple[int, int]] = []
    with get_session() as session:
        statement = (
            select(Donation)
            .where(
                Donation.status.in_(OPEN_STATUSES),
                Donation.last_consumption_time < now,
            )
            .with_for_update(skip_locked=True)
        )
        if donor_id is not None:
            statement = statement.where(Donation.donor_id == donor_id)
        donations = session.scalars(statement).all()

        for donation in donations:
            previous = donation.status
            allocations = session.scalars(
                select(Allocation)
                .where(
                    Allocation.donation_id == donation.id,
                    Allocation.status.in_(OPEN_ALLOCATION_STATUSES),
                )
                .with_for_update()
            ).all()
            returned = Decimal("0.00")
            for allocation in allocations:
                allocation.status = "expired"
                returned += Decimal(allocation.quantity)
                session.add(
                    StatusHistory(
                        entity_type="allocation",
                        allocation_id=allocation.id,
                        previous_status=None,
                        new_status="expired",
                        changed_by=None,
                        note="System: donation passed its last consumption time.",
                    )
                )
            if returned > 0:
                new_remaining = Decimal(donation.quantity_remaining) + returned
                donation.quantity_remaining = min(
                    new_remaining, Decimal(donation.quantity_total)
                )
            donation.status = "expired"
            _add_history(
                session,
                donation,
                previous,
                "expired",
                None,
                "System: donation passed its last consumption time.",
            )

            # Queue the donor notification. It is sent after this transaction
            # commits so it cannot affect the expiry update or wait on locks.
            pending_notifications.append((donation.donor_id, donation.id))

            expired_count += 1

    for donor_id, donation_id in pending_notifications:
        send_notification_safely(
            event="donation.expired",
            user_id=donor_id,
            title="Donation expired",
            message="Your donation has passed its last consumption time and has expired.",
            notification_type="expiry",
            donation_id=donation_id,
        )
    return expired_count


# ---------------------------------------------------------------------------
# Create / read
# ---------------------------------------------------------------------------
def create_donation(
    *,
    donor_id: int,
    food_name,
    category,
    food_type,
    quantity,
    unit,
    preparation_time,
    last_consumption_time,
    pickup_address,
    storage_instructions,
    pickup_latitude=None,
    pickup_longitude=None,
    description=None,
    estimated_portions=None,
    contact_name=None,
    contact_phone=None,
    handling_instructions=None,
    image_bytes: bytes | None = None,
    image_mime_type: str | None = None,
    image_original_name: str | None = None,
) -> Donation:
    """Create a new donation for an active donor. Status starts as `available`."""
    image = prepare_image(image_bytes, image_mime_type, image_original_name)

    with get_session() as session:
        donor = _lock_donor(session, donor_id)
        values = _validate_values(
            donor=donor,
            food_name=food_name,
            category=category,
            food_type=food_type,
            quantity=quantity,
            unit=unit,
            preparation_time=preparation_time,
            last_consumption_time=last_consumption_time,
            pickup_address=pickup_address,
            pickup_latitude=pickup_latitude,
            pickup_longitude=pickup_longitude,
            storage_instructions=storage_instructions,
            description=description,
            estimated_portions=estimated_portions,
            contact_name=contact_name,
            contact_phone=contact_phone,
            handling_instructions=handling_instructions,
        )
        donation = Donation(
            donor_id=donor.id,
            food_name=values.food_name,
            description=values.description,
            category=values.category,
            food_type=values.food_type,
            quantity_total=values.quantity_total,
            quantity_remaining=values.quantity_total,
            unit=values.unit,
            portions_total=values.portions_total,
            preparation_time=values.preparation_time,
            last_consumption_time=values.last_consumption_time,
            pickup_address=values.pickup_address,
            pickup_latitude=values.pickup_latitude,
            pickup_longitude=values.pickup_longitude,
            contact_name=values.contact_name,
            contact_phone=values.contact_phone,
            storage_instructions=values.storage_instructions,
            handling_instructions=values.handling_instructions,
            image_data=image[0] if image else None,
            image_mime_type=image[1] if image else None,
            image_original_name=image[2] if image else None,
            status="available",
        )
        session.add(donation)
        session.flush()
        _add_history(
            session, donation, None, "available", donor.id, "Donation created by donor."
        )
        # Find the NGOs that may accept this donation. Notifications are sent
        # after this transaction commits (best-effort).
        pending_recipients = _eligible_ngos_for_new_donation(session, donation)
        announcement = {
            "event": "donation.created",
            "title": "New donation available",
            "message": f"A new donation is available near you: {values.food_name}.",
            "notification_type": "donation",
            "donation_id": donation.id,
        }
        result = donation

    for ngo_id in pending_recipients:
        send_notification_safely(user_id=ngo_id, **announcement)
    return result


def _eligible_ngos_for_new_donation(session: Session, donation: Donation) -> list[int]:
    """Return IDs of NGOs that should hear about a new donation.

    Only active, verified NGOs that are accepting donations and whose service
    area includes the pickup point are returned.
    """
    from algorithms.distance import DistanceValidationError, haversine_km

    if donation.pickup_latitude is None or donation.pickup_longitude is None:
        return []
    rows = session.execute(
        select(
            User.id,
            NgoProfile.latitude,
            NgoProfile.longitude,
            NgoProfile.service_area_km,
        )
        .join(NgoProfile, NgoProfile.user_id == User.id)
        .where(
            User.role == "ngo",
            User.is_active.is_(True),
            NgoProfile.verification_status == "verified",
            NgoProfile.is_accepting.is_(True),
        )
        .order_by(User.id.asc())
    ).all()
    recipients: list[int] = []
    for row in rows:
        if row.latitude is None or row.longitude is None or row.service_area_km is None:
            continue
        try:
            distance = haversine_km(
                row.latitude,
                row.longitude,
                donation.pickup_latitude,
                donation.pickup_longitude,
            )
        except DistanceValidationError:
            continue
        if distance <= float(row.service_area_km):
            recipients.append(row.id)
    return recipients


def list_donations(
    donor_id: int,
    *,
    category: str | None = None,
    status: str | None = None,
) -> list[Donation]:
    """Return the donor's own donations, newest first, with optional filters."""
    category_clean = (category or "").strip().lower() or None
    status_clean = (status or "").strip().lower() or None
    if category_clean is not None and category_clean not in CATEGORIES:
        raise DonationValidationError(t("Select a valid food category filter."))
    if status_clean is not None and status_clean not in DONATION_STATUSES:
        raise DonationValidationError(t("Select a valid donation status filter."))

    expire_overdue_donations(donor_id)

    with get_session() as session:
        statement = select(Donation).where(Donation.donor_id == donor_id)
        if category_clean is not None:
            statement = statement.where(Donation.category == category_clean)
        if status_clean is not None:
            statement = statement.where(Donation.status == status_clean)
        statement = statement.order_by(Donation.created_at.desc(), Donation.id.desc())
        return list(session.scalars(statement).all())


def get_donation(donation_id: int, donor_id: int) -> Donation:
    """Return one donation owned by the donor. Raise if missing or not owned."""
    expire_overdue_donations(donor_id)
    with get_session() as session:
        donation = session.scalar(
            select(Donation).where(
                Donation.id == donation_id, Donation.donor_id == donor_id
            )
        )
        if donation is None:
            raise DonationNotFoundError(t("Donation not found."))
        return donation


def get_status_history(donation_id: int, donor_id: int) -> list[StatusHistory]:
    """Return the status history of a donation owned by the donor."""
    with get_session() as session:
        owned = session.scalar(
            select(Donation.id).where(
                Donation.id == donation_id, Donation.donor_id == donor_id
            )
        )
        if owned is None:
            raise DonationNotFoundError(t("Donation not found."))
        return list(
            session.scalars(
                select(StatusHistory)
                .where(StatusHistory.donation_id == donation_id)
                .order_by(StatusHistory.created_at.asc(), StatusHistory.id.asc())
            ).all()
        )


# ---------------------------------------------------------------------------
# Edit / cancel
# ---------------------------------------------------------------------------
def _state_blocks_edit(session: Session, donation: Donation) -> str | None:
    """Return a reason when the donation cannot be edited, else None."""
    if donation.status not in EDITABLE_STATUSES:
        if donation.status == "available":
            return t("This donation can no longer be edited.")
        label = t(STATUS_LABELS.get(donation.status, donation.status)).lower()
        return tf(
            "This donation is {status} and can no longer be edited.", status=label
        )
    if donation.last_consumption_time <= _now():
        return t(
            "This donation has passed its last consumption time and cannot be edited."
        )
    statuses = _allocation_statuses(session, donation.id)
    if any(s in LOCKING_ALLOCATION_STATUSES for s in statuses):
        return t(
            "This donation has food that was already collected or distributed "
            "and cannot be changed."
        )
    return None


def _state_blocks_cancel(session: Session, donation: Donation) -> str | None:
    """Return a reason when the donation cannot be cancelled, else None."""
    if donation.status not in CANCELLABLE_STATUSES:
        label = t(STATUS_LABELS.get(donation.status, donation.status)).lower()
        return tf(
            "This donation is {status} and cannot be cancelled.", status=label
        )
    if donation.last_consumption_time <= _now():
        return t(
            "This donation has passed its last consumption time and cannot be cancelled."
        )
    statuses = _allocation_statuses(session, donation.id)
    if any(s in BLOCKING_CANCEL_ALLOCATION_STATUSES for s in statuses):
        return t(
            "An NGO has already scheduled or completed pickup for part of this "
            "donation, so it cannot be cancelled."
        )
    return None


def can_edit_donation(donation: Donation) -> bool:
    """Quick status check used by the UI. The service re-checks inside the lock."""
    return donation.status in EDITABLE_STATUSES and donation.last_consumption_time > _now()


def can_cancel_donation(donation: Donation) -> bool:
    """Quick status check used by the UI. The service re-checks inside the lock."""
    return (
        donation.status in CANCELLABLE_STATUSES
        and donation.last_consumption_time > _now()
    )


def update_donation(
    donation_id: int,
    donor_id: int,
    *,
    food_name,
    category,
    food_type,
    quantity,
    unit,
    preparation_time,
    last_consumption_time,
    pickup_address,
    storage_instructions,
    pickup_latitude=None,
    pickup_longitude=None,
    description=None,
    estimated_portions=None,
    contact_name=None,
    contact_phone=None,
    handling_instructions=None,
    image_bytes: bytes | None = None,
    image_mime_type: str | None = None,
    image_original_name: str | None = None,
    remove_image: bool = False,
) -> Donation:
    """Edit an eligible donation owned by the donor.

    Allowed only for status `available` or `partially_allocated`, before the
    last consumption time, and with no collected or distributed allocation.
    The total quantity cannot go below the quantity already allocated.
    """
    if image_bytes is not None and remove_image:
        raise DonationValidationError(
            t("Choose a new image or remove the image, not both.")
        )
    image = prepare_image(image_bytes, image_mime_type, image_original_name)

    with get_session() as session:
        donor = _lock_donor(session, donor_id)
        donation = _get_owned_donation(session, donation_id, donor_id)
        blocked = _state_blocks_edit(session, donation)
        if blocked:
            raise DonationStateError(blocked)

        values = _validate_values(
            donor=donor,
            food_name=food_name,
            category=category,
            food_type=food_type,
            quantity=quantity,
            unit=unit,
            preparation_time=preparation_time,
            last_consumption_time=last_consumption_time,
            pickup_address=pickup_address,
            pickup_latitude=pickup_latitude,
            pickup_longitude=pickup_longitude,
            storage_instructions=storage_instructions,
            description=description,
            estimated_portions=estimated_portions,
            contact_name=contact_name,
            contact_phone=contact_phone,
            handling_instructions=handling_instructions,
        )

        allocated = _allocated_quantity(session, donation.id)
        if values.quantity_total < allocated:
            raise DonationValidationError(
                tf(
                    "Quantity cannot be less than the quantity already allocated ({allocated}).",
                    allocated=allocated,
                )
            )

        previous_status = donation.status
        donation.food_name = values.food_name
        donation.description = values.description
        donation.category = values.category
        donation.food_type = values.food_type
        donation.quantity_total = values.quantity_total
        donation.quantity_remaining = values.quantity_total - allocated
        donation.unit = values.unit
        donation.portions_total = values.portions_total
        donation.preparation_time = values.preparation_time
        donation.last_consumption_time = values.last_consumption_time
        donation.pickup_address = values.pickup_address
        donation.pickup_latitude = values.pickup_latitude
        donation.pickup_longitude = values.pickup_longitude
        donation.contact_name = values.contact_name
        donation.contact_phone = values.contact_phone
        donation.storage_instructions = values.storage_instructions
        donation.handling_instructions = values.handling_instructions

        if image is not None:
            donation.image_data = image[0]
            donation.image_mime_type = image[1]
            donation.image_original_name = image[2]
        elif remove_image:
            donation.image_data = None
            donation.image_mime_type = None
            donation.image_original_name = None

        new_status = _compute_status(
            Decimal(donation.quantity_remaining),
            _allocation_statuses(session, donation.id),
        )
        donation.status = new_status
        session.flush()
        _add_history(
            session,
            donation,
            previous_status,
            new_status,
            donor.id,
            "Donation details updated by donor.",
        )
        return donation


def cancel_donation(donation_id: int, donor_id: int, reason: str) -> Donation:
    """Cancel an eligible donation owned by the donor. A reason is required."""
    reason_clean = _clean_text(reason, "Cancellation reason", required=True, min_len=3, max_len=500)
    assert reason_clean is not None

    pending_notifications: list[tuple[int, int, int]] = []
    with get_session() as session:
        donor = _lock_donor(session, donor_id)
        donation = _get_owned_donation(session, donation_id, donor_id)
        blocked = _state_blocks_cancel(session, donation)
        if blocked:
            raise DonationStateError(blocked)

        previous_status = donation.status
        now = _now()
        cancelled_allocation_ids = []
        cancelled_ngo_ids = []
        for allocation in session.scalars(
            select(Allocation)
            .where(
                Allocation.donation_id == donation.id,
                Allocation.status == "accepted",
            )
            .with_for_update()
        ).all():
            allocation.status = "cancelled"
            allocation.cancelled_at = now
            allocation.cancellation_reason = f"Donor cancelled the donation: {reason_clean}"
            cancelled_allocation_ids.append(allocation.id)
            cancelled_ngo_ids.append(allocation.ngo_id)
            session.add(
                StatusHistory(
                    entity_type="allocation",
                    allocation_id=allocation.id,
                    previous_status=None,
                    new_status="cancelled",
                    changed_by=donor.id,
                    note="Donor cancelled the donation.",
                )
            )

        donation.status = "cancelled"
        donation.cancellation_reason = reason_clean
        session.flush()
        _add_history(
            session,
            donation,
            previous_status,
            "cancelled",
            donor.id,
            f"Donation cancelled by donor: {reason_clean}",
        )

        # Queue notifications for NGOs whose allocations were cancelled.
        # They are sent after this transaction commits.
        pending_notifications = [
            (donation.id, ngo_id, alloc_id)
            for ngo_id, alloc_id in zip(cancelled_ngo_ids, cancelled_allocation_ids)
        ]
        result = donation

    for donation_id, ngo_id, alloc_id in pending_notifications:
        send_notification_safely(
            event="donation.cancelled",
            user_id=ngo_id,
            title="Allocation cancelled",
            message=f"A donor has cancelled their donation: {reason_clean}",
            notification_type="allocation",
            donation_id=donation_id,
            allocation_id=alloc_id,
        )
    return result
