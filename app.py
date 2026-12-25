"""FoodBridge Streamlit app: authentication and donor donation management.

Stage 2: login, donor and NGO registration, role-aware landing.
Stage 3: donor donation management (create, list with filters, edit, cancel,
status lifecycle and food safety notices).
"""

from __future__ import annotations

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from datetime import datetime, timedelta

from services.auth_service import (
    DONOR_TYPES,
    AuthError,
    ValidationError,
    authenticate,
    register_donor,
    register_ngo,
)
from services.donation_service import (
    CATEGORIES,
    CATEGORY_LABELS,
    DONATION_STATUSES,
    FOOD_TYPES,
    FOOD_TYPE_LABELS,
    STATUS_LABELS,
    UNITS,
    UNIT_LABELS,
    DonationError,
    can_cancel_donation,
    can_edit_donation,
    cancel_donation,
    create_donation,
    get_status_history,
    list_donations,
    update_donation,
)
from services.allocation_service import (
    AllocationError,
    AllocationNotFoundError,
    AllocationPermissionError,
    AllocationStateError,
    AllocationValidationError,
    accept_donation,
    cancel_allocation,
    get_allocation,
    get_donation_for_ngo,
    get_ngo_open_capacity,
    list_available_donations,
    list_ngo_allocations,
    mark_collected,
    mark_distributed,
    schedule_pickup,
)
from services.admin_service import (
    AdminError,
    AdminPermissionError,
    AdminValidationError,
    approve_ngo,
    get_admin_dashboard_stats,
    get_ngo_dashboard_stats,
    list_all_allocations,
    list_all_donations,
    list_all_users,
    list_ngos_by_status,
    list_pending_ngos,
    reject_ngo,
    toggle_user_active,
    update_ngo_profile,
)
from services.matching_service import (
    MatchingError,
    find_matching_donations,
    find_matching_ngos_for_donation,
    list_donations_for_matching_admin,
    list_donations_for_matching_donor,
)
from services.notification_service import (
    NotificationError,
    get_notification_history,
    get_unread_notification_count,
    mark_all_notifications_read,
    mark_notification_read,
)
from algorithms.distance import haversine_km
from database.models import Donation
from services.map_service import (
    MapPermissionError,
    list_ngo_allocation_pickups,
    list_verified_ngos_for_donor,
)
from utils.config import MissingSettingError
from utils.i18n import render_language_selector, t
from utils.maps import (
    build_foodbridge_map,
    render_foodbridge_map,
    render_location_picker,
)
from utils.session import (
    get_signed_in_user,
    has_role,
    role_label,
    sign_in,
    sign_out,
)

st.set_page_config(page_title="FoodBridge", page_icon="🍱", layout="wide")

DONOR_TYPE_LABELS = {
    "restaurant": "Restaurant",
    "hotel": "Hotel",
    "event_organizer": "Event organizer",
    "canteen": "Canteen",
    "bakery": "Bakery",
    "grocery": "Grocery store",
    "household": "Household",
    "other": "Other",
}

PASSWORD_HELP = "At least 8 characters. Include one letter and one number. Maximum 72 bytes."


def _handle_db_error(exc: SQLAlchemyError) -> None:
    st.error("The database is not reachable right now. Please try again in a moment.")


def _show_config_error() -> None:
    st.error(
        "The app is not configured yet. Add DATABASE_URL to the app "
        "secrets or to the local .env file."
    )


def _render_login() -> None:
    st.subheader(t("Log in"))
    with st.form("login_form"):
        email = st.text_input(t("Email"), key="login_email")
        password = st.text_input(t("Password"), type="password", key="login_password")
        submitted = st.form_submit_button(t("Log in"), type="primary", width="stretch")

    if not submitted:
        return

    try:
        user = authenticate(email, password)
    except AuthError as exc:
        st.error(str(exc))
    except MissingSettingError:
        _show_config_error()
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    else:
        sign_in(user)
        st.rerun()


def _render_donor_registration() -> None:
    st.subheader(t("Register as a food donor"))
    st.caption(t("Restaurants, hotels, event organizers and others can list surplus food."))
    with st.form("donor_register_form"):
        st.markdown(f"**{t('Account')}**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input(t("Full name"), key="donor_full_name")
            email = st.text_input(t("Email"), key="donor_email")
        with col2:
            phone = st.text_input(t("Phone (optional)"), key="donor_phone")
            password = st.text_input(
                t("Password"), type="password", key="donor_password", help=PASSWORD_HELP
            )
            confirm = st.text_input(
                t("Confirm password"), type="password", key="donor_confirm_password"
            )

        st.markdown(f"**{t('Organization and location')}**")
        col1, col2 = st.columns(2)
        with col1:
            organization_name = st.text_input(t("Organization name"), key="donor_org")
            donor_type = st.selectbox(
                t("Donor type"),
                options=list(DONOR_TYPES),
                key="donor_type",
            )
            contact_person = st.text_input(
                t("Contact person (optional)"), key="donor_contact_person"
            )
            city = st.text_input(t("City"), key="donor_city")
        with col2:
            address = st.text_area(t("Pickup address"), key="donor_address", height=100)
            state = st.text_input(t("State (optional)"), key="donor_state")
            pincode = st.text_input(t("Pincode (optional)"), key="donor_pincode")

        col1, col2 = st.columns(2)
        with col1:
            latitude = st.number_input(
                t("Latitude"),
                min_value=-90.0,
                max_value=90.0,
                value=None,
                step=0.0001,
                format="%.6f",
                placeholder="e.g. 18.5204",
                key="donor_latitude",
                help="From Google Maps: right-click the pickup point and copy the coordinates.",
            )
        with col2:
            longitude = st.number_input(
                t("Longitude"),
                min_value=-180.0,
                max_value=180.0,
                value=None,
                step=0.0001,
                format="%.6f",
                placeholder="e.g. 73.8567",
                key="donor_longitude",
            )

        submitted = st.form_submit_button(
            t("Create donor account"), type="primary", width="stretch"
        )

    if not submitted:
        return

    if password != confirm:
        st.error(t("Passwords do not match."))
        return

    try:
        user = register_donor(
            email=email,
            password=password,
            full_name=full_name,
            organization_name=organization_name,
            donor_type=donor_type,
            address=address,
            city=city,
            latitude=latitude,
            longitude=longitude,
            phone=phone,
            contact_person=contact_person,
            state=state,
            pincode=pincode,
        )
    except ValidationError as exc:
        st.error(str(exc))
    except MissingSettingError:
        _show_config_error()
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error(t("Registration failed. Please try again."))
    else:
        sign_in(user)
        st.rerun()


def _render_ngo_registration() -> None:
    st.subheader(t("Register as an NGO"))
    st.caption(
        t(
            "Submit your organization details for verification. An administrator "
            "reviews the request before your NGO becomes active for matching."
        )
    )
    with st.form("ngo_register_form"):
        st.markdown(f"**{t('Account')}**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input(t("Full name"), key="ngo_full_name")
            email = st.text_input(t("Email"), key="ngo_email")
        with col2:
            phone = st.text_input(t("Phone (optional)"), key="ngo_phone")
            password = st.text_input(
                t("Password"), type="password", key="ngo_password", help=PASSWORD_HELP
            )
            confirm = st.text_input(
                t("Confirm password"), type="password", key="ngo_confirm_password"
            )

        st.markdown(f"**{t('Organization and location')}**")
        col1, col2 = st.columns(2)
        with col1:
            organization_name = st.text_input(t("NGO name"), key="ngo_org")
            registration_number = st.text_input(
                t("Registration number"), key="ngo_registration_number"
            )
            contact_person = st.text_input(
                t("Contact person (optional)"), key="ngo_contact_person"
            )
            city = st.text_input(t("City"), key="ngo_city")
        with col2:
            address = st.text_area(t("Organization address"), key="ngo_address", height=100)
            state = st.text_input(t("State (optional)"), key="ngo_state")
            pincode = st.text_input(t("Pincode (optional)"), key="ngo_pincode")

        col1, col2 = st.columns(2)
        with col1:
            latitude = st.number_input(
                t("Latitude"),
                min_value=-90.0,
                max_value=90.0,
                value=None,
                step=0.0001,
                format="%.6f",
                placeholder="e.g. 18.5204",
                key="ngo_latitude",
                help="From Google Maps: right-click the NGO location and copy the coordinates.",
            )
        with col2:
            longitude = st.number_input(
                t("Longitude"),
                min_value=-180.0,
                max_value=180.0,
                value=None,
                step=0.0001,
                format="%.6f",
                placeholder="e.g. 73.8567",
                key="ngo_longitude",
            )

        col1, col2 = st.columns(2)
        with col1:
            service_area_km = st.number_input(
                t("Service area (km)"),
                min_value=1.0,
                max_value=200.0,
                value=20.0,
                step=1.0,
                key="ngo_service_area",
            )
        with col2:
            daily_capacity = st.number_input(
                t("Daily capacity (meal portions)"),
                min_value=1.0,
                value=50.0,
                step=1.0,
                key="ngo_daily_capacity",
            )

        verification_details = st.text_area(
            t("Verification details"),
            height=120,
            key="ngo_verification_details",
            help=(
                "Add your registration authority, date of registration and any "
                "other details the administrator should check."
            ),
        )

        submitted = st.form_submit_button(
            t("Submit NGO registration"), type="primary", width="stretch"
        )

    if not submitted:
        return

    if password != confirm:
        st.error(t("Passwords do not match."))
        return

    try:
        user = register_ngo(
            email=email,
            password=password,
            full_name=full_name,
            organization_name=organization_name,
            registration_number=registration_number,
            address=address,
            city=city,
            latitude=latitude,
            longitude=longitude,
            daily_capacity_portions=daily_capacity,
            verification_details=verification_details,
            service_area_km=service_area_km,
            phone=phone,
            contact_person=contact_person,
            state=state,
            pincode=pincode,
        )
    except ValidationError as exc:
        st.error(str(exc))
    except MissingSettingError:
        _show_config_error()
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error("Registration failed. Please try again.")
    else:
        sign_in(user)
        st.rerun()


def _render_auth_page() -> None:
    st.title("🍱 FoodBridge")
    st.subheader(t("AI-Powered Surplus Food Identification and Redistribution Platform"))
    st.write(
        t("Connecting food donors with NGOs to reduce food waste and support communities.")
    )
    st.divider()

    login_tab, donor_tab, ngo_tab = st.tabs(
        [t("Log in"), t("Register as donor"), t("Register as NGO")]
    )
    with login_tab:
        _render_login()
    with donor_tab:
        _render_donor_registration()
    with ngo_tab:
        _render_ngo_registration()


def _render_donor_dashboard(user) -> None:
    profile = user.donor_profile
    st.subheader(profile.organization_name)
    st.success(t("Your donor account is active."))

    create_tab, list_tab, match_tab, map_tab, notifications_tab = st.tabs([
        t("Create donation"), t("My donations"), t("Recommended NGOs"),
        t("Map"), t("Notifications"),
    ])
    with create_tab:
        _render_create_donation(user)
    with list_tab:
        _render_my_donations(user)
    with match_tab:
        _render_donor_matching(user)
    with map_tab:
        _render_donor_map(user)
    with notifications_tab:
        _render_notifications(user)


FOOD_SAFETY_NOTICE = (
    "FoodBridge helps coordinate food donations. FoodBridge does not certify "
    "food safety. The donor is responsible for safe storage and handling of "
    "the food. NGOs should check the food before distribution."
)


def _local_naive(value: datetime | None) -> datetime | None:
    """Convert a stored UTC datetime to local time for form inputs."""
    if value is None:
        return None
    return value.astimezone().replace(tzinfo=None)


def _format_time(value: datetime | None) -> str:
    if value is None:
        return "-"
    return value.astimezone().strftime("%d %b %Y, %I:%M %p")


def _short_food_type(food_type: str | None) -> str:
    value = (food_type or "").strip().lower()
    if value == "vegetarian":
        return "Veg"
    if value == "non_vegetarian":
        return "Non-Veg"
    return value.replace("_", " ").title() or "-"


def _format_score(value) -> str:
    if value is None:
        return "Not available"
    try:
        return f"{float(value):.1f} / 100"
    except (TypeError, ValueError):
        return "Not available"


def _format_distance(value) -> str:
    if value is None:
        return "Not available"
    try:
        return f"{float(value):.2f} km"
    except (TypeError, ValueError):
        return "Not available"


def _format_travel_estimate(minutes) -> str:
    if minutes is None:
        return "Estimate not available"
    try:
        value = float(minutes)
    except (TypeError, ValueError):
        return "Estimate not available"
    if value < 1:
        return (
            "Less than 1 minute (straight-line estimate at 30 km/h; "
            "not road navigation)"
        )
    return (
        f"About {value:.0f} minutes (straight-line estimate at 30 km/h; "
        "not road navigation)"
    )


def _format_remaining_portions(value) -> str:
    if value is None:
        return "Not available"
    try:
        return f"{float(value):.2f} portions"
    except (TypeError, ValueError):
        return "Not available"


def _render_score_reasons(reasons, title: str) -> None:
    st.markdown(f"**{title}**")
    if not reasons:
        st.write("Score details are not available.")
        return
    for reason in reasons:
        st.markdown(f"- {reason}")


def _render_ngo_match_card(match, rank: int) -> None:
    score = _format_score(getattr(match, "priority_score", None))
    header = f"#{rank} - {match.organization_name} - Match score {score}"
    with st.expander(header, expanded=(rank == 1)):
        parts = [part for part in (match.city, match.state) if part]
        location = ", ".join(parts) if parts else "Location not provided"
        st.write(f"**{t('NGO name')}:** {match.organization_name}")
        st.write(f"**{t('Location')}:** {location}")
        st.write(f"**{t('Distance')}:** {_format_distance(match.distance_km)}")
        st.write(
            f"**{t('Estimated travel time')}:** "
            f"{_format_travel_estimate(match.travel_minutes)}"
        )
        st.write(
            f"**{t('NGO open capacity')}:** "
            f"{_format_remaining_portions(match.open_capacity_portions)}"
        )
        st.write(
            f"**{t('Portions needed for this donation')}:** "
            f"{_format_remaining_portions(match.portions_needed)}"
        )
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric(t("Match score"), score)
        with col2:
            st.metric(t("Distance score"), _format_score(getattr(match, "distance_score", None)))
        with col3:
            st.metric(t("Urgency score"), _format_score(getattr(match, "urgency_score", None)))
        with col4:
            st.metric(t("Capacity score"), _format_score(getattr(match, "capacity_score", None)))
        _render_score_reasons(
            getattr(match, "reasons", ()), t("Why this NGO is recommended")
        )


def _render_donation_match_card(match, ngo_user_id: int) -> None:
    score = _format_score(getattr(match, "priority_score", None))
    header = f"#{match.donation_id} - {match.food_name} - Match score {score}"
    with st.expander(header, expanded=False):
        st.write(f"**{t('Food name')}:** {match.food_name}")
        st.write(
            f"**{t('Category')}:** {t(CATEGORY_LABELS.get(match.category, match.category))}"
        )
        st.write(f"**{t('Food type')}:** {_short_food_type(match.food_type)}")
        unit_label = t(UNIT_LABELS.get(match.unit, match.unit))
        st.write(f"**{t('Available quantity')}:** {match.quantity_remaining} {unit_label}")
        st.write(
            f"**{t('Remaining portions')}:** "
            f"{_format_remaining_portions(getattr(match, 'remaining_portions', None))}"
        )
        st.write(f"**{t('Pickup location')}:** {match.pickup_address}")
        st.write(f"**{t('Distance')}:** {_format_distance(match.distance_km)}")
        st.write(
            f"**{t('Estimated travel time')}:** "
            f"{_format_travel_estimate(match.travel_minutes)}"
        )
        st.write(f"**{t('Last consumption time')}:** {_format_time(match.last_consumption_time)}")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric(t("Match score"), score)
        with col2:
            st.metric(t("Distance score"), _format_score(getattr(match, "distance_score", None)))
        with col3:
            st.metric(t("Urgency score"), _format_score(getattr(match, "urgency_score", None)))
        with col4:
            st.metric(t("Capacity score"), _format_score(getattr(match, "capacity_score", None)))
        _render_score_reasons(getattr(match, "reasons", ()), t("Why this score?"))

        max_quantity = float(match.quantity_remaining)
        with st.form(f"match_accept_form_{match.donation_id}"):
            qty = st.number_input(
                "Quantity to accept",
                min_value=0.01,
                max_value=max_quantity,
                value=max_quantity,
                step=0.5,
                format="%.2f",
                key=f"match_accept_qty_{match.donation_id}",
            )
            portions = st.number_input(
                "Estimated portions (optional)",
                min_value=0.01,
                max_value=9999999.99,
                value=None,
                step=1.0,
                format="%.2f",
                key=f"match_accept_portions_{match.donation_id}",
            )
            submitted = st.form_submit_button(
                f"Accept recommended donation #{match.donation_id}",
                type="primary",
            )
        if submitted:
            try:
                allocation = accept_donation(
                    ngo_id=ngo_user_id,
                    donation_id=match.donation_id,
                    quantity=qty,
                    portions=portions if portions else None,
                )
            except (
                AllocationError,
                AllocationPermissionError,
                AllocationStateError,
                AllocationValidationError,
            ) as exc:
                st.error(str(exc))
            except Exception:
                st.error(
                    "The donation could not be accepted. Please try again."
                )
            else:
                st.success(f"Donation accepted (allocation #{allocation.id}).")
                st.rerun()


def _render_donor_matching(user) -> None:
    st.markdown(f"**{t('Best-matched NGOs')}**")
    st.info(
        t(
            "Matching is a recommendation only. It does not create an allocation. "
            "NGOs still choose to accept donations under the normal rules."
        )
    )

    try:
        donations = list_donations_for_matching_donor(user.id)
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return

    open_donations = [
        donation
        for donation in donations
        if donation.status in ("available", "partially_allocated")
        and donation.quantity_remaining > 0
    ]
    if not open_donations:
        st.info(t("You have no open donations to match."))
        return

    labels = {
        donation.id: (
            f"#{donation.id} - {donation.food_name} - "
            f"{donation.quantity_remaining} {donation.unit} remaining"
        )
        for donation in open_donations
    }
    selected_id = st.selectbox(
        t("Select your donation"),
        options=list(labels),
        format_func=lambda value: labels[value],
        key="donor_match_donation",
    )
    find_clicked = st.button(t("Find matching NGOs"), key="donor_match_find")
    if not find_clicked:
        return

    try:
        matches = find_matching_ngos_for_donation(selected_id, user.id)
    except MatchingError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return

    if not matches:
        st.info(t("No eligible NGOs match this donation right now."))
        return
    st.caption(f"{len(matches)} eligible NGO(s) found, ranked by priority score.")
    for rank, match in enumerate(matches, start=1):
        _render_ngo_match_card(match, rank)


def _render_create_donation(user) -> None:
    profile = user.donor_profile
    st.markdown(f"**{t('New donation')}**")
    st.info(FOOD_SAFETY_NOTICE)
    st.caption(
        "Food handling and storage: keep hot food hot and cold food cold. "
        "Store food in clean, covered containers. Refrigerate leftovers quickly. "
        "Enter the real preparation time and a safe last consumption time."
    )

    # Session defaults for pickup coordinates. The Map tab can update these
    # session values through the location picker before this form renders.
    if st.session_state.get("don_pickup_owner") != user.id:
        st.session_state["don_pickup_owner"] = user.id
        st.session_state["don_pickup_latitude"] = float(profile.latitude)
        st.session_state["don_pickup_longitude"] = float(profile.longitude)

    now_local = datetime.now().replace(microsecond=0)
    with st.form("create_donation_form"):
        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input(t("Food name"), key="don_food_name")
            category = st.selectbox(
                t("Food category"),
                options=list(CATEGORIES),
                format_func=lambda value: t(CATEGORY_LABELS.get(value, value)),
                key="don_category",
            )
            food_type = st.radio(
                t("Food type"),
                options=list(FOOD_TYPES),
                format_func=lambda value: t(FOOD_TYPE_LABELS.get(value, value)),
                horizontal=True,
                key="don_food_type",
            )
            quantity = st.number_input(
                t("Quantity"),
                min_value=0.01,
                max_value=9999999.99,
                value=1.0,
                step=0.5,
                format="%.2f",
                key="don_quantity",
            )
            unit = st.selectbox(
                t("Unit"),
                options=list(UNITS),
                format_func=lambda value: t(UNIT_LABELS.get(value, value)),
                key="don_unit",
            )
            estimated_portions = st.number_input(
                t("Estimated meal portions (optional)"),
                min_value=0.01,
                max_value=9999999.99,
                value=None,
                step=1.0,
                format="%.2f",
                key="don_portions",
                help=(
                    "Used later to match NGO daily capacity. If empty, the "
                    "quantity value is used."
                ),
            )
        with col2:
            preparation_time = st.datetime_input(
                t("Preparation date and time"),
                value=now_local - timedelta(minutes=30),
                key="don_prep_time",
            )
            last_consumption_time = st.datetime_input(
                t("Last consumption date and time"),
                value=now_local + timedelta(hours=6),
                key="don_last_time",
            )
            image_file = st.file_uploader(
                t("Food image (optional)"),
                type=["jpg", "jpeg", "png", "webp"],
                key="don_image",
                help="The image is resized and compressed before it is saved.",
            )
            description = st.text_area(
                t("Description (optional)"), key="don_description", height=80
            )

        st.markdown(f"**{t('Pickup details')}**")
        col1, col2 = st.columns(2)
        with col1:
            pickup_address = st.text_area(
                t("Pickup address"), value=profile.address, key="don_pickup_address", height=80
            )
            contact_name = st.text_input(
                t("Contact name"), value=user.full_name, key="don_contact_name"
            )
        with col2:
            pickup_latitude = st.number_input(
                t("Pickup latitude"),
                min_value=-90.0,
                max_value=90.0,
                step=0.0001,
                format="%.6f",
                key="don_pickup_latitude",
            )
            pickup_longitude = st.number_input(
                t("Pickup longitude"),
                min_value=-180.0,
                max_value=180.0,
                step=0.0001,
                format="%.6f",
                key="don_pickup_longitude",
            )
            contact_phone = st.text_input(
                t("Contact phone (optional)"),
                value=user.phone or "",
                key="don_contact_phone",
            )

        st.markdown(f"**{t('Storage and handling')}**")
        storage_instructions = st.text_area(
            t("Storage instructions"),
            key="don_storage_instructions",
            height=80,
            placeholder="Example: Keep refrigerated below 5 C in a covered container.",
        )
        handling_instructions = st.text_area(
            t("Handling instructions (optional)"),
            key="don_handling_instructions",
            height=80,
            placeholder="Example: Reheat before serving. Contains nuts.",
        )

        submitted = st.form_submit_button(
            t("Post donation"), type="primary", width="stretch"
        )

    if not submitted:
        return

    image_bytes = None
    image_mime_type = None
    image_original_name = None
    if image_file is not None:
        image_bytes = image_file.getvalue()
        image_mime_type = getattr(image_file, "type", None)
        image_original_name = getattr(image_file, "name", None)

    try:
        donation = create_donation(
            donor_id=user.id,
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
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
            image_original_name=image_original_name,
        )
    except DonationError as exc:
        st.error(str(exc))
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error(t("The donation could not be saved. Please try again."))
    else:
        st.success(
            f"Donation #{donation.id} ({donation.food_name}) posted with status "
            f"'{STATUS_LABELS.get(donation.status, donation.status)}'. "
            "Open the 'My donations' tab to see it."
        )


def _render_donation_details(donation: Donation) -> None:
    st.write(
        f"**Status:** {STATUS_LABELS.get(donation.status, donation.status)}"
    )
    st.write(
        f"**Quantity:** {donation.quantity_remaining} remaining of "
        f"{donation.quantity_total} {UNIT_LABELS.get(donation.unit, donation.unit)}"
    )
    st.write(
        f"**Category:** {CATEGORY_LABELS.get(donation.category, donation.category)} | "
        f"**Food type:** {FOOD_TYPE_LABELS.get(donation.food_type, donation.food_type)}"
    )
    if donation.description:
        st.write(f"**Description:** {donation.description}")
    st.write(f"**Prepared:** {_format_time(donation.preparation_time)}")
    st.write(
        f"**Last consumption:** {_format_time(donation.last_consumption_time)}"
    )
    st.write(
        f"**Pickup address:** {donation.pickup_address} "
        f"(coordinates: {donation.pickup_latitude:.4f}, {donation.pickup_longitude:.4f})"
    )
    contact = donation.contact_name or "-"
    if donation.contact_phone:
        contact = f"{contact}, {donation.contact_phone}"
    st.write(f"**Contact:** {contact}")
    st.write(f"**Storage instructions:** {donation.storage_instructions}")
    st.write(f"**Handling instructions:** {donation.handling_instructions}")
    if donation.status == "cancelled" and donation.cancellation_reason:
        st.write(f"**Cancellation reason:** {donation.cancellation_reason}")
    if donation.image_data:
        st.image(donation.image_data, caption="Donation image", width=320)


def _render_edit_donation_form(donation: Donation, donor_id: int) -> None:
    key = donation.id
    has_image = donation.image_data is not None
    with st.form(f"edit_donation_form_{key}"):
        st.markdown("**Edit donation**")
        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input(
                "Food name", value=donation.food_name, key=f"edit_{key}_food_name"
            )
            category = st.selectbox(
                "Food category",
                options=list(CATEGORIES),
                index=list(CATEGORIES).index(donation.category),
                format_func=lambda value: CATEGORY_LABELS.get(value, value),
                key=f"edit_{key}_category",
            )
            food_type = st.radio(
                "Food type",
                options=list(FOOD_TYPES),
                index=list(FOOD_TYPES).index(donation.food_type),
                format_func=lambda value: FOOD_TYPE_LABELS.get(value, value),
                horizontal=True,
                key=f"edit_{key}_food_type",
            )
            quantity = st.number_input(
                "Quantity",
                min_value=0.01,
                max_value=9999999.99,
                value=float(donation.quantity_total),
                step=0.5,
                format="%.2f",
                key=f"edit_{key}_quantity",
            )
            unit = st.selectbox(
                "Unit",
                options=list(UNITS),
                index=list(UNITS).index(donation.unit),
                format_func=lambda value: UNIT_LABELS.get(value, value),
                key=f"edit_{key}_unit",
            )
            estimated_portions = st.number_input(
                "Estimated meal portions (optional)",
                min_value=0.01,
                max_value=9999999.99,
                value=None
                if donation.unit == "portions"
                else float(donation.portions_total),
                step=1.0,
                format="%.2f",
                key=f"edit_{key}_portions",
                help=("Ignored when the unit is portions. Empty means use the quantity."),
            )
        with col2:
            preparation_time = st.datetime_input(
                "Preparation date and time",
                value=_local_naive(donation.preparation_time),
                key=f"edit_{key}_prep_time",
            )
            last_consumption_time = st.datetime_input(
                "Last consumption date and time",
                value=_local_naive(donation.last_consumption_time),
                key=f"edit_{key}_last_time",
            )
            new_image = st.file_uploader(
                "Replace image (optional)",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"edit_{key}_image",
            )
            remove_image = False
            if has_image:
                remove_image = st.checkbox(
                    "Remove current image", key=f"edit_{key}_remove_image"
                )
            description = st.text_area(
                "Description (optional)",
                value=donation.description or "",
                key=f"edit_{key}_description",
                height=80,
            )

        col1, col2 = st.columns(2)
        with col1:
            pickup_address = st.text_area(
                "Pickup address",
                value=donation.pickup_address,
                key=f"edit_{key}_pickup_address",
                height=80,
            )
            contact_name = st.text_input(
                "Contact name",
                value=donation.contact_name or "",
                key=f"edit_{key}_contact_name",
            )
        with col2:
            pickup_latitude = st.number_input(
                "Pickup latitude",
                min_value=-90.0,
                max_value=90.0,
                value=float(donation.pickup_latitude),
                step=0.0001,
                format="%.6f",
                key=f"edit_{key}_pickup_latitude",
            )
            pickup_longitude = st.number_input(
                "Pickup longitude",
                min_value=-180.0,
                max_value=180.0,
                value=float(donation.pickup_longitude),
                step=0.0001,
                format="%.6f",
                key=f"edit_{key}_pickup_longitude",
            )
            contact_phone = st.text_input(
                "Contact phone (optional)",
                value=donation.contact_phone or "",
                key=f"edit_{key}_contact_phone",
            )

        storage_instructions = st.text_area(
            "Storage instructions",
            value=donation.storage_instructions,
            key=f"edit_{key}_storage_instructions",
            height=80,
        )
        handling_value = (
            "" if donation.handling_instructions == "No special handling instructions provided by the donor." else donation.handling_instructions
        )
        handling_instructions = st.text_area(
            "Handling instructions (optional)",
            value=handling_value,
            key=f"edit_{key}_handling_instructions",
            height=80,
        )

        saved = st.form_submit_button(
            "Save changes", type="primary", width="stretch"
        )

    if not saved:
        return

    image_bytes = None
    image_mime_type = None
    image_original_name = None
    if new_image is not None:
        image_bytes = new_image.getvalue()
        image_mime_type = getattr(new_image, "type", None)
        image_original_name = getattr(new_image, "name", None)

    try:
        update_donation(
            donation.id,
            donor_id,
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
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
            image_original_name=image_original_name,
            remove_image=remove_image,
        )
    except DonationError as exc:
        st.error(str(exc))
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error("The changes could not be saved. Please try again.")
    else:
        st.success("Donation updated.")
        st.rerun()


def _render_cancel_donation_form(donation: Donation, donor_id: int) -> None:
    key = donation.id
    with st.form(f"cancel_donation_form_{key}"):
        reason = st.text_input(
            "Cancellation reason",
            key=f"cancel_{key}_reason",
            placeholder="Example: Food was kept for another use.",
        )
        cancelled = st.form_submit_button("Cancel donation")

    if not cancelled:
        return

    try:
        cancel_donation(donation.id, donor_id, reason)
    except DonationError as exc:
        st.error(str(exc))
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error("The donation could not be cancelled. Please try again.")
    else:
        st.success("Donation cancelled.")
        st.rerun()


def _render_my_donations(user) -> None:
    st.markdown(f"**{t('My donations')}**")
    st.info(FOOD_SAFETY_NOTICE)

    col1, col2 = st.columns(2)
    with col1:
        category_filter = st.selectbox(
            t("Filter by category"),
            options=["All"] + list(CATEGORIES),
            format_func=lambda value: t("All categories")
            if value == "All"
            else t(CATEGORY_LABELS.get(value, value)),
            key="don_filter_category",
        )
    with col2:
        status_filter = st.selectbox(
            t("Filter by status"),
            options=["All"] + list(DONATION_STATUSES),
            format_func=lambda value: t("All statuses")
            if value == "All"
            else t(STATUS_LABELS.get(value, value)),
            key="don_filter_status",
        )

    try:
        donations = list_donations(
            user.id,
            category=None if category_filter == "All" else category_filter,
            status=None if status_filter == "All" else status_filter,
        )
    except DonationError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return

    if not donations:
        st.info(t("No donations match these filters yet."))
        return

    st.caption(f"{len(donations)} donation(s) found.")
    for donation in donations:
        status_text = t(STATUS_LABELS.get(donation.status, donation.status))
        header = f"#{donation.id} - {donation.food_name} - {status_text}"
        with st.expander(header, expanded=False):
            _render_donation_details(donation)
            editable = can_edit_donation(donation)
            cancellable = can_cancel_donation(donation)
            if donation.status in ("fully_allocated", "distributed", "expired", "cancelled"):
                st.info(
                    f"This donation is {status_text.lower()}. It can no longer be "
                    "edited or cancelled."
                )
            elif editable and not cancellable:
                st.info(
                    "Pickup is already scheduled or completed for part of this "
                    "donation, so it cannot be cancelled."
                )
            if editable:
                _render_edit_donation_form(donation, user.id)
            if cancellable:
                _render_cancel_donation_form(donation, user.id)

    st.divider()
    st.markdown(f"**{t('Status history')}**")
    labels = {
        donation.id: f"#{donation.id} - {donation.food_name}" for donation in donations
    }
    selected_id = st.selectbox(
        t("Select a donation to see its status history"),
        options=list(labels),
        format_func=lambda value: labels[value],
        key="don_history_select",
    )
    try:
        history = get_status_history(selected_id, user.id)
    except DonationError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return
    for entry in history:
        previous = STATUS_LABELS.get(entry.previous_status, entry.previous_status) if entry.previous_status else "New"
        new = STATUS_LABELS.get(entry.new_status, entry.new_status)
        note = f" - {entry.note}" if entry.note else ""
        st.caption(f"{_format_time(entry.created_at)}: {previous} -> {new}{note}")


def _render_ngo_dashboard(user) -> None:
    profile = user.ngo_profile
    st.subheader(profile.organization_name)
    st.caption(f"{t('Registration number')}: {profile.registration_number}")

    status = profile.verification_status
    if status == "pending":
        st.warning(
            t(
                "Your NGO verification is pending. An administrator will review "
                "the details you submitted. You cannot accept donations until verified."
            )
        )
    elif status == "verified":
        st.success(t("Your NGO is verified."))
    else:
        st.error(t("Your NGO verification was rejected."))
        if profile.verification_notes:
            st.write(f"{t('Verification notes')}: {profile.verification_notes}")

    if status != "verified":
        st.info(t("Only verified NGOs can browse and accept donations."))
        profile_tab, notifications_tab = st.tabs([t("Profile"), t("Notifications")])
        with profile_tab:
            _render_ngo_profile(user)
        with notifications_tab:
            _render_notifications(user)
        return

    tabs = st.tabs([
        t("Dashboard"), t("Available donations"), t("My allocations"),
        t("Map"), t("Profile"), t("Notifications"),
    ])
    with tabs[0]:
        _render_ngo_dashboard_overview(user)
    with tabs[1]:
        _render_ngo_available_donations(user)
    with tabs[2]:
        _render_ngo_allocations(user)
    with tabs[3]:
        _render_ngo_map(user)
    with tabs[4]:
        _render_ngo_profile(user)
    with tabs[5]:
        _render_notifications(user)


def _render_ngo_dashboard_overview(user) -> None:
    try:
        stats = get_ngo_dashboard_stats(user.id)
    except (AdminError, AllocationError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("Could not load dashboard statistics.")
        return

    st.markdown(f"**{t('NGO activity summary')}**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(t("Accepted donations"), stats["total_accepted"])
    with col2:
        st.metric(t("Scheduled pickups"), stats["scheduled_pickups"])
    with col3:
        st.metric(t("Completed collections"), stats["completed_collections"])
    with col4:
        st.metric(t("Distributed"), stats["distributed"])

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        st.metric(t("Collected quantity"), f"{stats['total_collected_quantity']:.2f}")
    with col2:
        st.metric(t("Distributed quantity"), f"{stats['total_distributed_quantity']:.2f}")

    st.divider()
    st.markdown(f"**{t('Capacity')}**")
    st.write(f"{t('Daily capacity')}: {stats['daily_capacity']:.0f} portions")
    st.write(f"{t('Open capacity')}: {stats['open_capacity']:.0f} portions")
    accepting_text = t("Yes") if stats["is_accepting"] else t("No")
    st.write(f"{t('Accepting donations')}: {accepting_text}")


def _render_ngo_available_donations(user) -> None:
    st.markdown(f"**{t('Available donations')}**")
    st.info(FOOD_SAFETY_NOTICE)

    col1, col2, col3 = st.columns(3)
    with col1:
        category_filter = st.selectbox(
            t("Filter by category"),
            options=["All"] + list(CATEGORIES),
            format_func=lambda v: t("All categories") if v == "All" else t(CATEGORY_LABELS.get(v, v)),
            key="ngo_filter_category",
        )
    with col2:
        food_type_filter = st.selectbox(
            t("Filter by food type"),
            options=["All", "vegetarian", "non_vegetarian"],
            format_func=lambda v: t("All types") if v == "All" else t(FOOD_TYPE_LABELS.get(v, v)),
            key="ngo_filter_food_type",
        )
    with col3:
        min_qty = st.number_input(
            t("Minimum quantity"),
            min_value=0.0,
            value=0.0,
            step=1.0,
            key="ngo_filter_min_qty",
        )

    max_distance = st.slider(
        t("Maximum distance (km)"), min_value=5, max_value=100, value=50, key="ngo_max_distance"
    )

    st.divider()
    st.markdown(f"**{t('Recommended Donations')}**")
    st.caption(
        "Ranked by priority score: 40% distance, 40% urgency and 20% capacity. "
        "Travel time is a straight-line estimate only, not road navigation. "
        "Matching is a recommendation only; accepting still uses the normal "
        "allocation rules."
    )
    if st.button(t("Refresh recommendations"), key="ngo_refresh_recommendations"):
        st.rerun()
    try:
        recommendations = find_matching_donations(
            user.id,
            category=None if category_filter == "All" else category_filter,
            food_type=None if food_type_filter == "All" else food_type_filter,
            max_distance_km=max_distance,
        )
    except MatchingError as exc:
        st.error(str(exc))
        recommendations = []
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        recommendations = []

    if not recommendations:
        st.info(t("No matching donations are available for your NGO right now."))
    else:
        st.caption(
            f"{len(recommendations)} recommended donation(s), highest priority first."
        )
        for match in recommendations:
            _render_donation_match_card(match, user.id)

    st.divider()
    st.markdown(f"**{t('All available donations')}**")

    try:
        donations = list_available_donations(
            user.id,
            category=None if category_filter == "All" else category_filter,
            food_type=None if food_type_filter == "All" else food_type_filter,
            min_quantity=min_qty if min_qty > 0 else None,
            max_distance_km=max_distance,
        )
    except (AllocationError, AllocationPermissionError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("Could not load donations.")
        return

    if not donations:
        st.info(t("No available donations match your filters."))
        return

    st.caption(f"{len(donations)} donation(s) found.")
    for donation in donations:
        header = f"#{donation.id} - {donation.food_name} - {donation.quantity_remaining} {donation.unit} remaining"
        with st.expander(header, expanded=False):
            st.write(f"**{t('Category')}:** {t(CATEGORY_LABELS.get(donation.category, donation.category))}")
            st.write(f"**{t('Food type')}:** {t(FOOD_TYPE_LABELS.get(donation.food_type, donation.food_type))}")
            st.write(f"**{t('Quantity remaining')}:** {donation.quantity_remaining} of {donation.quantity_total} {donation.unit}")
            st.write(f"**{t('Prepared')}:** {_format_time(donation.preparation_time)}")
            st.write(f"**{t('Last consumption')}:** {_format_time(donation.last_consumption_time)}")
            st.write(f"**{t('Pickup address')}:** {donation.pickup_address}")
            st.write(f"**{t('Coordinates')}:** {donation.pickup_latitude:.4f}, {donation.pickup_longitude:.4f}")
            st.write(f"**{t('Storage instructions')}:** {donation.storage_instructions}")
            if donation.handling_instructions and donation.handling_instructions != "No special handling instructions provided by the donor.":
                st.write(f"**{t('Handling instructions')}:** {donation.handling_instructions}")
            if donation.image_data:
                st.image(donation.image_data, caption="Donation image", width=240)

            # Accept form
            with st.form(f"accept_form_{donation.id}"):
                qty = st.number_input(
                    t("Quantity to accept"),
                    min_value=0.01,
                    max_value=float(donation.quantity_remaining),
                    value=float(donation.quantity_remaining),
                    step=0.5,
                    format="%.2f",
                    key=f"accept_qty_{donation.id}",
                )
                portions = st.number_input(
                    t("Estimated portions (optional)"),
                    min_value=0.01,
                    max_value=9999999.99,
                    value=None,
                    step=1.0,
                    format="%.2f",
                    key=f"accept_portions_{donation.id}",
                )
                submitted = st.form_submit_button(t("Accept donation"), type="primary")

            if submitted:
                try:
                    allocation = accept_donation(
                        ngo_id=user.id,
                        donation_id=donation.id,
                        quantity=qty,
                        portions=portions if portions else None,
                    )
                except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("The donation could not be accepted. Please try again.")
                else:
                    st.success(f"Donation accepted (allocation #{allocation.id}).")
                    st.rerun()


def _render_ngo_allocations(user) -> None:
    st.markdown(f"**{t('My allocations')}**")

    status_filter = st.selectbox(
        t("Filter by status"),
        options=["All", "accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"],
        format_func=lambda v: t("All statuses") if v == "All" else t(v.replace("_", " ").title()),
        key="ngo_alloc_status_filter",
    )

    try:
        allocations = list_ngo_allocations(
            user.id,
            status=None if status_filter == "All" else status_filter,
        )
    except (AllocationError, AllocationPermissionError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error(t("Could not load allocations."))
        return

    if not allocations:
        st.info(t("No allocations found."))
        return

    for alloc in allocations:
        status_text = t(alloc.status.replace("_", " ").title())
        header = f"Allocation #{alloc.id} - Donation #{alloc.donation_id} - {status_text}"
        with st.expander(header, expanded=False):
            st.write(f"**{t('Quantity')}:** {alloc.quantity}")
            st.write(f"**{t('Portions')}:** {alloc.portions}")
            st.write(f"**{t('Status')}:** {status_text}")
            st.write(f"**{t('Accepted at')}:** {_format_time(alloc.accepted_at)}")
            if alloc.pickup_scheduled_at:
                st.write(f"**{t('Pickup scheduled')}:** {_format_time(alloc.pickup_scheduled_at)}")
            if alloc.pickup_completed_at:
                st.write(f"**{t('Collected at')}:** {_format_time(alloc.pickup_completed_at)}")
            if alloc.distributed_at:
                st.write(f"**{t('Distributed at')}:** {_format_time(alloc.distributed_at)}")
            if alloc.cancellation_reason:
                st.write(f"**{t('Cancellation reason')}:** {alloc.cancellation_reason}")

            # Actions based on status
            if alloc.status == "accepted":
                with st.form(f"schedule_form_{alloc.id}"):
                    scheduled = st.datetime_input(
                        t("Pickup date and time"),
                        value=datetime.now().replace(microsecond=0) + timedelta(hours=2),
                        key=f"schedule_time_{alloc.id}",
                    )
                    submit = st.form_submit_button(t("Schedule pickup"))
                if submit:
                    try:
                        schedule_pickup(alloc.id, user.id, scheduled)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not schedule pickup.")
                    else:
                        st.success("Pickup scheduled.")
                        st.rerun()

                with st.form(f"cancel_alloc_form_{alloc.id}"):
                    reason = st.text_input("Cancellation reason", key=f"cancel_alloc_reason_{alloc.id}")
                    cancel = st.form_submit_button("Cancel allocation")
                if cancel:
                    try:
                        cancel_allocation(alloc.id, user.id, reason)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not cancel allocation.")
                    else:
                        st.success("Allocation cancelled.")
                        st.rerun()

            elif alloc.status == "pickup_scheduled":
                with st.form(f"collect_form_{alloc.id}"):
                    collected_qty = st.number_input(
                        "Actual collected quantity (optional)",
                        min_value=0.01,
                        max_value=float(alloc.quantity),
                        value=float(alloc.quantity),
                        step=0.5,
                        format="%.2f",
                        key=f"collected_qty_{alloc.id}",
                    )
                    collect = st.form_submit_button("Mark as collected")
                if collect:
                    try:
                        mark_collected(alloc.id, user.id, collected_qty)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not mark as collected.")
                    else:
                        st.success("Marked as collected.")
                        st.rerun()

                with st.form(f"cancel_alloc_form2_{alloc.id}"):
                    reason = st.text_input("Cancellation reason", key=f"cancel_alloc_reason2_{alloc.id}")
                    cancel = st.form_submit_button("Cancel allocation")
                if cancel:
                    try:
                        cancel_allocation(alloc.id, user.id, reason)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not cancel allocation.")
                    else:
                        st.success("Allocation cancelled.")
                        st.rerun()

            elif alloc.status == "collected":
                if st.button(f"Mark as distributed", key=f"dist_btn_{alloc.id}"):
                    try:
                        mark_distributed(alloc.id, user.id)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not mark as distributed.")
                    else:
                        st.success("Marked as distributed.")
                        st.rerun()


def _render_ngo_profile(user) -> None:
    profile = user.ngo_profile
    st.markdown(f"**{t('NGO profile')}**")
    st.write(f"**Organization name:** {profile.organization_name}")
    st.write(f"**Registration number:** {profile.registration_number}")
    st.write(f"**Contact person:** {profile.contact_person or '-'}")
    st.write(f"**Address:** {profile.address}")
    st.write(f"**City:** {profile.city}")
    st.write(f"**State:** {profile.state or '-'}")
    st.write(f"**Pincode:** {profile.pincode or '-'}")
    st.write(f"**Latitude:** {profile.latitude}")
    st.write(f"**Longitude:** {profile.longitude}")
    st.write(f"**Service area:** {profile.service_area_km} km")
    st.write(f"**Daily capacity:** {profile.daily_capacity_portions} portions")
    st.write(f"**Accepting donations:** {'Yes' if profile.is_accepting else 'No'}")
    st.write(f"**Verification status:** {profile.verification_status}")
    if profile.verification_notes:
        st.write(f"**Verification notes:** {profile.verification_notes}")

    if profile.verification_status != "verified":
        st.info(t("Profile editing is available after verification."))
        return

    # Session defaults for the map-based location picker on the Map tab.
    if st.session_state.get("ngo_profile_owner") != user.id:
        st.session_state["ngo_profile_owner"] = user.id
        st.session_state["ngo_profile_lat"] = float(profile.latitude)
        st.session_state["ngo_profile_lon"] = float(profile.longitude)

    with st.expander(t("Edit profile"), expanded=False):
        with st.form("ngo_profile_form"):
            org_name = st.text_input(t("Organization name"), value=profile.organization_name)
            contact = st.text_input(t("Contact person"), value=profile.contact_person or "")
            address = st.text_area(t("Address"), value=profile.address)
            city = st.text_input(t("City"), value=profile.city)
            state = st.text_input(t("State"), value=profile.state or "")
            pincode = st.text_input(t("Pincode"), value=profile.pincode or "")
            lat = st.number_input(
                t("Latitude"),
                min_value=-90.0,
                max_value=90.0,
                step=0.0001,
                format="%.6f",
                key="ngo_profile_lat",
            )
            lon = st.number_input(
                t("Longitude"),
                min_value=-180.0,
                max_value=180.0,
                step=0.0001,
                format="%.6f",
                key="ngo_profile_lon",
            )
            area = st.number_input(t("Service area (km)"), value=float(profile.service_area_km), min_value=1.0, max_value=200.0)
            capacity = st.number_input(t("Daily capacity (portions)"), value=float(profile.daily_capacity_portions), min_value=1.0)
            accepting = st.checkbox(t("Accepting donations"), value=profile.is_accepting)
            submitted = st.form_submit_button(t("Save profile"), type="primary")

        if submitted:
            try:
                update_ngo_profile(
                    user.id,
                    organization_name=org_name,
                    contact_person=contact,
                    address=address,
                    city=city,
                    state=state,
                    pincode=pincode,
                    latitude=lat,
                    longitude=lon,
                    service_area_km=area,
                    daily_capacity_portions=capacity,
                    is_accepting=accepting,
                )
            except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                st.error(str(exc))
            except Exception:
                st.error(t("Could not update profile."))
            else:
                st.success(t("Profile updated."))
                st.rerun()


def _render_admin_dashboard(user) -> None:
    st.subheader(t("Admin dashboard"))
    st.success(t("Administrator account is active."))

    tabs = st.tabs([
        t("Overview"), t("NGO verification"), t("Users"), t("Donations"),
        t("Allocations"), t("Matching"), t("Map"), t("Notifications"),
    ])
    with tabs[0]:
        _render_admin_overview(user)
    with tabs[1]:
        _render_admin_ngo_verification(user)
    with tabs[2]:
        _render_admin_users(user)
    with tabs[3]:
        _render_admin_donations(user)
    with tabs[4]:
        _render_admin_allocations(user)
    with tabs[5]:
        _render_admin_matching(user)
    with tabs[6]:
        _render_admin_map(user)
    with tabs[7]:
        _render_notifications(user)


def _render_admin_overview(user) -> None:
    try:
        stats = get_admin_dashboard_stats(user.id)
    except Exception:
        st.error("Could not load dashboard statistics.")
        return

    st.markdown("**User statistics**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total users", stats["total_users"])
    with col2:
        st.metric("Donors", stats["total_donors"])
    with col3:
        st.metric("NGOs", stats["total_ngos"])
    with col4:
        st.metric("Admins", stats["total_admins"])

    st.divider()
    st.markdown("**NGO verification**")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Pending", stats["pending_verifications"])
    with col2:
        st.metric("Verified", stats["verified_ngos"])
    with col3:
        st.metric("Rejected", stats["rejected_ngos"])

    st.divider()
    st.markdown("**Donation statistics**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total donations", stats["total_donations"])
    with col2:
        st.metric("Available", stats["available_donations"])
    with col3:
        st.metric("Partially allocated", stats["partially_allocated_donations"])
    with col4:
        st.metric("Fully allocated", stats["fully_allocated_donations"])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Distributed", stats["distributed_donations"])
    with col2:
        st.metric("Expired", stats["expired_donations"])
    with col3:
        st.metric("Cancelled", stats["cancelled_donations"])

    st.divider()
    st.markdown("**Allocation statistics**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total allocations", stats["total_allocations"])
    with col2:
        st.metric("Accepted", stats["accepted_allocations"])
    with col3:
        st.metric("Pickup scheduled", stats["pickup_scheduled_allocations"])
    with col4:
        st.metric("Collected", stats["collected_allocations"])

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Distributed allocations", stats["distributed_allocations"])
    with col2:
        st.metric("Collected quantity", f"{stats['collected_quantity']:.2f}")

    st.divider()
    st.markdown("**Charts**")
    try:
        import plotly.express as px
        import pandas as pd

        donation_data = pd.DataFrame({
            "Status": ["Available", "Partial", "Full", "Distributed", "Expired", "Cancelled"],
            "Count": [
                stats["available_donations"],
                stats["partially_allocated_donations"],
                stats["fully_allocated_donations"],
                stats["distributed_donations"],
                stats["expired_donations"],
                stats["cancelled_donations"],
            ],
        })
        fig = px.pie(donation_data, values="Count", names="Status", title="Donation Status Distribution")
        st.plotly_chart(fig, width="stretch")

        ngo_data = pd.DataFrame({
            "Status": ["Pending", "Verified", "Rejected"],
            "Count": [
                stats["pending_verifications"],
                stats["verified_ngos"],
                stats["rejected_ngos"],
            ],
        })
        fig2 = px.bar(ngo_data, x="Status", y="Count", title="NGO Verification Status")
        st.plotly_chart(fig2, width="stretch")
    except Exception:
        st.warning("Charts could not be rendered.")


def _render_admin_ngo_verification(user) -> None:
    st.markdown("**Pending NGO applications**")
    try:
        pending = list_pending_ngos(user.id)
    except Exception:
        st.error("Could not load pending NGOs.")
        return

    if not pending:
        st.info("No pending NGO applications.")
    else:
        for u, profile in pending:
            with st.expander(f"{profile.organization_name} ({u.email})", expanded=False):
                st.write(f"**Full name:** {u.full_name}")
                st.write(f"**Email:** {u.email}")
                st.write(f"**Phone:** {u.phone or '-'}")
                st.write(f"**Organization:** {profile.organization_name}")
                st.write(f"**Registration number:** {profile.registration_number}")
                st.write(f"**Contact person:** {profile.contact_person or '-'}")
                st.write(f"**Address:** {profile.address}")
                st.write(f"**City:** {profile.city}")
                st.write(f"**State:** {profile.state or '-'}")
                st.write(f"**Pincode:** {profile.pincode or '-'}")
                st.write(f"**Latitude:** {profile.latitude}")
                st.write(f"**Longitude:** {profile.longitude}")
                st.write(f"**Service area:** {profile.service_area_km} km")
                st.write(f"**Daily capacity:** {profile.daily_capacity_portions} portions")
                st.write(f"**Verification details:** {profile.verification_details or '-'}")

                col1, col2 = st.columns(2)
                with col1:
                    with st.form(f"approve_form_{u.id}"):
                        approve = st.form_submit_button("Approve", type="primary")
                    if approve:
                        try:
                            approve_ngo(user.id, u.id)
                        except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error("Could not approve NGO.")
                        else:
                            st.success("NGO approved.")
                            st.rerun()
                with col2:
                    with st.form(f"reject_form_{u.id}"):
                        reason = st.text_input("Rejection reason", key=f"reject_reason_{u.id}")
                        reject = st.form_submit_button("Reject")
                    if reject:
                        try:
                            reject_ngo(user.id, u.id, reason)
                        except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error("Could not reject NGO.")
                        else:
                            st.success("NGO rejected.")
                            st.rerun()

    st.divider()
    st.markdown("**Verified NGOs**")
    try:
        verified = list_ngos_by_status(user.id, "verified")
    except Exception:
        st.error("Could not load verified NGOs.")
        return
    if not verified:
        st.info("No verified NGOs.")
    else:
        for u, profile in verified:
            st.write(f"- {profile.organization_name} ({u.email})")

    st.divider()
    st.markdown("**Rejected NGOs**")
    try:
        rejected = list_ngos_by_status(user.id, "rejected")
    except Exception:
        st.error("Could not load rejected NGOs.")
        return
    if not rejected:
        st.info("No rejected NGOs.")
    else:
        for u, profile in rejected:
            st.write(f"- {profile.organization_name} ({u.email}) - {profile.verification_notes or 'No reason'}")


def _render_admin_users(user) -> None:
    st.markdown("**Registered users**")
    role_filter = st.selectbox(
        "Filter by role",
        options=["All", "donor", "ngo", "admin"],
        key="admin_user_role_filter",
    )
    active_filter = st.selectbox(
        "Filter by status",
        options=["All", "Active", "Inactive"],
        key="admin_user_active_filter",
    )

    try:
        users = list_all_users(
            user.id,
            role=None if role_filter == "All" else role_filter,
            is_active=None if active_filter == "All" else (active_filter == "Active"),
        )
    except Exception:
        st.error("Could not load users.")
        return

    if not users:
        st.info("No users found.")
        return

    st.caption(f"{len(users)} user(s) found.")
    for u in users:
        status_text = "Active" if u.is_active else "Inactive"
        header = f"#{u.id} - {u.full_name} ({u.email}) - {u.role} - {status_text}"
        with st.expander(header, expanded=False):
            st.write(f"**Role:** {u.role}")
            st.write(f"**Email:** {u.email}")
            st.write(f"**Full name:** {u.full_name}")
            st.write(f"**Phone:** {u.phone or '-'}")
            st.write(f"**Active:** {u.is_active}")
            st.write(f"**Created:** {_format_time(u.created_at)}")
            st.write(f"**Last login:** {_format_time(u.last_login_at)}")

            if u.role != "admin" and u.id != user.id:
                if st.button(
                    "Deactivate" if u.is_active else "Activate",
                    key=f"toggle_user_{u.id}",
                ):
                    try:
                        toggle_user_active(user.id, u.id)
                    except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Could not update user status.")
                    else:
                        st.success("User status updated.")
                        st.rerun()


def _render_admin_donations(user) -> None:
    st.markdown("**All donations**")
    status_filter = st.selectbox(
        "Filter by status",
        options=["All"] + list(DONATION_STATUSES),
        format_func=lambda v: "All statuses" if v == "All" else STATUS_LABELS.get(v, v),
        key="admin_donation_status_filter",
    )
    category_filter = st.selectbox(
        "Filter by category",
        options=["All"] + list(CATEGORIES),
        format_func=lambda v: "All categories" if v == "All" else CATEGORY_LABELS.get(v, v),
        key="admin_donation_category_filter",
    )

    try:
        donations = list_all_donations(
            user.id,
            status=None if status_filter == "All" else status_filter,
            category=None if category_filter == "All" else category_filter,
        )
    except Exception:
        st.error("Could not load donations.")
        return

    if not donations:
        st.info("No donations found.")
        return

    st.caption(f"{len(donations)} donation(s) found.")
    for d in donations:
        status_text = STATUS_LABELS.get(d.status, d.status)
        header = f"#{d.id} - {d.food_name} - {status_text} - Donor #{d.donor_id}"
        with st.expander(header, expanded=False):
            st.write(f"**Status:** {status_text}")
            st.write(f"**Category:** {CATEGORY_LABELS.get(d.category, d.category)}")
            st.write(f"**Food type:** {FOOD_TYPE_LABELS.get(d.food_type, d.food_type)}")
            st.write(f"**Quantity:** {d.quantity_remaining} remaining of {d.quantity_total} {d.unit}")
            st.write(f"**Prepared:** {_format_time(d.preparation_time)}")
            st.write(f"**Last consumption:** {_format_time(d.last_consumption_time)}")
            st.write(f"**Pickup address:** {d.pickup_address}")
            st.write(f"**Created:** {_format_time(d.created_at)}")


def _render_admin_allocations(user) -> None:
    st.markdown("**All allocations**")
    status_filter = st.selectbox(
        "Filter by status",
        options=["All", "accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"],
        format_func=lambda v: "All statuses" if v == "All" else v.replace("_", " ").title(),
        key="admin_alloc_status_filter",
    )

    try:
        allocations = list_all_allocations(
            user.id,
            status=None if status_filter == "All" else status_filter,
        )
    except Exception:
        st.error("Could not load allocations.")
        return

    if not allocations:
        st.info("No allocations found.")
        return

    st.caption(f"{len(allocations)} allocation(s) found.")
    for a in allocations:
        status_text = a.status.replace("_", " ").title()
        header = f"Allocation #{a.id} - Donation #{a.donation_id} - NGO #{a.ngo_id} - {status_text}"
        with st.expander(header, expanded=False):
            st.write(f"**Quantity:** {a.quantity}")
            st.write(f"**Portions:** {a.portions}")
            st.write(f"**Status:** {status_text}")
            st.write(f"**Accepted at:** {_format_time(a.accepted_at)}")
            if a.pickup_scheduled_at:
                st.write(f"**Pickup scheduled:** {_format_time(a.pickup_scheduled_at)}")
            if a.pickup_completed_at:
                st.write(f"**Collected at:** {_format_time(a.pickup_completed_at)}")
            if a.distributed_at:
                st.write(f"**Distributed at:** {_format_time(a.distributed_at)}")
            if a.cancellation_reason:
                st.write(f"**Cancellation reason:** {a.cancellation_reason}")


def _render_admin_matching(user) -> None:
    st.markdown("**Donation matching**")
    st.info(
        "Matching is a recommendation only. It does not create an allocation. "
        "Only active, verified and eligible NGOs are shown."
    )
    try:
        donations = list_donations_for_matching_admin(user.id)
    except (MatchingError, AdminError) as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return

    if not donations:
        st.info("No open donations are available for matching right now.")
        return

    labels = {
        donation.donation_id: (
            f"#{donation.donation_id} - {donation.food_name} - "
            f"{donation.quantity_remaining} {donation.unit} - "
            f"{STATUS_LABELS.get(donation.status, donation.status)}"
        )
        for donation in donations
    }
    selected_id = st.selectbox(
        "Select a donation",
        options=list(labels),
        format_func=lambda value: labels[value],
        key="admin_match_donation",
    )
    selected = next(
        (donation for donation in donations if donation.donation_id == selected_id),
        None,
    )
    if selected is None:
        st.info("Select a donation to inspect matching NGOs.")
        return

    st.markdown("**Donation details**")
    st.write(f"**Donation:** #{selected.donation_id} - {selected.food_name}")
    st.write(f"**Status:** {STATUS_LABELS.get(selected.status, selected.status)}")
    st.write(
        f"**Category:** {CATEGORY_LABELS.get(selected.category, selected.category)} | "
        f"**Food type:** {_short_food_type(selected.food_type)}"
    )
    unit_label = UNIT_LABELS.get(selected.unit, selected.unit)
    st.write(
        f"**Quantity:** {selected.quantity_remaining} remaining of "
        f"{selected.quantity_total} {unit_label}"
    )
    st.write(f"**Listed portions:** {selected.portions_total} portions")
    st.write(
        f"**Last consumption:** {_format_time(selected.last_consumption_time)}"
    )
    st.write(f"**Pickup address:** {selected.pickup_address}")

    if not st.button("Show matching NGOs", key="admin_match_find"):
        st.caption(
            "Click 'Show matching NGOs' to see ranked eligible NGOs for this donation."
        )
        return

    try:
        matches = find_matching_ngos_for_donation(selected.donation_id, user.id)
    except (MatchingError, AdminError) as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return

    st.divider()
    st.markdown("**Ranked eligible NGOs**")
    if not matches:
        st.info("No eligible NGOs match this donation right now.")
        return
    st.caption(f"{len(matches)} eligible NGO(s) found, ranked by priority score.")
    for rank, match in enumerate(matches, start=1):
        _render_ngo_match_card(match, rank)


NOTIFICATION_TYPE_LABELS = {
    "info": "Info",
    "donation": "Donation",
    "allocation": "Allocation",
    "pickup": "Pickup",
    "verification": "Verification",
    "expiry": "Expiry",
    "system": "System",
}


def _render_notifications(user) -> None:
    """Show only the signed-in user's own notifications, newest first."""
    st.markdown(f"**{t('Notifications')}**")
    st.caption(t("Only notifications addressed to your own account are shown."))
    try:
        unread_count = get_unread_notification_count(user.id)
        notifications = get_notification_history(user.id)
    except NotificationError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return
    except Exception:
        st.error("Notifications could not be loaded. Please try again.")
        return

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        st.metric(t("Unread notifications"), unread_count)
    with col2:
        if st.button(t("Refresh notifications"), key=f"notif_refresh_{user.id}"):
            st.rerun()
    with col3:
        if st.button(
            t("Mark all as read"),
            key=f"notif_mark_all_{user.id}",
            disabled=unread_count == 0,
        ):
            try:
                updated = mark_all_notifications_read(user.id)
            except NotificationError as exc:
                st.error(str(exc))
            except SQLAlchemyError as exc:
                _handle_db_error(exc)
            except Exception:
                st.error("Notifications could not be updated. Please try again.")
            else:
                st.success(f"{updated} notification(s) marked as read.")
                st.rerun()

    if not notifications:
        st.info(t("You have no notifications yet."))
        return

    st.caption(f"{len(notifications)} notification(s), newest first.")
    for notification in notifications:
        status_text = t("Read") if notification.is_read else t("Unread")
        type_text = t(
            NOTIFICATION_TYPE_LABELS.get(
                notification.notification_type, notification.notification_type
            )
        )
        header = (
            f"[{status_text}] {notification.title} - {type_text} - "
            f"{_format_time(notification.created_at)}"
        )
        with st.expander(header, expanded=not notification.is_read):
            st.write(f"**{t('Status')}:** {status_text}")
            st.write(f"**{t('Type')}:** {type_text}")
            st.write(f"**{t('Received')}:** {_format_time(notification.created_at)}")
            if notification.donation_id is not None:
                st.write(f"**{t('Donation')}:** #{notification.donation_id}")
            if notification.allocation_id is not None:
                st.write(f"**{t('Allocation')}:** #{notification.allocation_id}")
            st.write(notification.message)
            if notification.is_read:
                if notification.read_at:
                    st.caption(f"Read at {_format_time(notification.read_at)}")
                else:
                    st.caption(t("Marked as read."))
            else:
                if st.button(t("Mark as read"), key=f"notif_read_{notification.id}"):
                    try:
                        mark_notification_read(notification.id, user.id)
                    except NotificationError as exc:
                        st.error(str(exc))
                    except SQLAlchemyError as exc:
                        _handle_db_error(exc)
                    except Exception:
                        st.error(
                            "The notification could not be updated. Please try again."
                        )
                    else:
                        st.rerun()


def _donation_map_point(donation) -> dict:
    return {
        "latitude": donation.pickup_latitude,
        "longitude": donation.pickup_longitude,
        "food_name": donation.food_name,
        "status": getattr(donation, "status", ""),
        "extra_rows": [
            (t("Pickup address"), donation.pickup_address),
            (t("Quantity remaining"), getattr(donation, "quantity_remaining", "")),
        ],
    }


def _ngo_map_point(profile_or_dict) -> dict:
    if isinstance(profile_or_dict, dict):
        return profile_or_dict
    profile = profile_or_dict
    return {
        "organization_name": profile.organization_name,
        "city": profile.city,
        "state": profile.state,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
        "service_area_km": float(profile.service_area_km),
        "is_accepting": bool(profile.is_accepting),
        "verification_status": profile.verification_status,
    }


def _map_tab_requested(state_key: str, button_key: str) -> bool:
    if st.button(t("Show map"), key=button_key):
        st.session_state[state_key] = True
    if not st.session_state.get(state_key):
        st.caption(
            t("Load the interactive map to see pickup points and NGO locations.")
        )
        return False
    return True


def _render_donor_map(user) -> None:
    profile = user.donor_profile
    st.markdown(f"**{t('Interactive map')}**")
    if not _map_tab_requested("donor_map_enabled", "donor_map_btn"):
        return
    try:
        donations = list_donations(user.id)
        ngos = list_verified_ngos_for_donor(user.id)
    except MapPermissionError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return
    except Exception:
        st.error("Could not load map data.")
        return

    st.markdown(f"**{t('Map filters')}**")
    col1, col2, col3 = st.columns(3)
    with col1:
        show_donations = st.checkbox(
            t("Show donations"), value=True, key="donor_map_show_donations"
        )
    with col2:
        show_ngos = st.checkbox(
            t("Show NGOs"), value=True, key="donor_map_show_ngos"
        )
    with col3:
        show_areas = st.checkbox(
            t("Show service areas"), value=True, key="donor_map_show_areas"
        )

    donation_points = [
        _donation_map_point(donation) for donation in donations
    ] if show_donations else []
    ngo_points = [_ngo_map_point(ngo) for ngo in ngos] if show_ngos else []

    if not donation_points and not ngo_points:
        st.info(t("Map is empty. Add donations or NGOs to see markers."))
    else:
        foodbridge_map = build_foodbridge_map(
            donations=donation_points,
            ngos=ngo_points,
            center=(profile.latitude, profile.longitude),
            show_service_areas=show_areas,
        )
        render_foodbridge_map(foodbridge_map, key="donor_map")

    st.divider()
    st.markdown(f"**{t('Location picker')}**")
    st.caption(
        t(
            "Click on the map to pick coordinates. Use the location button on the map to center it on your current position (the browser asks for permission)."
        )
    )
    stored = st.session_state.get("donor_map_picked")
    base_lat = stored[0] if stored else st.session_state.get(
        "don_pickup_latitude", profile.latitude
    )
    base_lon = stored[1] if stored else st.session_state.get(
        "don_pickup_longitude", profile.longitude
    )
    clicked = render_location_picker(
        key="donor_pick_map", current_lat=base_lat, current_lon=base_lon
    )
    if clicked is not None:
        st.session_state["donor_map_picked"] = (
            round(clicked[0], 6),
            round(clicked[1], 6),
        )
    picked = st.session_state.get("donor_map_picked")
    if not picked:
        return
    lat, lon = picked
    st.write(f"**{t('Picked coordinates')}:** {lat:.6f}, {lon:.6f}")
    if st.button(t("Use for new donation"), key="donor_apply_picked"):
        st.session_state["don_pickup_owner"] = user.id
        st.session_state["don_pickup_latitude"] = lat
        st.session_state["don_pickup_longitude"] = lon
        st.success(t("Coordinates applied to the Create donation form."))
        st.rerun()


def _render_ngo_map(user) -> None:
    profile = user.ngo_profile
    st.markdown(f"**{t('Interactive map')}**")
    if not _map_tab_requested("ngo_map_enabled", "ngo_map_btn"):
        return
    try:
        donations = list_available_donations(user.id)
        pickups = list_ngo_allocation_pickups(user.id)
    except MapPermissionError as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return
    except Exception:
        st.error("Could not load map data.")
        return

    st.markdown(f"**{t('Map filters')}**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        show_donations = st.checkbox(
            t("Show donations"), value=True, key="ngo_map_show_donations"
        )
    with col2:
        show_pickups = st.checkbox(
            t("Pickup locations"), value=True, key="ngo_map_show_pickups"
        )
    with col3:
        show_areas = st.checkbox(
            t("Show service areas"), value=True, key="ngo_map_show_areas"
        )
    with col4:
        within_area = st.checkbox(
            "Only within my service area", value=True, key="ngo_map_within_area"
        )

    donation_points = []
    if show_donations:
        for donation in donations:
            if within_area:
                distance = haversine_km(
                    profile.latitude,
                    profile.longitude,
                    donation.pickup_latitude,
                    donation.pickup_longitude,
                )
                if distance > float(profile.service_area_km):
                    continue
            donation_points.append(_donation_map_point(donation))

    pickup_points = []
    if show_pickups:
        for pickup in pickups:
            pickup_points.append(
                {
                    "latitude": pickup["latitude"],
                    "longitude": pickup["longitude"],
                    "food_name": pickup["food_name"],
                    "status": pickup["status"],
                    "extra_rows": [
                        (t("Pickup address"), pickup["pickup_address"]),
                        (t("Allocation"), f"#{pickup['allocation_id']}"),
                    ],
                }
            )

    foodbridge_map = build_foodbridge_map(
        donations=donation_points,
        ngos=[_ngo_map_point(profile)],
        allocation_points=pickup_points,
        center=(profile.latitude, profile.longitude),
        show_service_areas=show_areas,
    )
    render_foodbridge_map(foodbridge_map, key="ngo_map")

    st.divider()
    st.markdown(f"**{t('Location picker')}**")
    st.caption(
        t(
            "Click on the map to pick coordinates. Use the location button on the map to center it on your current position (the browser asks for permission)."
        )
    )
    stored = st.session_state.get("ngo_map_picked")
    base_lat = stored[0] if stored else st.session_state.get(
        "ngo_profile_lat", profile.latitude
    )
    base_lon = stored[1] if stored else st.session_state.get(
        "ngo_profile_lon", profile.longitude
    )
    clicked = render_location_picker(
        key="ngo_pick_map", current_lat=base_lat, current_lon=base_lon
    )
    if clicked is not None:
        st.session_state["ngo_map_picked"] = (
            round(clicked[0], 6),
            round(clicked[1], 6),
        )
    picked = st.session_state.get("ngo_map_picked")
    if not picked:
        return
    lat, lon = picked
    st.write(f"**{t('Picked coordinates')}:** {lat:.6f}, {lon:.6f}")
    if st.button(t("Use for NGO profile"), key="ngo_apply_picked"):
        st.session_state["ngo_profile_owner"] = user.id
        st.session_state["ngo_profile_lat"] = lat
        st.session_state["ngo_profile_lon"] = lon
        st.success(t("Coordinates applied to the NGO profile form."))
        st.rerun()


def _render_admin_map(user) -> None:
    st.markdown(f"**{t('Interactive map')}**")
    if not _map_tab_requested("admin_map_enabled", "admin_map_btn"):
        return
    try:
        donations = list_all_donations(user.id)
        verified = list_ngos_by_status(user.id, "verified")
    except (AdminError, AdminPermissionError) as exc:
        st.error(str(exc))
        return
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
        return
    except Exception:
        st.error("Could not load map data.")
        return

    st.markdown(f"**{t('Map filters')}**")
    col1, col2, col3 = st.columns(3)
    with col1:
        show_donations = st.checkbox(
            t("Show donations"), value=True, key="admin_map_show_donations"
        )
    with col2:
        show_ngos = st.checkbox(
            t("Show NGOs"), value=True, key="admin_map_show_ngos"
        )
    with col3:
        show_areas = st.checkbox(
            t("Show service areas"), value=True, key="admin_map_show_areas"
        )

    donation_points = [
        _donation_map_point(donation) for donation in donations
    ] if show_donations else []
    ngo_points = []
    if show_ngos:
        for _user, profile in verified:
            ngo_points.append(_ngo_map_point(profile))

    if not donation_points and not ngo_points:
        st.info(t("Map is empty. Add donations or NGOs to see markers."))
        return
    foodbridge_map = build_foodbridge_map(
        donations=donation_points,
        ngos=ngo_points,
        show_service_areas=show_areas,
    )
    render_foodbridge_map(foodbridge_map, key="admin_map")


def _render_home(user) -> None:
    header_left, header_right = st.columns([4, 1])
    with header_left:
        st.title("🍱 FoodBridge")
        st.write(f"{t('Signed in as')} **{user.full_name}** ({user.email})")
    with header_right:
        st.write("")
        st.write("")
        if st.button(t("Log out"), key="logout_button", width="stretch"):
            sign_out()
            st.rerun()

    st.markdown(f"**{t('Role')}:** {t(role_label(user.role))}")
    st.divider()

    if has_role(user, "ngo") and user.ngo_profile is not None:
        _render_ngo_dashboard(user)
    elif has_role(user, "donor") and user.donor_profile is not None:
        _render_donor_dashboard(user)
    elif has_role(user, "admin"):
        _render_admin_dashboard(user)
    else:
        st.info("Your role dashboard will be added in the next stage.")


def main() -> None:
    render_language_selector()
    try:
        user = get_signed_in_user()
    except MissingSettingError:
        _show_config_error()
        return
    except SQLAlchemyError:
        st.error("The database is not reachable right now. Please try again in a moment.")
        return

    if user is None:
        _render_auth_page()
    else:
        _render_home(user)


main()
