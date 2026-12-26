"""Admin services for FoodBridge.

Provides dashboard statistics, NGO verification management, user management
and donation monitoring for administrators.
"""

from __future__ import annotations

import time

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.db import get_session
from database.models import Allocation, Donation, NgoProfile, StatusHistory, User
from services.auth_service import (
    ValidationError as AuthValidationError,
    hash_password,
    normalize_email,
    normalize_phone,
)
from services.notification_service import send_notification_safely
from utils.i18n import t


class AdminError(Exception):
    """Base error for admin operations."""


class AdminPermissionError(AdminError):
    """The signed-in user is not an administrator."""


class AdminValidationError(AdminError):
    """An admin form value is missing or not valid."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _lock_admin(session, admin_id):
    user = session.scalar(
        select(User).where(User.id == admin_id).with_for_update()
    )
    if user is None or user.role != "admin" or not user.is_active:
        raise AdminPermissionError(
            t("Only an active administrator can perform this action.")
        )
    return user


def _require_admin(session, admin_id):
    user = session.scalar(select(User).where(User.id == admin_id))
    if user is None or user.role != "admin" or not user.is_active:
        raise AdminPermissionError(
            t("Only an active administrator can perform this action.")
        )
    return user


def _lock_user(session, user_id):
    user = session.scalar(
        select(User).where(User.id == user_id).with_for_update()
    )
    if user is None:
        raise AdminValidationError(t("User not found."))
    return user


# ---------------------------------------------------------------------------
# Dashboard statistics
# ---------------------------------------------------------------------------
def get_admin_dashboard_stats(admin_id):
    """Return real database statistics for the admin dashboard.

    Uses grouped queries (four round trips) so the dashboard stays
    responsive on the hosted database.
    """
    with get_session() as session:
        _require_admin(session, admin_id)

        role_counts = dict(
            session.execute(
                select(User.role, func.count()).group_by(User.role)
            ).all()
        )
        verification_counts = dict(
            session.execute(
                select(NgoProfile.verification_status, func.count()).group_by(
                    NgoProfile.verification_status
                )
            ).all()
        )
        donation_rows = session.execute(
            select(
                Donation.status,
                func.count(),
                func.coalesce(func.sum(Donation.quantity_total), 0),
            ).group_by(Donation.status)
        ).all()
        allocation_rows = session.execute(
            select(
                Allocation.status,
                func.count(),
                func.coalesce(func.sum(Allocation.quantity), 0),
            ).group_by(Allocation.status)
        ).all()

        donation_counts = {row[0]: int(row[1]) for row in donation_rows}
        total_listed_quantity = sum(float(row[2]) for row in donation_rows)
        allocation_counts = {row[0]: int(row[1]) for row in allocation_rows}
        allocation_quantities = {row[0]: float(row[2]) for row in allocation_rows}

        collected_quantity = (
            allocation_quantities.get("collected", 0.0)
            + allocation_quantities.get("distributed", 0.0)
        )
        distributed_quantity = allocation_quantities.get("distributed", 0.0)

        return {
            "total_users": int(sum(role_counts.values())),
            "total_donors": int(role_counts.get("donor", 0)),
            "total_ngos": int(role_counts.get("ngo", 0)),
            "total_admins": int(role_counts.get("admin", 0)),
            "pending_verifications": int(verification_counts.get("pending", 0)),
            "verified_ngos": int(verification_counts.get("verified", 0)),
            "rejected_ngos": int(verification_counts.get("rejected", 0)),
            "total_donations": int(sum(donation_counts.values())),
            "available_donations": int(donation_counts.get("available", 0)),
            "partially_allocated_donations": int(
                donation_counts.get("partially_allocated", 0)
            ),
            "fully_allocated_donations": int(
                donation_counts.get("fully_allocated", 0)
            ),
            "distributed_donations": int(donation_counts.get("distributed", 0)),
            "expired_donations": int(donation_counts.get("expired", 0)),
            "cancelled_donations": int(donation_counts.get("cancelled", 0)),
            "total_allocations": int(sum(allocation_counts.values())),
            "accepted_allocations": int(allocation_counts.get("accepted", 0)),
            "pickup_scheduled_allocations": int(
                allocation_counts.get("pickup_scheduled", 0)
            ),
            "collected_allocations": int(allocation_counts.get("collected", 0)),
            "distributed_allocations": int(allocation_counts.get("distributed", 0)),
            "collected_quantity": float(collected_quantity),
            "distributed_quantity": float(distributed_quantity),
            "total_listed_quantity": float(total_listed_quantity),
        }


# Simple in-process cache for public impact stats (read-only, not user-specific).
_STATS_CACHE: dict | None = None
_STATS_AGE_LIMIT = 30  # seconds


def get_public_impact_stats():
    """Return real public homepage statistics without requiring a login.

    Counts come from the live database. Missing data returns zeros.
    Results are cached for 30 seconds to reduce database load.
    """
    global _STATS_CACHE
    now = time.time()
    if _STATS_CACHE is not None and (now - _STATS_CACHE["timestamp"]) < _STATS_AGE_LIMIT:
        return _STATS_CACHE["stats"]
    with get_session() as session:
        total_donations = session.scalar(
            select(func.count()).select_from(Donation)
        ) or 0
        completed_donations = session.scalar(
            select(func.count())
            .select_from(Donation)
            .where(Donation.status == "distributed")
        ) or 0
        registered_donors = session.scalar(
            select(func.count()).select_from(User).where(User.role == "donor")
        ) or 0
        verified_ngos = session.scalar(
            select(func.count())
            .select_from(NgoProfile)
            .where(NgoProfile.verification_status == "verified")
        ) or 0
    _STATS_CACHE = {"stats": {
        "total_donations": int(total_donations),
        "completed_donations": int(completed_donations),
        "registered_donors": int(registered_donors),
        "verified_ngos": int(verified_ngos),
    }, "timestamp": now}
    return _STATS_CACHE["stats"]


# ---------------------------------------------------------------------------
# NGO verification management
# ---------------------------------------------------------------------------
def list_pending_ngos(admin_id):
    """Return all NGOs with pending verification status."""
    with get_session() as session:
        _require_admin(session, admin_id)
        statement = (
            select(User, NgoProfile)
            .join(NgoProfile, NgoProfile.user_id == User.id)
            .where(NgoProfile.verification_status == "pending")
            .order_by(NgoProfile.created_at.asc())
        )
        rows = session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]


def list_ngos_by_status(admin_id, status):
    """Return NGOs filtered by verification status."""
    if status not in ("pending", "verified", "rejected"):
        raise AdminValidationError(t("Select a valid verification status."))
    with get_session() as session:
        _require_admin(session, admin_id)
        statement = (
            select(User, NgoProfile)
            .join(NgoProfile, NgoProfile.user_id == User.id)
            .where(NgoProfile.verification_status == status)
            .order_by(NgoProfile.created_at.desc())
        )
        rows = session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]


def approve_ngo(admin_id, ngo_user_id):
    """Approve an NGO's verification. Record admin ID and timestamp."""
    with get_session() as session:
        admin = _lock_admin(session, admin_id)
        user = _lock_user(session, ngo_user_id)
        if user.role != "ngo":
            raise AdminValidationError(t("This user is not an NGO."))
        profile = user.ngo_profile
        if profile is None:
            raise AdminValidationError(t("NGO profile not found."))
        if profile.verification_status == "verified":
            raise AdminValidationError(t("This NGO is already verified."))

        previous = profile.verification_status
        profile.verification_status = "verified"
        profile.verified_by = admin.id
        profile.verified_at = _now()
        profile.verification_notes = None
        session.flush()

        _add_admin_history(session, profile, user, admin, previous, "verified", "NGO approved by administrator.")

        ngo_user_id = user.id

    # Notify the NGO after the transaction commits so a notification problem
    # cannot roll back the approval.
    send_notification_safely(
        event="admin.ngo_approved",
        user_id=ngo_user_id,
        title="NGO verification approved",
        message="Your NGO has been verified. You can now accept donations.",
        notification_type="verification",
    )
    return profile


def reject_ngo(admin_id, ngo_user_id, reason):
    """Reject an NGO's verification with a reason."""
    reason_clean = (reason or "").strip()
    if not reason_clean or len(reason_clean) < 3:
        raise AdminValidationError(
            t("Rejection reason must be at least 3 characters.")
        )
    if len(reason_clean) > 500:
        raise AdminValidationError(
            t("Rejection reason must be 500 characters or fewer.")
        )

    with get_session() as session:
        admin = _lock_admin(session, admin_id)
        user = _lock_user(session, ngo_user_id)
        if user.role != "ngo":
            raise AdminValidationError(t("This user is not an NGO."))
        profile = user.ngo_profile
        if profile is None:
            raise AdminValidationError(t("NGO profile not found."))

        previous = profile.verification_status
        profile.verification_status = "rejected"
        profile.verified_by = admin.id
        profile.verified_at = _now()
        profile.verification_notes = reason_clean
        session.flush()

        _add_admin_history(session, profile, user, admin, previous, "rejected", f"NGO rejected: {reason_clean}")

        ngo_user_id = user.id

    # Notify the NGO after the transaction commits so a notification problem
    # cannot roll back the rejection.
    send_notification_safely(
        event="admin.ngo_rejected",
        user_id=ngo_user_id,
        title="NGO verification rejected",
        message=f"Your NGO verification was rejected: {reason_clean}",
        notification_type="verification",
    )
    return profile


def _add_admin_history(session, profile, user, admin, previous, new_status, note):
    session.add(
        StatusHistory(
            entity_type="ngo_verification",
            user_id=user.id,
            previous_status=previous,
            new_status=new_status,
            changed_by=admin.id,
            note=note,
        )
    )


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------
def list_all_users(admin_id, *, role=None, is_active=None):
    """Return all users with optional filters."""
    with get_session() as session:
        _require_admin(session, admin_id)
        statement = select(User).order_by(User.created_at.desc(), User.id.desc())
        if role is not None:
            if role not in ("donor", "ngo", "admin"):
                raise AdminValidationError(t("Select a valid role filter."))
            statement = statement.where(User.role == role)
        if is_active is not None:
            statement = statement.where(User.is_active == is_active)
        return list(session.scalars(statement).all())


def create_admin_account(admin_id, *, email, password, full_name, phone=None):
    """Create another administrator account. Only an active admin can do this."""
    with get_session() as session:
        admin = _lock_admin(session, admin_id)

        email_clean = normalize_email(email)
        full_name_clean = (full_name or "").strip()
        if not full_name_clean:
            raise AdminValidationError(t("Full name is required."))
        if len(full_name_clean) > 150:
            raise AdminValidationError(
                t("Full name must be 150 characters or fewer.")
            )
        try:
            phone_clean = normalize_phone(phone)
        except AuthValidationError as exc:
            raise AdminValidationError(str(exc)) from None
        try:
            password_hash = hash_password(password)
        except AuthValidationError as exc:
            raise AdminValidationError(str(exc)) from None

        if session.scalar(
            select(User.id).where(func.lower(User.email) == email_clean)
        ):
            raise AdminValidationError(t("An account with this email already exists."))

        new_admin = User(
            email=email_clean,
            password_hash=password_hash,
            full_name=full_name_clean,
            phone=phone_clean,
            role="admin",
            is_active=True,
        )
        session.add(new_admin)
        try:
            session.flush()
        except IntegrityError:
            raise AdminValidationError(
                t("An account with this email already exists.")
            ) from None

        session.add(
            StatusHistory(
                entity_type="user",
                user_id=new_admin.id,
                previous_status=None,
                new_status="active",
                changed_by=admin.id,
                note="Administrator account created by administrator.",
            )
        )
        session.flush()
        return new_admin


def toggle_user_active(admin_id, user_id):
    """Activate or deactivate a user account."""
    with get_session() as session:
        admin = _lock_admin(session, admin_id)
        user = _lock_user(session, user_id)
        if user.id == admin.id:
            raise AdminValidationError(
                t("You cannot deactivate your own account.")
            )
        if user.role == "admin":
            raise AdminValidationError(
                t("Administrator accounts cannot be deactivated.")
            )

        previous = "active" if user.is_active else "inactive"
        user.is_active = not user.is_active
        new_status = "active" if user.is_active else "inactive"
        session.flush()

        session.add(
            StatusHistory(
                entity_type="user",
                user_id=user.id,
                previous_status=previous,
                new_status=new_status,
                changed_by=admin.id,
                note=f"Account {'activated' if user.is_active else 'deactivated'} by administrator.",
            )
        )

        # Queue the user notification. It is sent after this transaction
        # commits so it cannot affect the account status change.
        title = f"Account {'activated' if user.is_active else 'deactivated'}"
        message = f"Your account has been {'activated' if user.is_active else 'deactivated'} by an administrator."
        target_user_id = user.id
        result = user

    send_notification_safely(
        event="admin.user_status_changed",
        user_id=target_user_id,
        title=title,
        message=message,
        notification_type="system",
    )
    return result


# ---------------------------------------------------------------------------
# Donation monitoring
# ---------------------------------------------------------------------------
def list_all_donations(admin_id, *, status=None, category=None):
    """Return all donations with optional filters."""
    with get_session() as session:
        _require_admin(session, admin_id)
        statement = select(Donation).order_by(Donation.created_at.desc(), Donation.id.desc())
        if status is not None:
            if status not in ("available", "partially_allocated", "fully_allocated", "distributed", "expired", "cancelled"):
                raise AdminValidationError(t("Select a valid donation status filter."))
            statement = statement.where(Donation.status == status)
        if category is not None:
            if category not in ("cooked_meals", "bakery", "fruits_vegetables", "dairy", "packaged_food", "beverages", "other"):
                raise AdminValidationError(t("Select a valid donation category filter."))
            statement = statement.where(Donation.category == category)
        return list(session.scalars(statement).all())


def list_all_allocations(admin_id, *, status=None):
    """Return all allocations with optional status filter."""
    with get_session() as session:
        _require_admin(session, admin_id)
        statement = select(Allocation).order_by(Allocation.created_at.desc(), Allocation.id.desc())
        if status is not None:
            if status not in ("accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"):
                raise AdminValidationError(
                    t("Select a valid allocation status filter.")
                )
            statement = statement.where(Allocation.status == status)
        return list(session.scalars(statement).all())


# ---------------------------------------------------------------------------
# NGO profile (view/edit)
# ---------------------------------------------------------------------------
def get_ngo_profile(user_id):
    """Return an NGO's profile for display. Raise if not found."""
    with get_session() as session:
        user = session.scalar(
            select(User).where(User.id == user_id).options(
                # selectinload not needed; ngo_profile is lazy selectin by default
            )
        )
        if user is None or user.role != "ngo":
            raise AdminValidationError(t("NGO not found."))
        return user


def update_ngo_profile(ngo_id, *, organization_name=None, contact_person=None,
                       address=None, city=None, state=None, pincode=None,
                       latitude=None, longitude=None, service_area_km=None,
                       daily_capacity_portions=None, is_accepting=None):
    """Update an NGO's own profile where permitted."""
    with get_session() as session:
        user = session.scalar(
            select(User).where(User.id == ngo_id).with_for_update()
        )
        if user is None or user.role != "ngo" or not user.is_active:
            raise AdminPermissionError(
                t("Only an active NGO account can update its profile.")
            )
        profile = user.ngo_profile
        if profile is None:
            raise AdminValidationError(t("NGO profile not found."))

        if organization_name is not None:
            cleaned = (organization_name or "").strip()
            if not cleaned or len(cleaned) > 200:
                raise AdminValidationError(
                    t("Organization name must be 1 to 200 characters.")
                )
            profile.organization_name = cleaned
        if contact_person is not None:
            cleaned = (contact_person or "").strip()
            profile.contact_person = cleaned or None
        if address is not None:
            cleaned = (address or "").strip()
            if not cleaned:
                raise AdminValidationError(t("Address is required."))
            profile.address = cleaned
        if city is not None:
            cleaned = (city or "").strip()
            if not cleaned or len(cleaned) > 100:
                raise AdminValidationError(t("City must be 1 to 100 characters."))
            profile.city = cleaned
        if state is not None:
            cleaned = (state or "").strip()
            profile.state = cleaned or None
        if pincode is not None:
            cleaned = (pincode or "").strip()
            profile.pincode = cleaned or None
        if latitude is not None:
            lat = float(latitude)
            if lat < -90 or lat > 90:
                raise AdminValidationError(t("Latitude must be between -90 and 90."))
            profile.latitude = lat
        if longitude is not None:
            lon = float(longitude)
            if lon < -180 or lon > 180:
                raise AdminValidationError(t("Longitude must be between -180 and 180."))
            profile.longitude = lon
        if service_area_km is not None:
            area = Decimal(str(service_area_km))
            if area < 1 or area > 200:
                raise AdminValidationError(
                    t("Service area must be between 1 and 200 km.")
                )
            profile.service_area_km = area
        if daily_capacity_portions is not None:
            cap = Decimal(str(daily_capacity_portions))
            if cap <= 0:
                raise AdminValidationError(
                    t("Daily capacity must be greater than zero.")
                )
            profile.daily_capacity_portions = cap
        if is_accepting is not None:
            profile.is_accepting = bool(is_accepting)

        session.flush()
        return profile


# ---------------------------------------------------------------------------
# NGO dashboard stats
# ---------------------------------------------------------------------------
def get_ngo_dashboard_stats(ngo_id):
    """Return dashboard statistics for an NGO."""
    with get_session() as session:
        user = session.scalar(
            select(User).where(User.id == ngo_id)
        )
        if user is None or user.role != "ngo":
            raise AdminPermissionError(t("NGO not found."))

        profile = user.ngo_profile

        total_accepted = session.scalar(
            select(func.count()).select_from(Allocation).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status.in_(("accepted", "pickup_scheduled", "collected", "distributed")),
            )
        ) or 0

        scheduled = session.scalar(
            select(func.count()).select_from(Allocation).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status == "pickup_scheduled",
            )
        ) or 0

        collected = session.scalar(
            select(func.count()).select_from(Allocation).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status.in_(("collected", "distributed")),
            )
        ) or 0

        distributed = session.scalar(
            select(func.count()).select_from(Allocation).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status == "distributed",
            )
        ) or 0

        total_collected_quantity = session.scalar(
            select(func.coalesce(func.sum(Allocation.quantity), 0)).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status.in_(("collected", "distributed")),
            )
        ) or 0

        total_distributed_quantity = session.scalar(
            select(func.coalesce(func.sum(Allocation.quantity), 0)).where(
                Allocation.ngo_id == ngo_id,
                Allocation.status == "distributed",
            )
        ) or 0

        open_capacity = _ngo_open_capacity(session, ngo_id)

        return {
            "organization_name": profile.organization_name,
            "verification_status": profile.verification_status,
            "total_accepted": int(total_accepted),
            "scheduled_pickups": int(scheduled),
            "completed_collections": int(collected),
            "distributed": int(distributed),
            "total_collected_quantity": float(total_collected_quantity),
            "total_distributed_quantity": float(total_distributed_quantity),
            "open_capacity": float(open_capacity),
            "daily_capacity": float(profile.daily_capacity_portions),
            "is_accepting": profile.is_accepting,
        }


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
