"""Read-only matching services for FoodBridge.

Matching only recommends. It never creates allocations and never changes
donation or NGO records. Accepting a donation still uses
`services.allocation_service.accept_donation()` with row locks and the
database trigger.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import exists, func, select

from algorithms.distance import (
    DistanceValidationError,
    bounding_box,
    validate_coordinates,
)
from algorithms.matching import (
    MatchInfeasibleError,
    MatchScoringError,
    match_sort_key,
    score_pair,
)
from database.db import get_session
from database.models import Allocation, Donation, DonationRejection, NgoProfile, User
from services.admin_service import _require_admin
from services.allocation_service import NGO_OPEN_ALLOCATION_STATUSES
from services.donation_service import (
    CATEGORIES,
    FOOD_TYPES,
    HOLDING_ALLOCATION_STATUSES,
    OPEN_STATUSES,
    expire_overdue_donations,
)
from utils.i18n import t, tf

# Statuses that block a second claim on the same donation by the same NGO.
# Matches the existing service check and unique index.
ACTIVE_CLAIM_STATUSES = ("accepted", "pickup_scheduled", "collected")

OPEN_DONATION_STATUSES = ("available", "partially_allocated")

# Schema limits and query guards for responsiveness on the hosted database.
MAX_SERVICE_AREA_KM = 200.0
DONATION_CANDIDATE_LIMIT = 200
NGO_CANDIDATE_LIMIT = 500
DEFAULT_RESULT_LIMIT = 50
MAX_RESULT_LIMIT = 200


class MatchingError(Exception):
    """Base error for matching operations."""


class MatchingValidationError(MatchingError):
    """A matching input filter is not valid."""


class MatchingPermissionError(MatchingError):
    """The signed-in user is not allowed to use this matching function."""


class MatchingNotFoundError(MatchingError):
    """The donation does not exist or is not visible to this user."""


@dataclass(frozen=True)
class DonationMatch:
    """One ranked donation recommendation for an NGO."""

    donation_id: int
    food_name: str
    category: str
    food_type: str
    quantity_remaining: Decimal
    unit: str
    remaining_portions: Decimal | None
    pickup_address: str
    last_consumption_time: datetime
    distance_km: float
    travel_minutes: float
    minutes_left: float
    distance_score: float
    urgency_score: float
    capacity_score: float | None
    priority_score: float
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class NgoMatch:
    """One ranked NGO recommendation for a donation."""

    ngo_id: int
    organization_name: str
    city: str
    state: str | None
    distance_km: float
    travel_minutes: float
    minutes_left: float
    open_capacity_portions: float
    portions_needed: float
    distance_score: float
    urgency_score: float
    capacity_score: float | None
    priority_score: float
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class MatchableDonationOption:
    """Lightweight open donation row for the admin matching selector."""

    donation_id: int
    food_name: str
    category: str
    food_type: str
    quantity_total: Decimal
    quantity_remaining: Decimal
    unit: str
    portions_total: Decimal
    pickup_address: str
    last_consumption_time: datetime
    status: str


@dataclass(frozen=True)
class DonorMatchingDonation:
    """Lightweight open donation row for the donor matching selector.

    Only the fields needed by the donor matching UI are selected. Image data
    is never loaded.
    """

    id: int
    food_name: str
    quantity_remaining: Decimal
    unit: str
    status: str


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _decimal_prefix(value) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite():
        return None
    return number


def _positive_float(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def _service_area_km(value) -> float | None:
    """Return a positive service area capped at MAX_SERVICE_AREA_KM."""
    area = _positive_float(value)
    if area is None:
        return None
    return min(area, MAX_SERVICE_AREA_KM)


# ---------------------------------------------------------------------------
# NGO -> donations
# ---------------------------------------------------------------------------
def find_matching_donations(
    ngo_id,
    *,
    category=None,
    food_type=None,
    max_distance_km=None,
    limit=DEFAULT_RESULT_LIMIT,
):
    """Return eligible donations ranked for the specified NGO.

    Filters:
    - donation status is available or partially_allocated
    - quantity_remaining > 0, remaining portions > 0 and not expired
    - not rejected by this NGO
    - no active claim by this NGO on the donation
    - distance within the NGO service area and optional max_distance_km
    - estimated travel can finish before last_consumption_time
    """
    category_clean = None
    if category is not None:
        category_clean = str(category).strip().lower()
        if category_clean not in CATEGORIES:
            raise MatchingValidationError(t("Select a valid food category filter."))
    food_type_clean = None
    if food_type is not None:
        food_type_clean = str(food_type).strip().lower()
        if food_type_clean not in FOOD_TYPES:
            raise MatchingValidationError(t("Select a valid food type filter."))
    if max_distance_km is not None:
        max_distance_clean = _positive_float(max_distance_km)
        if max_distance_clean is None:
            raise MatchingValidationError(
                t("Maximum distance must be a number greater than zero.")
            )
        max_distance_clean = min(max_distance_clean, MAX_SERVICE_AREA_KM)
    else:
        max_distance_clean = None
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
        or limit > MAX_RESULT_LIMIT
    ):
        raise MatchingValidationError(
            tf(
                "Limit must be a whole number between 1 and {max_limit}.",
                max_limit=MAX_RESULT_LIMIT,
            )
        )

    with get_session() as session:
        ngo = _get_active_verified_ngo(session, ngo_id)
        profile = ngo.ngo_profile

        # Not accepting or missing/invalid location means no recommendations.
        if not profile.is_accepting:
            return []
        try:
            validate_coordinates(profile.latitude, profile.longitude)
        except DistanceValidationError:
            return []
        service_area = _service_area_km(profile.service_area_km)
        if service_area is None:
            return []
        radius = service_area
        if max_distance_clean is not None:
            radius = min(radius, max_distance_clean)

        open_capacity = _ngo_open_capacity(session, ngo_id, profile)
        if open_capacity is None or open_capacity <= 0:
            return []

        min_lat, max_lat, min_lon, max_lon = bounding_box(
            profile.latitude, profile.longitude, radius
        )
        now = _now()

        holding_portions = (
            select(
                Allocation.donation_id.label("donation_id"),
                func.coalesce(func.sum(Allocation.portions), 0).label(
                    "holding_portions"
                ),
            )
            .where(Allocation.status.in_(HOLDING_ALLOCATION_STATUSES))
            .group_by(Allocation.donation_id)
            .subquery()
        )
        active_claim = exists().where(
            Allocation.donation_id == Donation.id,
            Allocation.ngo_id == ngo_id,
            Allocation.status.in_(ACTIVE_CLAIM_STATUSES),
        )
        rejected = exists().where(
            DonationRejection.donation_id == Donation.id,
            DonationRejection.ngo_id == ngo_id,
        )

        statement = (
            select(
                Donation.id,
                Donation.food_name,
                Donation.category,
                Donation.food_type,
                Donation.quantity_remaining,
                Donation.unit,
                Donation.pickup_address,
                Donation.last_consumption_time,
                Donation.pickup_latitude,
                Donation.pickup_longitude,
                Donation.portions_total,
                func.coalesce(holding_portions.c.holding_portions, 0).label(
                    "holding_portions"
                ),
            )
            .outerjoin(
                holding_portions,
                holding_portions.c.donation_id == Donation.id,
            )
            .where(
                Donation.status.in_(OPEN_DONATION_STATUSES),
                Donation.quantity_remaining > 0,
                Donation.last_consumption_time > now,
                Donation.pickup_latitude >= min_lat,
                Donation.pickup_latitude <= max_lat,
                Donation.pickup_longitude >= min_lon,
                Donation.pickup_longitude <= max_lon,
                ~active_claim,
                ~rejected,
            )
        )
        if category_clean is not None:
            statement = statement.where(Donation.category == category_clean)
        if food_type_clean is not None:
            statement = statement.where(Donation.food_type == food_type_clean)
        statement = (
            statement.order_by(
                Donation.last_consumption_time.asc(), Donation.id.asc()
            )
            .limit(DONATION_CANDIDATE_LIMIT)
        )

        rows = session.execute(statement).all()

        matches: list[DonationMatch] = []
        for row in rows:
            portions_total = _decimal_prefix(row.portions_total)
            holding = _decimal_prefix(row.holding_portions) or Decimal("0")
            if portions_total is None:
                continue
            remaining_portions = portions_total - holding
            if remaining_portions <= 0:
                continue

            minutes_left = (
                row.last_consumption_time - now
            ).total_seconds() / 60.0
            try:
                score = score_pair(
                    ngo_latitude=profile.latitude,
                    ngo_longitude=profile.longitude,
                    service_area_km=service_area,
                    open_capacity_portions=open_capacity,
                    pickup_latitude=row.pickup_latitude,
                    pickup_longitude=row.pickup_longitude,
                    minutes_left=minutes_left,
                    portions_needed=remaining_portions,
                )
            except (DistanceValidationError, MatchInfeasibleError, MatchScoringError):
                continue

            if score.distance_km > radius:
                continue

            matches.append(
                DonationMatch(
                    donation_id=row.id,
                    food_name=row.food_name,
                    category=row.category,
                    food_type=row.food_type,
                    quantity_remaining=row.quantity_remaining,
                    unit=row.unit,
                    remaining_portions=remaining_portions,
                    pickup_address=row.pickup_address,
                    last_consumption_time=row.last_consumption_time,
                    distance_km=round(score.distance_km, 2),
                    travel_minutes=round(score.travel_minutes, 1),
                    minutes_left=round(score.minutes_left, 1),
                    distance_score=score.distance_score,
                    urgency_score=score.urgency_score,
                    capacity_score=score.capacity_score,
                    priority_score=score.priority_score,
                    reasons=score.reasons,
                )
            )

        matches.sort(
            key=lambda m: match_sort_key(
                m.priority_score, m.distance_km, m.donation_id
            )
        )
        return matches[:limit]


# ---------------------------------------------------------------------------
# Donation -> NGOs
# ---------------------------------------------------------------------------
def find_matching_ngos_for_donation(donation_id, user_id):
    """Return eligible NGOs ranked for the specified donation.

    Only the donor who owns the donation or an active admin may call this.
    """
    with get_session() as session:
        donation = _load_donation_for_matching(session, donation_id)
        _authorize_donation_matcher(session, donation, user_id)

        now = _now()
        if (
            donation.status not in OPEN_DONATION_STATUSES
            or donation.quantity_remaining is None
            or Decimal(donation.quantity_remaining) <= 0
            or donation.last_consumption_time is None
            or donation.last_consumption_time <= now
        ):
            return []
        try:
            validate_coordinates(
                donation.pickup_latitude, donation.pickup_longitude
            )
        except DistanceValidationError:
            return []

        minutes_left = (
            donation.last_consumption_time - now
        ).total_seconds() / 60.0
        if minutes_left <= 0:
            return []

        portions_total = _decimal_prefix(donation.portions_total)
        if portions_total is None:
            return []
        holding = session.scalar(
            select(func.coalesce(func.sum(Allocation.portions), 0)).where(
                Allocation.donation_id == donation.id,
                Allocation.status.in_(HOLDING_ALLOCATION_STATUSES),
            )
        )
        portions_needed = portions_total - (
            _decimal_prefix(holding) or Decimal("0")
        )
        if portions_needed <= 0:
            return []

        min_lat, max_lat, min_lon, max_lon = bounding_box(
            donation.pickup_latitude,
            donation.pickup_longitude,
            MAX_SERVICE_AREA_KM,
        )

        open_used = (
            select(
                Allocation.ngo_id.label("ngo_id"),
                func.coalesce(func.sum(Allocation.portions), 0).label(
                    "used_portions"
                ),
            )
            .where(Allocation.status.in_(NGO_OPEN_ALLOCATION_STATUSES))
            .group_by(Allocation.ngo_id)
            .subquery()
        )
        active_claim = exists().where(
            Allocation.donation_id == donation.id,
            Allocation.ngo_id == User.id,
            Allocation.status.in_(ACTIVE_CLAIM_STATUSES),
        )

        statement = (
            select(
                User.id,
                NgoProfile.organization_name,
                NgoProfile.city,
                NgoProfile.state,
                NgoProfile.latitude,
                NgoProfile.longitude,
                NgoProfile.service_area_km,
                NgoProfile.daily_capacity_portions,
                func.coalesce(open_used.c.used_portions, 0).label(
                    "used_portions"
                ),
            )
            .join(NgoProfile, NgoProfile.user_id == User.id)
            .outerjoin(open_used, open_used.c.ngo_id == User.id)
            .where(
                User.role == "ngo",
                User.is_active.is_(True),
                NgoProfile.verification_status == "verified",
                NgoProfile.is_accepting.is_(True),
                NgoProfile.daily_capacity_portions
                > func.coalesce(open_used.c.used_portions, 0),
                NgoProfile.latitude >= min_lat,
                NgoProfile.latitude <= max_lat,
                NgoProfile.longitude >= min_lon,
                NgoProfile.longitude <= max_lon,
                ~active_claim,
            )
            .order_by(User.id.asc())
            .limit(NGO_CANDIDATE_LIMIT)
        )

        rows = session.execute(statement).all()

        matches: list[NgoMatch] = []
        for row in rows:
            service_area = _service_area_km(row.service_area_km)
            if service_area is None:
                continue
            daily_capacity = _decimal_prefix(row.daily_capacity_portions)
            used = _decimal_prefix(row.used_portions) or Decimal("0")
            if daily_capacity is None:
                continue
            open_capacity = daily_capacity - used
            if open_capacity <= 0:
                continue

            try:
                score = score_pair(
                    ngo_latitude=row.latitude,
                    ngo_longitude=row.longitude,
                    service_area_km=service_area,
                    open_capacity_portions=open_capacity,
                    pickup_latitude=donation.pickup_latitude,
                    pickup_longitude=donation.pickup_longitude,
                    minutes_left=minutes_left,
                    portions_needed=portions_needed,
                )
            except (DistanceValidationError, MatchInfeasibleError, MatchScoringError):
                continue

            matches.append(
                NgoMatch(
                    ngo_id=row.id,
                    organization_name=row.organization_name,
                    city=row.city,
                    state=row.state,
                    distance_km=round(score.distance_km, 2),
                    travel_minutes=round(score.travel_minutes, 1),
                    minutes_left=round(score.minutes_left, 1),
                    open_capacity_portions=float(open_capacity),
                    portions_needed=float(portions_needed),
                    distance_score=score.distance_score,
                    urgency_score=score.urgency_score,
                    capacity_score=score.capacity_score,
                    priority_score=score.priority_score,
                    reasons=score.reasons,
                )
            )

        matches.sort(
            key=lambda m: match_sort_key(
                m.priority_score, m.distance_km, m.ngo_id
            )
        )
        return matches


def list_donations_for_matching_admin(admin_id, *, limit=DONATION_CANDIDATE_LIMIT):
    """Return open donations for the admin matching donor selector.

    Selects only display columns (no image bytes). Requires an active admin.
    """
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
        or limit > MAX_RESULT_LIMIT
    ):
        raise MatchingValidationError(
            tf(
                "Limit must be a whole number between 1 and {max_limit}.",
                max_limit=MAX_RESULT_LIMIT,
            )
        )
    now = _now()
    with get_session() as session:
        _require_admin(session, admin_id)
        rows = session.execute(
            select(
                Donation.id,
                Donation.food_name,
                Donation.category,
                Donation.food_type,
                Donation.quantity_total,
                Donation.quantity_remaining,
                Donation.unit,
                Donation.portions_total,
                Donation.pickup_address,
                Donation.last_consumption_time,
                Donation.status,
            )
            .where(
                Donation.status.in_(OPEN_DONATION_STATUSES),
                Donation.quantity_remaining > 0,
                Donation.last_consumption_time > now,
            )
            .order_by(Donation.last_consumption_time.asc(), Donation.id.asc())
            .limit(limit)
        ).all()
        return [
            MatchableDonationOption(
                donation_id=row.id,
                food_name=row.food_name,
                category=row.category,
                food_type=row.food_type,
                quantity_total=row.quantity_total,
                quantity_remaining=row.quantity_remaining,
                unit=row.unit,
                portions_total=row.portions_total,
                pickup_address=row.pickup_address,
                last_consumption_time=row.last_consumption_time,
                status=row.status,
            )
            for row in rows
        ]


def list_donations_for_matching_donor(donor_id):
    """Return the donor's open donations for the donor matching selector.

    Selects only the fields used by the donor matching UI. Image data is
    never loaded. Closed, cancelled, expired or otherwise ineligible
    donations are excluded. The caller must be an active donor account.
    """
    with get_session() as session:
        caller = session.execute(
            select(User.id, User.role, User.is_active).where(User.id == donor_id)
        ).first()
        if (
            caller is None
            or not caller.is_active
            or caller.role != "donor"
        ):
            raise MatchingPermissionError(
                t("Only an active donor account can view matching donations.")
            )
    expire_overdue_donations(donor_id)
    now = _now()
    with get_session() as session:
        rows = session.execute(
            select(
                Donation.id,
                Donation.food_name,
                Donation.quantity_remaining,
                Donation.unit,
                Donation.status,
            )
            .where(
                Donation.donor_id == donor_id,
                Donation.status.in_(OPEN_DONATION_STATUSES),
                Donation.quantity_remaining > 0,
                Donation.last_consumption_time > now,
            )
            .order_by(Donation.created_at.desc(), Donation.id.desc())
        ).all()
        return [
            DonorMatchingDonation(
                id=row.id,
                food_name=row.food_name,
                quantity_remaining=row.quantity_remaining,
                unit=row.unit,
                status=row.status,
            )
            for row in rows
        ]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _get_active_verified_ngo(session, ngo_id) -> User:
    """Read-only check that matches _lock_ngo rules (no row lock)."""
    ngo = session.scalar(select(User).where(User.id == ngo_id))
    if ngo is None or ngo.role != "ngo" or not ngo.is_active:
        raise MatchingPermissionError(
            t("Only an active NGO account can view matching donations.")
        )
    profile = ngo.ngo_profile
    if profile is None or profile.verification_status != "verified":
        raise MatchingPermissionError(
            t("Your NGO must be verified before you can view matching donations.")
        )
    return ngo


def _ngo_open_capacity(session, ngo_id, profile) -> Decimal | None:
    daily = _decimal_prefix(profile.daily_capacity_portions)
    if daily is None or daily <= 0:
        return None
    used = session.scalar(
        select(func.coalesce(func.sum(Allocation.portions), 0)).where(
            Allocation.ngo_id == ngo_id,
            Allocation.status.in_(NGO_OPEN_ALLOCATION_STATUSES),
        )
    )
    used_decimal = _decimal_prefix(used) or Decimal("0")
    return daily - used_decimal


def _load_donation_for_matching(session, donation_id):
    row = session.execute(
        select(
            Donation.id,
            Donation.donor_id,
            Donation.status,
            Donation.quantity_remaining,
            Donation.portions_total,
            Donation.last_consumption_time,
            Donation.pickup_latitude,
            Donation.pickup_longitude,
        ).where(Donation.id == donation_id)
    ).first()
    if row is None:
        raise MatchingNotFoundError(t("Donation not found."))
    return row


def _authorize_donation_matcher(session, donation, user_id) -> None:
    caller = session.execute(
        select(User.id, User.role, User.is_active).where(User.id == user_id)
    ).first()
    if (
        caller is None
        or not caller.is_active
        or caller.role not in ("donor", "admin")
    ):
        raise MatchingPermissionError(
            t(
                "Only the donation's donor or an active administrator can view "
                "matching NGOs."
            )
        )
    if caller.role == "admin":
        _require_admin(session, user_id)
        return
    if caller.id != donation.donor_id:
        # Do not reveal that another donor's donation exists.
        raise MatchingNotFoundError(t("Donation not found."))
