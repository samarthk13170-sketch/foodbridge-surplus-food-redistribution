"""Rule-based priority scoring for FoodBridge donation matching.

Weights (configurable constants):
- Distance: 40%
- Urgency: 40%
- Capacity: 20%

All sub-scores are bounded between 0 and 100. Expired donations must be
filtered out before scoring; score_pair() also rejects them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from algorithms.distance import (
    DEFAULT_AVG_SPEED_KMH,
    DistanceValidationError,
    haversine_km,
    travel_minutes,
    validate_coordinates,
)
from utils.i18n import t, tf

DISTANCE_WEIGHT = 0.40
URGENCY_WEIGHT = 0.40
CAPACITY_WEIGHT = 0.20

URGENCY_WINDOW_HOURS = 24.0
MIN_SCORE = 0.0
MAX_SCORE = 100.0


class MatchScoringError(ValueError):
    """A scoring input is missing or not valid."""


class MatchInfeasibleError(MatchScoringError):
    """The pair cannot be matched (expired, outside area or too little time)."""


@dataclass(frozen=True)
class MatchScore:
    """Score result for one eligible NGO and donation pair."""

    distance_km: float
    travel_minutes: float
    minutes_left: float
    distance_score: float
    urgency_score: float
    capacity_score: float | None
    priority_score: float
    reasons: tuple[str, ...]


def _require_number(value, field: str) -> float:
    if value is None or isinstance(value, bool):
        raise MatchScoringError(
            tf("{field} is required and must be a number.", field=t(field))
        )
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise MatchScoringError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not math.isfinite(number):
        raise MatchScoringError(
            tf("{field} must be a finite number.", field=t(field))
        )
    return number


def _bound_score(value: float) -> float:
    return min(MAX_SCORE, max(MIN_SCORE, value))


def _require_score(value, field: str) -> float:
    score = _require_number(value, field)
    if not (MIN_SCORE <= score <= MAX_SCORE):
        raise MatchScoringError(
            tf("{field} must be between 0 and 100.", field=t(field))
        )
    return score


def distance_score(distance_km, service_area_km) -> float:
    """Score distance from 0 to 100.

    Formula: 100 * (1 - distance / service_area_km), bounded to 0-100.
    A distance at or beyond the service area scores 0.
    """
    distance = _require_number(distance_km, "Distance")
    area = _require_number(service_area_km, "Service area")
    if distance < 0:
        raise MatchScoringError(t("Distance cannot be negative."))
    if area <= 0:
        raise MatchScoringError(t("Service area must be greater than zero."))
    ratio = min(distance / area, 1.0)
    return _bound_score(MAX_SCORE * (1.0 - ratio))


def urgency_score(minutes_left, window_hours=URGENCY_WINDOW_HOURS) -> float:
    """Score urgency from 0 to 100 over a time window.

    Closer expiry gives a higher score. Minutes at or below 0 (expired)
    clamp to 100; minutes at or beyond the window clamp to 0.
    Expired donations are excluded by the service before scoring.
    """
    minutes = _require_number(minutes_left, "Minutes left")
    window = _require_number(window_hours, "Urgency window")
    if window <= 0:
        raise MatchScoringError(t("Urgency window must be greater than zero."))
    hours_left = max(0.0, minutes) / 60.0
    ratio = min(hours_left / window, 1.0)
    return _bound_score(MAX_SCORE * (1.0 - ratio))


def capacity_score(open_capacity_portions, portions_needed) -> float | None:
    """Score capacity fit from 0 to 100.

    Formula: 100 * min(1, open_capacity / portions_needed), bounded 0-100.
    An NGO that covers all needed portions scores 100. An NGO with zero open
    capacity scores 0.

    Return None when portion data is missing, not numeric, not finite, or
    when portions needed is zero or negative. The function never invents
    portion values. score_pair() counts a missing capacity score as 0 points.
    """
    if open_capacity_portions is None or portions_needed is None:
        return None
    try:
        open_capacity = _require_number(open_capacity_portions, "Open capacity")
        needed = _require_number(portions_needed, "Portions needed")
    except MatchScoringError:
        return None
    if open_capacity < 0 or needed <= 0:
        return None
    if open_capacity == 0:
        return MIN_SCORE
    return _bound_score(MAX_SCORE * min(open_capacity / needed, 1.0))


def priority_score(distance, urgency, capacity) -> float:
    """Return the weighted priority score rounded to one decimal.

    Formula: (Distance * 0.40) + (Urgency * 0.40) + (Capacity * 0.20).
    A missing capacity score (None) counts as 0 points.
    """
    d = _require_score(distance, "Distance score")
    u = _require_score(urgency, "Urgency score")
    c = 0.0 if capacity is None else _require_score(capacity, "Capacity score")
    total = (
        DISTANCE_WEIGHT * d
        + URGENCY_WEIGHT * u
        + CAPACITY_WEIGHT * c
    )
    return round(_bound_score(total), 1)


def match_sort_key(priority, distance_km, entity_id) -> tuple[float, float, int]:
    """Deterministic ranking key.

    Order: highest priority score, then shortest distance, then lowest ID.
    """
    return (
        -round(float(priority), 1),
        round(float(distance_km), 6),
        int(entity_id),
    )


def score_pair(
    *,
    ngo_latitude,
    ngo_longitude,
    service_area_km,
    open_capacity_portions,
    pickup_latitude,
    pickup_longitude,
    minutes_left,
    portions_needed,
    average_speed_kmh=DEFAULT_AVG_SPEED_KMH,
    urgency_window_hours=URGENCY_WINDOW_HOURS,
) -> MatchScore:
    """Score one NGO and donation pair.

    Raise DistanceValidationError for invalid coordinates,
    MatchScoringError for invalid scoring values, and MatchInfeasibleError
    when the donation is expired, the NGO is outside its service area, or
    estimated travel cannot finish before the last consumption time.
    """
    validate_coordinates(ngo_latitude, ngo_longitude)
    validate_coordinates(pickup_latitude, pickup_longitude)

    minutes = _require_number(minutes_left, "Minutes left")
    if minutes <= 0:
        raise MatchInfeasibleError(
            t("Donation has passed its last consumption time.")
        )
    area = _require_number(service_area_km, "Service area")
    if area <= 0:
        raise MatchScoringError(t("Service area must be greater than zero."))

    distance = haversine_km(
        ngo_latitude, ngo_longitude, pickup_latitude, pickup_longitude
    )
    if distance > area:
        raise MatchInfeasibleError(
            tf(
                "NGO is {distance:.1f} km away, beyond the service area of {area:g} km.",
                distance=distance,
                area=area,
            )
        )

    travel = travel_minutes(distance, average_speed_kmh)
    if travel >= minutes:
        raise MatchInfeasibleError(
            t(
                "Estimated travel time is not enough to collect before the "
                "last consumption time."
            )
        )

    dist_score = round(distance_score(distance, area), 1)
    urg_score = round(urgency_score(minutes, urgency_window_hours), 1)
    cap_raw = capacity_score(open_capacity_portions, portions_needed)
    cap_score = round(cap_raw, 1) if cap_raw is not None else None
    total = priority_score(dist_score, urg_score, cap_score)

    hours_left = minutes / 60.0
    reasons = [
        tf(
            "Distance: {distance:.1f} km of {area:g} km service area; "
            "estimated travel {travel:.0f} minutes at {speed:g} km/h "
            "straight-line.",
            distance=distance,
            area=area,
            travel=travel,
            speed=average_speed_kmh,
        ),
        tf(
            "Urgency: {hours:.1f} hours left before last consumption "
            "time; {urgency:.1f} of 100 on a {window:g}-hour window.",
            hours=hours_left,
            urgency=urg_score,
            window=urgency_window_hours,
        ),
    ]
    if cap_score is not None:
        open_value = _require_number(open_capacity_portions, "Open capacity")
        needed_value = _require_number(portions_needed, "Portions needed")
        if open_value >= needed_value:
            reasons.append(
                tf(
                    "Capacity: open capacity {open:.1f} portions covers the "
                    "{needed:.1f} portions needed; {score:.1f} of 100.",
                    open=open_value,
                    needed=needed_value,
                    score=cap_score,
                )
            )
        else:
            reasons.append(
                tf(
                    "Capacity: open capacity {open:.1f} of "
                    "{needed:.1f} portions needed; {score:.1f} of 100.",
                    open=open_value,
                    needed=needed_value,
                    score=cap_score,
                )
            )
        reasons.append(
            tf(
                "Priority: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + "
                "0.20 x {capacity:.1f} = {total:.1f} of 100.",
                distance=dist_score,
                urgency=urg_score,
                capacity=cap_score,
                total=total,
            )
        )
    else:
        reasons.append(
            t(
                "Capacity: portion data is missing or invalid; capacity score is "
                "not available and counts as 0 points."
            )
        )
        reasons.append(
            tf(
                "Priority: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + "
                "0.20 x 0.0 (capacity unavailable) = {total:.1f} of 100.",
                distance=dist_score,
                urgency=urg_score,
                total=total,
            )
        )

    return MatchScore(
        distance_km=distance,
        travel_minutes=travel,
        minutes_left=minutes,
        distance_score=dist_score,
        urgency_score=urg_score,
        capacity_score=cap_score,
        priority_score=total,
        reasons=tuple(reasons),
    )
