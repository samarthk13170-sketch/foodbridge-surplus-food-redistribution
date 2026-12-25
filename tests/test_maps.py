"""Pure tests for the Folium map builders (no database or Streamlit runtime)."""

from __future__ import annotations

from utils.maps import (
    build_foodbridge_map,
    build_location_picker_map,
    picker_clicked_coordinates,
    valid_coordinates,
)


def _donation(**overrides):
    values = {
        "latitude": 18.5204,
        "longitude": 73.8567,
        "food_name": "Dal and rice",
        "status": "available",
        "extra_rows": [("Pickup address", "1 Test Road")],
    }
    values.update(overrides)
    return values


def _ngo(**overrides):
    values = {
        "organization_name": "Helping Hands NGO",
        "city": "Pune",
        "state": "Maharashtra",
        "latitude": 18.5308,
        "longitude": 73.8478,
        "service_area_km": 25,
        "is_accepting": True,
        "verification_status": "verified",
    }
    values.update(overrides)
    return values


def test_valid_coordinates_accepts_good_values_and_rejects_bad_ones():
    assert valid_coordinates(18.5204, 73.8567) == (18.5204, 73.8567)
    assert valid_coordinates("18.5", "73.8") == (18.5, 73.8)
    assert valid_coordinates(None, 73.8) is None
    assert valid_coordinates("abc", 73.8) is None
    assert valid_coordinates(91, 73.8) is None
    assert valid_coordinates(18.5, 181) is None
    assert valid_coordinates(float("nan"), 73.8) is None


def test_map_renders_donation_and_ngo_markers_without_database():
    foodbridge_map = build_foodbridge_map(
        donations=[_donation()],
        ngos=[_ngo()],
    )
    html = foodbridge_map.get_root().render()
    assert "Dal and rice" in html
    assert "Helping Hands NGO" in html
    assert "Pickup locations" in html
    assert "NGO locations" in html
    assert "25 km service area" in html


def test_service_areas_can_be_hidden():
    with_areas = build_foodbridge_map(ngos=[_ngo()]).get_root().render()
    without_areas = build_foodbridge_map(
        ngos=[_ngo()], show_service_areas=False
    ).get_root().render()
    assert "25 km service area" in with_areas
    assert "25 km service area" not in without_areas


def test_markers_escape_html_in_names_and_addresses():
    unsafe = _donation(
        food_name="<script>alert('x')</script>",
        extra_rows=[("Pickup address", "<b>bad</b>")],
    )
    html = build_foodbridge_map(donations=[unsafe]).get_root().render()
    assert "<script>alert('x')</script>" not in html
    assert "&lt;script&gt;" in html


def test_invalid_or_missing_coordinates_are_skipped():
    foodbridge_map = build_foodbridge_map(
        donations=[_donation(latitude=None), _donation(latitude=95)],
        ngos=[_ngo(longitude="bad")],
    )
    html = foodbridge_map.get_root().render()
    assert "Dal and rice" not in html
    assert "Helping Hands NGO" not in html
    assert "Pickup locations" not in html


def test_allocation_points_render_in_their_own_layer():
    point = _donation(food_name="Pickup task", status="pickup_scheduled")
    html = build_foodbridge_map(allocation_points=[point]).get_root().render()
    assert "Pickup task" in html
    assert "pickup scheduled" in html.lower()


def test_location_picker_builds_and_reads_clicked_coordinates():
    picker_map = build_location_picker_map(18.5204, 73.8567)
    html = picker_map.get_root().render()
    assert "Selected location" in html
    assert "Show my current location" in html

    assert picker_clicked_coordinates(
        {"last_clicked": {"lat": 18.52, "lng": 73.85}}
    ) == (18.52, 73.85)
    assert picker_clicked_coordinates({"last_clicked": None}) is None
    assert picker_clicked_coordinates({}) is None
    assert picker_clicked_coordinates(None) is None
    assert picker_clicked_coordinates(
        {"last_clicked": {"lat": 200, "lng": 73.85}}
    ) is None
