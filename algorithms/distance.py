"""Straight-line distance and travel-time helpers for FoodBridge.

Distance uses the Haversine formula on a spherical Earth (radius 6371 km).
Travel time is an estimate from straight-line distance at a configurable
average speed (default 30 km/h). It is NOT road navigation, traffic or route
distance. Real pickup routes can be longer, so the estimate is a planning
guide only.
"""

from __future__ import annotations

import math

from utils.i18n import t, tf

EARTH_RADIUS_KM = 6371.0
DEFAULT_AVG_SPEED_KMH = 30.0
KM_PER_DEGREE_LATITUDE = math.radians(1.0) * EARTH_RADIUS_KM


class DistanceValidationError(ValueError):
    """A coordinate, distance, radius or speed value is missing or not valid."""


def _to_finite_float(value, field: str) -> float:
    if value is None or isinstance(value, bool):
        raise DistanceValidationError(
            tf("{field} is required and must be a number.", field=t(field))
        )
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise DistanceValidationError(
            tf("{field} must be a number.", field=t(field))
        ) from None
    if not math.isfinite(number):
        raise DistanceValidationError(
            tf("{field} must be a finite number.", field=t(field))
        )
    return number


def validate_coordinates(latitude, longitude) -> tuple[float, float]:
    """Validate and return (latitude, longitude) as floats.

    Raise DistanceValidationError when a value is missing, not a number,
    not finite, or outside latitude [-90, 90] or longitude [-180, 180].
    """
    lat = _to_finite_float(latitude, "Latitude")
    lon = _to_finite_float(longitude, "Longitude")
    if not (-90.0 <= lat <= 90.0):
        raise DistanceValidationError(t("Latitude must be between -90 and 90."))
    if not (-180.0 <= lon <= 180.0):
        raise DistanceValidationError(t("Longitude must be between -180 and 180."))
    return lat, lon


def is_valid_coordinate_pair(latitude, longitude) -> bool:
    """Return True when both coordinates are valid, else False."""
    try:
        validate_coordinates(latitude, longitude)
        return True
    except DistanceValidationError:
        return False


def haversine_km(latitude1, longitude1, latitude2, longitude2) -> float:
    """Return straight-line distance in kilometres between two coordinates.

    Raise DistanceValidationError for missing or invalid coordinates.
    """
    lat1, lon1 = validate_coordinates(latitude1, longitude1)
    lat2, lon2 = validate_coordinates(latitude2, longitude2)

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    # Clamp for tiny floating-point rounding errors at opposite points.
    a = min(1.0, max(0.0, a))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_KM * c


def travel_minutes(distance_km, speed_kmh=DEFAULT_AVG_SPEED_KMH) -> float:
    """Estimate travel time in minutes from straight-line distance.

    This is an estimate only. It does not use roads, traffic or routes.
    """
    distance = _to_finite_float(distance_km, "Distance")
    speed = _to_finite_float(speed_kmh, "Average speed")
    if distance < 0:
        raise DistanceValidationError(t("Distance cannot be negative."))
    if speed <= 0:
        raise DistanceValidationError(
            t("Average speed must be greater than zero.")
        )
    return (distance / speed) * 60.0


def estimate_travel_minutes(
    latitude1,
    longitude1,
    latitude2,
    longitude2,
    speed_kmh=DEFAULT_AVG_SPEED_KMH,
) -> float:
    """Return straight-line travel time in minutes between two coordinates."""
    distance = haversine_km(latitude1, longitude1, latitude2, longitude2)
    return travel_minutes(distance, speed_kmh)


def bounding_box(latitude, longitude, radius_km) -> tuple[float, float, float, float]:
    """Return (min_lat, max_lat, min_lon, max_lon) for a coarse prefilter.

    The box is only an approximation to reduce database rows. Always run the
    exact haversine check on the remaining candidates. Boxes that cross the
    antimeridian are clamped to [-180, 180] longitude.
    """
    lat, lon = validate_coordinates(latitude, longitude)
    radius = _to_finite_float(radius_km, "Radius")
    if radius < 0:
        raise DistanceValidationError(t("Radius cannot be negative."))

    lat_delta = radius / KM_PER_DEGREE_LATITUDE
    cos_lat = math.cos(math.radians(lat))
    if abs(cos_lat) < 1e-9:
        lon_delta = 180.0
    else:
        lon_delta = radius / (KM_PER_DEGREE_LATITUDE * abs(cos_lat))

    min_lat = max(-90.0, lat - lat_delta)
    max_lat = min(90.0, lat + lat_delta)
    min_lon = max(-180.0, lon - lon_delta)
    max_lon = min(180.0, lon + lon_delta)
    return min_lat, max_lat, min_lon, max_lon
