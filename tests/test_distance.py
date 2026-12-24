"""Unit tests for algorithms.distance (no database)."""

from __future__ import annotations

import math

import pytest

from algorithms.distance import (
    DEFAULT_AVG_SPEED_KMH,
    EARTH_RADIUS_KM,
    KM_PER_DEGREE_LATITUDE,
    DistanceValidationError,
    bounding_box,
    estimate_travel_minutes,
    haversine_km,
    is_valid_coordinate_pair,
    travel_minutes,
    validate_coordinates,
)


def test_haversine_zero_and_symmetry():
    assert haversine_km(18.5204, 73.8567, 18.5204, 73.8567) == pytest.approx(0.0, abs=1e-9)
    forward = haversine_km(18.5204, 73.8567, 18.5308, 73.8478)
    reverse = haversine_km(18.5308, 73.8478, 18.5204, 73.8567)
    assert forward == pytest.approx(reverse, rel=1e-12)
    # Default Pune donor and NGO coordinates are about 1.49 km apart.
    assert forward == pytest.approx(1.49, abs=0.05)


def test_haversine_one_degree_latitude_and_equator_longitude():
    one_degree = KM_PER_DEGREE_LATITUDE
    assert haversine_km(0.0, 0.0, 1.0, 0.0) == pytest.approx(one_degree, abs=0.01)
    assert haversine_km(0.0, 0.0, 0.0, 1.0) == pytest.approx(one_degree, abs=0.01)
    assert one_degree == pytest.approx(math.radians(1.0) * EARTH_RADIUS_KM)


def test_haversine_known_longer_distance():
    # Mumbai to Pune is about 119 km straight-line.
    distance = haversine_km(19.0760, 72.8777, 18.5204, 73.8567)
    assert 115.0 < distance < 125.0


@pytest.mark.parametrize(
    "lat,lon",
    [
        (None, 73.8),
        (18.5, None),
        ("not-a-number", 73.8),
        (18.5, "not-a-number"),
        (float("nan"), 73.8),
        (18.5, float("inf")),
        (91.0, 73.8),
        (-91.0, 73.8),
        (18.5, 181.0),
        (18.5, -181.0),
        (True, 73.8),
        ([], 73.8),
    ],
)
def test_invalid_coordinates_raise(lat, lon):
    with pytest.raises(DistanceValidationError):
        validate_coordinates(lat, lon)
    with pytest.raises(DistanceValidationError):
        haversine_km(lat, lon, 18.52, 73.85)
    assert is_valid_coordinate_pair(lat, lon) is False


def test_valid_edge_coordinates():
    assert validate_coordinates(-90, -180) == (-90.0, -180.0)
    assert validate_coordinates(90, 180) == (90.0, 180.0)
    assert validate_coordinates("18.5", "73.8") == (18.5, 73.8)
    assert is_valid_coordinate_pair(18.5204, 73.8567) is True
    assert haversine_km(90, 0, -90, 0) == pytest.approx(
        math.pi * EARTH_RADIUS_KM, rel=1e-6
    )


def test_travel_time_estimate():
    assert DEFAULT_AVG_SPEED_KMH == 30.0
    assert travel_minutes(0) == pytest.approx(0.0)
    assert travel_minutes(30) == pytest.approx(60.0)
    assert travel_minutes(15) == pytest.approx(30.0)
    assert travel_minutes(10, speed_kmh=20) == pytest.approx(30.0)
    assert estimate_travel_minutes(18.5204, 73.8567, 18.5308, 73.8478) == pytest.approx(
        haversine_km(18.5204, 73.8567, 18.5308, 73.8478) / 30.0 * 60.0
    )


@pytest.mark.parametrize(
    "distance,speed",
    [
        (-1, 30),
        (None, 30),
        ("bad", 30),
        (float("nan"), 30),
        (10, 0),
        (10, -5),
        (10, None),
        (10, float("inf")),
    ],
)
def test_travel_time_rejects_invalid_values(distance, speed):
    with pytest.raises(DistanceValidationError):
        travel_minutes(distance, speed)


def test_bounding_box_contains_radius_and_clamps():
    min_lat, max_lat, min_lon, max_lon = bounding_box(18.5204, 73.8567, 25.0)
    assert min_lat < 18.5204 < max_lat
    assert min_lon < 73.8567 < max_lon
    assert max_lat - min_lat == pytest.approx(2 * 25.0 / KM_PER_DEGREE_LATITUDE)

    same = bounding_box(18.5204, 73.8567, 0.0)
    assert same == (18.5204, 18.5204, 73.8567, 73.8567)

    polar = bounding_box(90.0, 0.0, 100.0)
    assert polar[0] >= -90.0 and polar[1] <= 90.0
    assert polar[2] >= -180.0 and polar[3] <= 180.0

    # A point at distance <= radius stays inside the box.
    box = bounding_box(18.5204, 73.8567, 10.0)
    assert box[0] <= 18.5308 <= box[1]
    assert box[2] <= 73.8478 <= box[3]


def test_bounding_box_rejects_invalid_inputs():
    with pytest.raises(DistanceValidationError):
        bounding_box(None, 73.8, 10)
    with pytest.raises(DistanceValidationError):
        bounding_box(18.5, 73.8, -1)
    with pytest.raises(DistanceValidationError):
        bounding_box(18.5, 73.8, float("nan"))
