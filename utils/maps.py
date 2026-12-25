"""Interactive maps for FoodBridge (Folium + streamlit-folium).

No paid API or map key is needed. Maps show pickup points, NGO locations and
NGO service areas. A location picker lets the user click the map to capture
latitude and longitude, and includes a "show my location" button that uses
the browser's own geolocation (after the user allows it).

Data is passed in as plain dicts, so the builder functions are easy to test
without a database or Streamlit runtime.
"""

from __future__ import annotations

import html
import math

import folium
from folium.plugins import LocateControl

DEFAULT_CENTER = (20.5937, 78.9629)  # India
DEFAULT_ZOOM = 5
MAP_HEIGHT = 480
PICKER_HEIGHT = 420

DONATION_COLORS = {
    "available": "green",
    "partially_allocated": "orange",
    "fully_allocated": "blue",
    "distributed": "purple",
    "expired": "gray",
    "cancelled": "red",
}

ALLOCATION_COLORS = {
    "accepted": "orange",
    "pickup_scheduled": "blue",
    "collected": "green",
    "distributed": "purple",
    "cancelled": "red",
    "expired": "gray",
}

NGO_COLOR = "cadetblue"


def valid_coordinates(latitude, longitude):
    """Return (lat, lon) as floats when valid, otherwise None."""
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    if lat < -90 or lat > 90 or lon < -180 or lon > 180:
        return None
    return lat, lon


def _escape(value) -> str:
    return html.escape(str(value if value is not None else ""))


def _popup_html(title: str, rows: list[tuple[str, object]]) -> str:
    parts = [f"<div style='min-width:180px'><b>{_escape(title)}</b>"]
    for label, value in rows:
        parts.append(
            f"<br><span style='color:#555'>{_escape(label)}:</span> "
            f"{_escape(value)}"
        )
    parts.append("</div>")
    return "".join(parts)


def _add_donation_marker(group, point: dict, color: str | None = None) -> None:
    coords = valid_coordinates(point.get("latitude"), point.get("longitude"))
    if coords is None:
        return
    status = str(point.get("status") or "")
    marker_color = color or DONATION_COLORS.get(status, "green")
    rows = [("Status", status.replace("_", " ").title() if status else "")]
    for label, value in point.get("extra_rows", ()):
        rows.append((label, value))
    folium.Marker(
        location=list(coords),
        tooltip=_escape(point.get("food_name") or point.get("title") or "Donation"),
        popup=folium.Popup(
            _popup_html(point.get("food_name") or point.get("title") or "Donation", rows),
            max_width=280,
        ),
        icon=folium.Icon(color=marker_color, icon="cutlery", prefix="fa"),
    ).add_to(group)


def _add_ngo_marker(group, point: dict, show_service_areas: bool = True) -> None:
    coords = valid_coordinates(point.get("latitude"), point.get("longitude"))
    if coords is None:
        return
    rows = []
    if point.get("city"):
        rows.append(("City", point.get("city")))
    if point.get("verification_status") is not None:
        rows.append(("Verification", point.get("verification_status")))
    if point.get("is_accepting") is not None:
        rows.append(("Accepting donations", "Yes" if point.get("is_accepting") else "No"))
    if point.get("service_area_km") is not None:
        rows.append(("Service area", f"{point.get('service_area_km')} km"))
    for label, value in point.get("extra_rows", ()):
        rows.append((label, value))
    name = point.get("organization_name") or point.get("title") or "NGO"
    folium.Marker(
        location=list(coords),
        tooltip=_escape(name),
        popup=folium.Popup(_popup_html(name, rows), max_width=280),
        icon=folium.Icon(color=NGO_COLOR, icon="home", prefix="fa"),
    ).add_to(group)

    if show_service_areas and point.get("show_service_area", True):
        try:
            radius_km = float(point.get("service_area_km") or 0)
        except (TypeError, ValueError):
            radius_km = 0
        if radius_km > 0:
            folium.Circle(
                location=list(coords),
                radius=radius_km * 1000,
                color=NGO_COLOR,
                fill=True,
                fill_opacity=0.06,
                weight=1,
                tooltip=f"{name}: {radius_km:g} km service area",
            ).add_to(group)


def build_foodbridge_map(
    donations=(),
    ngos=(),
    *,
    center: tuple[float, float] | None = None,
    zoom: int | None = None,
    show_service_areas: bool = True,
    allocation_points=(),
) -> folium.Map:
    """Build a map with donation pickup points, NDGO locations and areas.

    Each donation point is a dict with latitude, longitude, food_name, status
    and optional extra_rows. Each NGO point is a dict with latitude, longitude,
    organization_name, city, verification_status, is_accepting and
    service_area_km. Allocation points use the same shape as donations plus a
    status. Invalid or missing coordinates are skipped.
    """
    positions: list[tuple[float, float]] = []

    def _collect(points, key_lat="latitude", key_lon="longitude"):
        for point in points or ():
            coords = valid_coordinates(point.get(key_lat), point.get(key_lon))
            if coords is not None:
                positions.append(coords)

    donations = list(donations or ())
    ngos = list(ngos or ())
    allocation_points = list(allocation_points or ())
    _collect(donations)
    _collect(ngos)
    _collect(allocation_points)

    if center is not None and valid_coordinates(center[0], center[1]):
        map_center = valid_coordinates(center[0], center[1])
        map_zoom = zoom or 12
    elif positions:
        avg_lat = sum(p[0] for p in positions) / len(positions)
        avg_lon = sum(p[1] for p in positions) / len(positions)
        map_center = (avg_lat, avg_lon)
        map_zoom = zoom or 11
    else:
        map_center = DEFAULT_CENTER
        map_zoom = zoom or DEFAULT_ZOOM

    foodbridge_map = folium.Map(location=list(map_center), zoom_start=map_zoom)

    pickup_group = folium.FeatureGroup(name="Pickup locations")
    ngo_group = folium.FeatureGroup(name="NGO locations")
    allocation_group = folium.FeatureGroup(name="My pickup tasks")

    for point in donations:
        _add_donation_marker(pickup_group, point)
    for point in ngos:
        _add_ngo_marker(ngo_group, point, show_service_areas=show_service_areas)
    for point in allocation_points:
        status = str(point.get("status") or "")
        _add_donation_marker(
            allocation_group,
            point,
            color=ALLOCATION_COLORS.get(status, "blue"),
        )

    if donations:
        pickup_group.add_to(foodbridge_map)
    if ngos:
        ngo_group.add_to(foodbridge_map)
    if allocation_points:
        allocation_group.add_to(foodbridge_map)

    if positions and len(positions) > 1:
        folium.LayerControl(collapsed=True).add_to(foodbridge_map)
        try:
            foodbridge_map.fit_bounds(
                [
                    [min(p[0] for p in positions), min(p[1] for p in positions)],
                    [max(p[0] for p in positions), max(p[1] for p in positions)],
                ],
                padding=(20, 20),
            )
        except Exception:
            pass
    elif positions:
        foodbridge_map.location = list(positions[0])

    return foodbridge_map


def render_foodbridge_map(foodbridge_map: folium.Map, *, key: str) -> dict:
    """Show a Folium map in Streamlit and return the click result."""
    from streamlit_folium import st_folium

    result = st_folium(
        foodbridge_map,
        key=key,
        height=MAP_HEIGHT,
        use_container_width=True,
        returned_objects=["last_clicked"],
    )
    return result or {}


def build_location_picker_map(
    current_lat=None,
    current_lon=None,
    *,
    zoom: int = 13,
) -> folium.Map:
    """Build a map with a click marker and a browser 'show my location' button."""
    coords = valid_coordinates(current_lat, current_lon)
    if coords is None:
        map_center = DEFAULT_CENTER
        map_zoom = DEFAULT_ZOOM
    else:
        map_center = coords
        map_zoom = zoom

    picker_map = folium.Map(location=list(map_center), zoom_start=map_zoom)
    try:
        LocateControl(
            strings={
                "title": "Show my current location",
                "popup": "Your location",
            },
            keepCurrentZoomLevel=False,
        ).add_to(picker_map)
    except Exception:
        pass
    if coords is not None:
        folium.Marker(
            location=list(coords),
            tooltip="Selected location",
            icon=folium.Icon(color="red", icon="map-marker", prefix="fa"),
        ).add_to(picker_map)
    return picker_map


def picker_clicked_coordinates(result: dict | None) -> tuple[float, float] | None:
    """Return (lat, lon) from a streamlit-folium result when the map was clicked."""
    if not result:
        return None
    clicked = result.get("last_clicked")
    if not isinstance(clicked, dict):
        return None
    return valid_coordinates(clicked.get("lat"), clicked.get("lng"))


def render_location_picker(
    *,
    key: str,
    current_lat=None,
    current_lon=None,
    zoom: int = 13,
) -> tuple[float, float] | None:
    """Render the location picker and return clicked coordinates, if any."""
    from streamlit_folium import st_folium

    picker_map = build_location_picker_map(
        current_lat, current_lon, zoom=zoom
    )
    result = st_folium(
        picker_map,
        key=key,
        height=PICKER_HEIGHT,
        use_container_width=True,
        returned_objects=["last_clicked"],
    )
    return picker_clicked_coordinates(result)
