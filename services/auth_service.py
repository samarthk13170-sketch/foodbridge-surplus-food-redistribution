"""Authentication and registration services for FoodBridge.

Rules:
- Passwords are stored only as bcrypt hashes.
- Emails are stored trimmed and lower-case.
- A new donor account gets role `donor` and one `donor_profiles` row.
- A new NGO account gets role `ngo` and one `ngo_profiles` row with
  `verification_status = 'pending'`. The submitted details are saved and a
  `status_history` row and an in-app notification are created.
"""

from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache

import bcrypt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from database.db import get_session
from database.models import (
    DonorProfile,
    NgoProfile,
    Notification,
    StatusHistory,
    User,
)
from utils.i18n import t, tf

BCRYPT_ROUNDS = 12
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_BYTES = 72
EMAIL_MAX_LENGTH = 255

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9]{7,15}$")
PINCODE_REGEX = re.compile(r"^[A-Za-z0-9 -]{3,10}$")

DONOR_TYPES = (
    "restaurant",
    "hotel",
    "event_organizer",
    "canteen",
    "bakery",
    "grocery",
    "household",
    "other",
)

ROLES = ("donor", "ngo", "admin")


class AuthError(Exception):
    """Base error for authentication and registration problems."""


class ValidationError(AuthError):
    """A form value is missing or not valid."""


class DuplicateEmailError(AuthError):
    """An account with the same email already exists."""


class DuplicateRegistrationNumberError(AuthError):
    """An NGO with the same registration number already exists."""


class InvalidCredentialsError(AuthError):
    """The email or password is wrong."""


class InactiveAccountError(AuthError):
    """The account exists but has been deactivated."""


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _dummy_hash() -> bytes:
    """A throwaway hash used to keep login timing similar for unknown emails."""
    return bcrypt.hashpw(b"foodbridge-dummy-password", bcrypt.gensalt(rounds=BCRYPT_ROUNDS))


def validate_password(password: str) -> None:
    """Check the password rules and raise ValidationError when they fail."""
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(
            tf(
                "Password must be at least {min_length} characters long.",
                min_length=PASSWORD_MIN_LENGTH,
            )
        )
    if len(password.encode("utf-8")) > PASSWORD_MAX_BYTES:
        raise ValidationError(
            tf(
                "Password is too long. Use {max_bytes} bytes or fewer.",
                max_bytes=PASSWORD_MAX_BYTES,
            )
        )
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        raise ValidationError(
            t("Password must contain at least one letter and one number.")
        )


def hash_password(password: str) -> str:
    """Validate and hash a password with bcrypt."""
    validate_password(password)
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS))
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Return True when the password matches the stored bcrypt hash."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def normalize_email(email: str | None) -> str:
    """Trim and lower-case an email address after checking its format."""
    cleaned = (email or "").strip().lower()
    if not cleaned or len(cleaned) > EMAIL_MAX_LENGTH or not EMAIL_REGEX.match(cleaned):
        raise ValidationError(t("Enter a valid email address."))
    return cleaned


def normalize_phone(phone: str | None) -> str | None:
    """Return a compact phone number or None when the field is empty."""
    cleaned = (phone or "").strip()
    if not cleaned:
        return None
    compact = re.sub(r"[\s\-()]", "", cleaned)
    if len(compact) > 20 or not PHONE_REGEX.match(compact):
        raise ValidationError(
            t("Enter a valid phone number (7 to 15 digits, optional +).")
        )
    return compact


def _clean_text(
    value: str | None,
    field: str,
    *,
    required: bool = False,
    min_len: int = 0,
    max_len: int | None = None,
) -> str | None:
    cleaned = "" if value is None else str(value).strip()
    if not cleaned:
        if required:
            raise ValidationError(tf("{field} is required.", field=t(field)))
        return None
    if len(cleaned) < min_len:
        raise ValidationError(
            tf(
                "{field} must be at least {min_len} characters long.",
                field=t(field),
                min_len=min_len,
            )
        )
    if max_len is not None and len(cleaned) > max_len:
        raise ValidationError(
            tf(
                "{field} must be {max_len} characters or fewer.",
                field=t(field),
                max_len=max_len,
            )
        )
    return cleaned


def _parse_coordinate(value, field: str, low: float, high: float) -> float:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(tf("{field} is required.", field=t(field)))
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not math.isfinite(number) or not (low <= number <= high):
        raise ValidationError(
            tf(
                "{field} must be between {low:g} and {high:g}.",
                field=t(field),
                low=low,
                high=high,
            )
        )
    return number


def _parse_positive_decimal(
    value, field: str, *, minimum: Decimal, maximum: Decimal | None = None
) -> Decimal:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(tf("{field} is required.", field=t(field)))
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not number.is_finite() or number < minimum:
        raise ValidationError(
            tf(
                "{field} must be at least {minimum}.",
                field=t(field),
                minimum=minimum,
            )
        )
    if maximum is not None and number > maximum:
        raise ValidationError(
            tf(
                "{field} must be {maximum} or less.",
                field=t(field),
                maximum=maximum,
            )
        )
    return number


def _normalize_pincode(pincode: str | None) -> str | None:
    cleaned = _clean_text(pincode, "Pincode", max_len=10)
    if cleaned is None:
        return None
    if not PINCODE_REGEX.match(cleaned):
        raise ValidationError(
            t("Enter a valid pincode (3 to 10 letters or digits).")
        )
    return cleaned


class _ProfileValues:
    """Validated shared organization/location fields for donor and NGO."""

    def __init__(
        self,
        *,
        organization_name,
        contact_person,
        address,
        city,
        state,
        pincode,
        latitude,
        longitude,
    ) -> None:
        self.organization_name = _clean_text(
            organization_name, "Organization name", required=True, max_len=200
        )
        self.contact_person = _clean_text(contact_person, "Contact person", max_len=150)
        self.address = _clean_text(address, "Address", required=True)
        self.city = _clean_text(city, "City", required=True, max_len=100)
        self.state = _clean_text(state, "State", max_len=100)
        self.pincode = _normalize_pincode(pincode)
        self.latitude = _parse_coordinate(latitude, "Latitude", -90.0, 90.0)
        self.longitude = _parse_coordinate(longitude, "Longitude", -180.0, 180.0)
        if self.latitude == 0 and self.longitude == 0:
            raise ValidationError(
                t("Enter the real latitude and longitude, not 0, 0.")
            )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
def _duplicate_email() -> DuplicateEmailError:
    return DuplicateEmailError(t("An account with this email already exists."))


def _duplicate_registration_number() -> DuplicateRegistrationNumberError:
    return DuplicateRegistrationNumberError(
        t("An NGO with this registration number already exists.")
    )


def register_donor(
    *,
    email: str,
    password: str,
    full_name: str,
    organization_name: str,
    donor_type: str,
    address: str,
    city: str,
    latitude,
    longitude,
    phone: str | None = None,
    contact_person: str | None = None,
    state: str | None = None,
    pincode: str | None = None,
) -> User:
    """Create a donor account and profile. Return the new User."""
    email = normalize_email(email)
    full_name_clean = _clean_text(full_name, "Full name", required=True, max_len=150)
    phone_clean = normalize_phone(phone)
    donor_type_clean = (donor_type or "").strip().lower()
    if donor_type_clean not in DONOR_TYPES:
        raise ValidationError(t("Select a valid donor type."))
    profile_values = _ProfileValues(
        organization_name=organization_name,
        contact_person=contact_person,
        address=address,
        city=city,
        state=state,
        pincode=pincode,
        latitude=latitude,
        longitude=longitude,
    )
    password_hash = hash_password(password)

    with get_session() as session:
        if session.scalar(select(User.id).where(func.lower(User.email) == email)):
            raise _duplicate_email()

        user = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name_clean,
            phone=phone_clean,
            role="donor",
            is_active=True,
            donor_profile=DonorProfile(
                organization_name=profile_values.organization_name,
                donor_type=donor_type_clean,
                contact_person=profile_values.contact_person,
                address=profile_values.address,
                city=profile_values.city,
                state=profile_values.state,
                pincode=profile_values.pincode,
                latitude=profile_values.latitude,
                longitude=profile_values.longitude,
            ),
        )
        session.add(user)
        try:
            session.flush()
        except IntegrityError:
            raise _duplicate_email() from None

        session.add(
            StatusHistory(
                entity_type="user",
                user_id=user.id,
                previous_status=None,
                new_status="active",
                changed_by=user.id,
                note="Donor account registered.",
            )
        )
        return user


def register_ngo(
    *,
    email: str,
    password: str,
    full_name: str,
    organization_name: str,
    registration_number: str,
    address: str,
    city: str,
    latitude,
    longitude,
    daily_capacity_portions,
    verification_details: str,
    service_area_km=20,
    phone: str | None = None,
    contact_person: str | None = None,
    state: str | None = None,
    pincode: str | None = None,
) -> User:
    """Create an NGO account with `pending` verification and the submitted details."""
    email = normalize_email(email)
    full_name_clean = _clean_text(full_name, "Full name", required=True, max_len=150)
    phone_clean = normalize_phone(phone)

    reg_number = _clean_text(
        registration_number, "Registration number", required=True, max_len=100
    )
    assert reg_number is not None
    reg_number = reg_number.upper()

    profile_values = _ProfileValues(
        organization_name=organization_name,
        contact_person=contact_person,
        address=address,
        city=city,
        state=state,
        pincode=pincode,
        latitude=latitude,
        longitude=longitude,
    )
    area = _parse_positive_decimal(
        service_area_km, "Service area", minimum=Decimal("1"), maximum=Decimal("200")
    )
    capacity = _parse_positive_decimal(
        daily_capacity_portions, "Daily capacity", minimum=Decimal("1")
    )
    details = _clean_text(
        verification_details,
        "Verification details",
        required=True,
        min_len=10,
        max_len=2000,
    )
    password_hash = hash_password(password)

    with get_session() as session:
        if session.scalar(select(User.id).where(func.lower(User.email) == email)):
            raise _duplicate_email()
        if session.scalar(
            select(NgoProfile.user_id).where(
                func.upper(NgoProfile.registration_number) == reg_number
            )
        ):
            raise _duplicate_registration_number()

        user = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name_clean,
            phone=phone_clean,
            role="ngo",
            is_active=True,
            ngo_profile=NgoProfile(
                organization_name=profile_values.organization_name,
                registration_number=reg_number,
                contact_person=profile_values.contact_person,
                address=profile_values.address,
                city=profile_values.city,
                state=profile_values.state,
                pincode=profile_values.pincode,
                latitude=profile_values.latitude,
                longitude=profile_values.longitude,
                service_area_km=area,
                daily_capacity_portions=capacity,
                is_accepting=True,
                verification_status="pending",
                verification_details=details,
            ),
        )
        session.add(user)
        try:
            session.flush()
        except IntegrityError as exc:
            message = str(getattr(exc, "orig", exc)).lower()
            if "registration_number" in message:
                raise _duplicate_registration_number() from None
            raise _duplicate_email() from None

        session.add(
            StatusHistory(
                entity_type="ngo_verification",
                user_id=user.id,
                previous_status=None,
                new_status="pending",
                changed_by=user.id,
                note="NGO verification details submitted during registration.",
            )
        )
        session.add(
            Notification(
                user_id=user.id,
                title="Verification request submitted",
                message=(
                    "Your NGO verification details were submitted. An administrator "
                    "will review them."
                ),
                notification_type="verification",
            )
        )
        return user


# ---------------------------------------------------------------------------
# Login and lookup
# ---------------------------------------------------------------------------
def authenticate(email: str, password: str) -> User:
    """Check the email and password. Return the active User on success."""
    if not email or not password:
        raise InvalidCredentialsError(t("Invalid email or password."))
    try:
        normalized = normalize_email(email)
    except ValidationError:
        raise InvalidCredentialsError(t("Invalid email or password.")) from None

    with get_session() as session:
        user = session.scalar(
            select(User)
            .where(func.lower(User.email) == normalized)
            .options(selectinload(User.donor_profile), selectinload(User.ngo_profile))
        )
        if user is None:
            # Do a dummy check so unknown emails take similar time.
            bcrypt.checkpw(password.encode("utf-8")[:PASSWORD_MAX_BYTES], _dummy_hash())
            raise InvalidCredentialsError(t("Invalid email or password."))

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsError(t("Invalid email or password."))
        if not user.is_active:
            raise InactiveAccountError(
                t("This account is inactive. Contact a FoodBridge administrator.")
            )

        from datetime import datetime, timezone

        user.last_login_at = datetime.now(timezone.utc)
        session.flush()
        return user


def get_user_by_id(user_id: int) -> User | None:
    """Return a user with profiles loaded, or None when not found."""
    with get_session() as session:
        return session.scalar(
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.donor_profile), selectinload(User.ngo_profile))
        )
