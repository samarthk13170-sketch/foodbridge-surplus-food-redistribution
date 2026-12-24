"""Unit tests for algorithms.matching scoring (no database)."""

from __future__ import annotations

import pytest

from algorithms.distance import DistanceValidationError, haversine_km
from algorithms.matching import (
    CAPACITY_WEIGHT,
    DISTANCE_WEIGHT,
    URGENCY_WEIGHT,
    URGENCY_WINDOW_HOURS,
    MatchInfeasibleError,
    MatchScoringError,
    capacity_score,
    distance_score,
    match_sort_key,
    priority_score,
    score_pair,
    urgency_score,
)


def test_scoring_weights_are_configurable_constants():
    assert DISTANCE_WEIGHT == 0.40
    assert URGENCY_WEIGHT == 0.40
    assert CAPACITY_WEIGHT == 0.20
    assert DISTANCE_WEIGHT + URGENCY_WEIGHT + CAPACITY_WEIGHT == pytest.approx(1.0)
    assert URGENCY_WINDOW_HOURS == 24.0


def test_distance_score_formula_and_bounds():
    assert distance_score(0, 25) == pytest.approx(100.0)
    assert distance_score(12.5, 25) == pytest.approx(50.0)
    assert distance_score(25, 25) == pytest.approx(0.0)
    assert distance_score(30, 25) == pytest.approx(0.0)
    assert distance_score(1.46, 25) == pytest.approx(94.16, abs=0.01)
    for distance in (0, 5, 12.5, 25, 100):
        score = distance_score(distance, 25)
        assert 0.0 <= score <= 100.0

    with pytest.raises(MatchScoringError):
        distance_score(-1, 25)
    with pytest.raises(MatchScoringError):
        distance_score(5, 0)
    with pytest.raises(MatchScoringError):
        distance_score(None, 25)
    with pytest.raises(MatchScoringError):
        distance_score(5, "bad")


def test_urgency_score_formula_and_bounds():
    assert urgency_score(0) == pytest.approx(100.0)
    assert urgency_score(720) == pytest.approx(50.0)  # 12 hours left
    assert urgency_score(1440) == pytest.approx(0.0)  # 24 hours left
    assert urgency_score(2880) == pytest.approx(0.0)
    assert urgency_score(-60) == pytest.approx(100.0)
    assert urgency_score(60) == pytest.approx(95.83, abs=0.01)
    assert urgency_score(720, window_hours=12) == pytest.approx(0.0)
    assert urgency_score(360, window_hours=12) == pytest.approx(50.0)
    for minutes in (-10, 0, 60, 720, 1440, 3000):
        assert 0.0 <= urgency_score(minutes) <= 100.0

    with pytest.raises(MatchScoringError):
        urgency_score(None)
    with pytest.raises(MatchScoringError):
        urgency_score(60, window_hours=0)
    with pytest.raises(MatchScoringError):
        urgency_score(float("nan"))


def test_capacity_score_formula_and_bounds():
    assert capacity_score(50, 50) == pytest.approx(100.0)
    assert capacity_score(100, 50) == pytest.approx(100.0)
    assert capacity_score(25, 50) == pytest.approx(50.0)
    assert capacity_score(10, 100) == pytest.approx(10.0)
    assert capacity_score(0, 50) == pytest.approx(0.0)
    for capacity in (0, 5, 50, 100, 500):
        score = capacity_score(capacity, 50)
        assert 0.0 <= score <= 100.0

    # Missing or invalid portion data never gets an invented score.
    assert capacity_score(None, 50) is None
    assert capacity_score(50, None) is None
    assert capacity_score("bad", 50) is None
    assert capacity_score(50, 0) is None
    assert capacity_score(50, -5) is None
    assert capacity_score(-1, 50) is None
    assert capacity_score(float("nan"), 50) is None
    assert capacity_score(float("inf"), 50) is None
    assert capacity_score(True, 50) is None


def test_priority_score_formula_and_bounds():
    assert priority_score(100, 100, 100) == pytest.approx(100.0)
    assert priority_score(0, 0, 0) == pytest.approx(0.0)
    assert priority_score(100, 0, 0) == pytest.approx(40.0)
    assert priority_score(0, 100, 0) == pytest.approx(40.0)
    assert priority_score(0, 0, 100) == pytest.approx(20.0)
    assert priority_score(60, 80, 50) == pytest.approx(66.0)
    # Missing capacity contributes 0 points and is not invented.
    assert priority_score(100, 100, None) == pytest.approx(80.0)

    with pytest.raises(MatchScoringError):
        priority_score(101, 0, 0)
    with pytest.raises(MatchScoringError):
        priority_score(0, -1, 0)
    with pytest.raises(MatchScoringError):
        priority_score(0, 0, 150)
    with pytest.raises(MatchScoringError):
        priority_score(None, 0, 0)


def _pair_kwargs(**overrides):
    values = {
        "ngo_latitude": 18.5308,
        "ngo_longitude": 73.8478,
        "service_area_km": 25.0,
        "open_capacity_portions": 100.0,
        "pickup_latitude": 18.5204,
        "pickup_longitude": 73.8567,
        "minutes_left": 60.0,
        "portions_needed": 50.0,
    }
    values.update(overrides)
    return values


def test_score_pair_returns_scores_distance_time_and_reasons():
    result = score_pair(**_pair_kwargs())
    expected_distance = haversine_km(18.5308, 73.8478, 18.5204, 73.8567)
    expected_travel = expected_distance / 30.0 * 60.0

    assert result.distance_km == pytest.approx(expected_distance)
    assert result.travel_minutes == pytest.approx(expected_travel)
    assert result.minutes_left == pytest.approx(60.0)
    assert result.distance_score == pytest.approx(94.0, abs=0.1)
    assert result.urgency_score == pytest.approx(95.8, abs=0.1)
    assert result.capacity_score == pytest.approx(100.0)
    expected_priority = round(
        0.40 * result.distance_score
        + 0.40 * result.urgency_score
        + 0.20 * result.capacity_score,
        1,
    )
    assert result.priority_score == pytest.approx(expected_priority)
    assert 90.0 < result.priority_score <= 100.0
    assert len(result.reasons) == 4
    joined = " ".join(result.reasons).lower()
    assert "distance" in joined and "urgency" in joined
    assert "capacity" in joined and "priority" in joined
    assert "straight-line" in joined


def test_score_pair_partial_capacity_and_missing_capacity():
    partial = score_pair(**_pair_kwargs(open_capacity_portions=25.0))
    assert partial.capacity_score == pytest.approx(50.0)
    assert partial.priority_score == pytest.approx(
        round(0.40 * partial.distance_score + 0.40 * partial.urgency_score + 0.20 * 50.0, 1)
    )

    missing = score_pair(**_pair_kwargs(open_capacity_portions=None))
    assert missing.capacity_score is None
    assert missing.priority_score == pytest.approx(
        round(0.40 * missing.distance_score + 0.40 * missing.urgency_score, 1)
    )
    assert any("missing" in reason.lower() for reason in missing.reasons)


def test_score_pair_rejects_ineligible_pairs():
    # Expired donation.
    with pytest.raises(MatchInfeasibleError):
        score_pair(**_pair_kwargs(minutes_left=0))
    with pytest.raises(MatchInfeasibleError):
        score_pair(**_pair_kwargs(minutes_left=-5))

    # Outside service area.
    with pytest.raises(MatchInfeasibleError):
        score_pair(**_pair_kwargs(service_area_km=1.0))

    # Travel time does not fit before last consumption time.
    with pytest.raises(MatchInfeasibleError):
        score_pair(**_pair_kwargs(minutes_left=1.0))

    # Invalid coordinates and values.
    with pytest.raises(DistanceValidationError):
        score_pair(**_pair_kwargs(ngo_latitude=None))
    with pytest.raises(DistanceValidationError):
        score_pair(**_pair_kwargs(pickup_latitude=95.0))
    with pytest.raises(MatchScoringError):
        score_pair(**_pair_kwargs(service_area_km=0))

    # Invalid capacity data is handled safely without inventing a score.
    invalid_capacity = score_pair(**_pair_kwargs(open_capacity_portions="bad"))
    assert invalid_capacity.capacity_score is None
    assert 0.0 <= invalid_capacity.priority_score <= 100.0


def test_deterministic_tie_breaking():
    # Higher score first.
    assert match_sort_key(90.0, 10.0, 2) < match_sort_key(80.0, 1.0, 1)
    # Same score: shorter distance first.
    assert match_sort_key(90.0, 5.0, 9) < match_sort_key(90.0, 6.0, 1)
    # Same score and distance: lower ID first.
    assert match_sort_key(90.0, 5.0, 2) < match_sort_key(90.0, 5.0, 3)

    items = [
        {"score": 90.0, "distance": 5.0, "id": 3},
        {"score": 90.0, "distance": 5.0, "id": 1},
        {"score": 90.0, "distance": 4.0, "id": 9},
        {"score": 95.0, "distance": 20.0, "id": 8},
    ]
    ordered = sorted(
        items,
        key=lambda item: match_sort_key(item["score"], item["distance"], item["id"]),
    )
    assert [item["id"] for item in ordered] == [8, 9, 1, 3]
