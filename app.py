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
from database.models import Donation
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


def _render_login() -> None:
    st.subheader("Log in")
    with st.form("login_form"):
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)

    if not submitted:
        return

    try:
        user = authenticate(email, password)
    except AuthError as exc:
        st.error(str(exc))
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    else:
        sign_in(user)
        st.rerun()


def _render_donor_registration() -> None:
    st.subheader("Register as a food donor")
    st.caption("Restaurants, hotels, event organizers and others can list surplus food.")
    with st.form("donor_register_form"):
        st.markdown("**Account**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full name", key="donor_full_name")
            email = st.text_input("Email", key="donor_email")
        with col2:
            phone = st.text_input("Phone (optional)", key="donor_phone")
            password = st.text_input(
                "Password", type="password", key="donor_password", help=PASSWORD_HELP
            )
            confirm = st.text_input(
                "Confirm password", type="password", key="donor_confirm_password"
            )

        st.markdown("**Organization and location**")
        col1, col2 = st.columns(2)
        with col1:
            organization_name = st.text_input("Organization name", key="donor_org")
            donor_type = st.selectbox(
                "Donor type",
                options=list(DONOR_TYPES),
                format_func=lambda value: DONOR_TYPE_LABELS.get(value, value),
                key="donor_type",
            )
            contact_person = st.text_input(
                "Contact person (optional)", key="donor_contact_person"
            )
            city = st.text_input("City", key="donor_city")
        with col2:
            address = st.text_area("Pickup address", key="donor_address", height=100)
            state = st.text_input("State (optional)", key="donor_state")
            pincode = st.text_input("Pincode (optional)", key="donor_pincode")

        col1, col2 = st.columns(2)
        with col1:
            latitude = st.number_input(
                "Latitude",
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
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                value=None,
                step=0.0001,
                format="%.6f",
                placeholder="e.g. 73.8567",
                key="donor_longitude",
            )

        submitted = st.form_submit_button(
            "Create donor account", type="primary", use_container_width=True
        )

    if not submitted:
        return

    if password != confirm:
        st.error("Passwords do not match.")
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
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error("Registration failed. Please try again.")
    else:
        sign_in(user)
        st.rerun()


def _render_ngo_registration() -> None:
    st.subheader("Register as an NGO")
    st.caption(
        "Submit your organization details for verification. An administrator "
        "reviews the request before your NGO becomes active for matching."
    )
    with st.form("ngo_register_form"):
        st.markdown("**Account**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full name", key="ngo_full_name")
            email = st.text_input("Email", key="ngo_email")
        with col2:
            phone = st.text_input("Phone (optional)", key="ngo_phone")
            password = st.text_input(
                "Password", type="password", key="ngo_password", help=PASSWORD_HELP
            )
            confirm = st.text_input(
                "Confirm password", type="password", key="ngo_confirm_password"
            )

        st.markdown("**Organization and location**")
        col1, col2 = st.columns(2)
        with col1:
            organization_name = st.text_input("NGO name", key="ngo_org")
            registration_number = st.text_input(
                "Registration number", key="ngo_registration_number"
            )
            contact_person = st.text_input(
                "Contact person (optional)", key="ngo_contact_person"
            )
            city = st.text_input("City", key="ngo_city")
        with col2:
            address = st.text_area("Organization address", key="ngo_address", height=100)
            state = st.text_input("State (optional)", key="ngo_state")
            pincode = st.text_input("Pincode (optional)", key="ngo_pincode")

        col1, col2 = st.columns(2)
        with col1:
            latitude = st.number_input(
                "Latitude",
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
                "Longitude",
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
                "Service area (km)",
                min_value=1.0,
                max_value=200.0,
                value=20.0,
                step=1.0,
                key="ngo_service_area",
            )
        with col2:
            daily_capacity = st.number_input(
                "Daily capacity (meal portions)",
                min_value=1.0,
                value=50.0,
                step=1.0,
                key="ngo_daily_capacity",
            )

        verification_details = st.text_area(
            "Verification details",
            height=120,
            key="ngo_verification_details",
            help=(
                "Add your registration authority, date of registration and any "
                "other details the administrator should check."
            ),
        )

        submitted = st.form_submit_button(
            "Submit NGO registration", type="primary", use_container_width=True
        )

    if not submitted:
        return

    if password != confirm:
        st.error("Passwords do not match.")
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
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error("Registration failed. Please try again.")
    else:
        sign_in(user)
        st.rerun()


def _render_auth_page() -> None:
    st.title("🍱 FoodBridge")
    st.subheader("AI-Powered Surplus Food Identification and Redistribution Platform")
    st.write(
        "Connecting food donors with NGOs to reduce food waste and support communities."
    )
    st.divider()

    login_tab, donor_tab, ngo_tab = st.tabs(
        ["Log in", "Register as donor", "Register as NGO"]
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
    st.success("Your donor account is active.")

    create_tab, list_tab = st.tabs(["Create donation", "My donations"])
    with create_tab:
        _render_create_donation(user)
    with list_tab:
        _render_my_donations(user)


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


def _render_create_donation(user) -> None:
    profile = user.donor_profile
    st.markdown("**New donation**")
    st.info(FOOD_SAFETY_NOTICE)
    st.caption(
        "Food handling and storage: keep hot food hot and cold food cold. "
        "Store food in clean, covered containers. Refrigerate leftovers quickly. "
        "Enter the real preparation time and a safe last consumption time."
    )

    now_local = datetime.now().replace(microsecond=0)
    with st.form("create_donation_form"):
        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input("Food name", key="don_food_name")
            category = st.selectbox(
                "Food category",
                options=list(CATEGORIES),
                format_func=lambda value: CATEGORY_LABELS.get(value, value),
                key="don_category",
            )
            food_type = st.radio(
                "Food type",
                options=list(FOOD_TYPES),
                format_func=lambda value: FOOD_TYPE_LABELS.get(value, value),
                horizontal=True,
                key="don_food_type",
            )
            quantity = st.number_input(
                "Quantity",
                min_value=0.01,
                max_value=9999999.99,
                value=1.0,
                step=0.5,
                format="%.2f",
                key="don_quantity",
            )
            unit = st.selectbox(
                "Unit",
                options=list(UNITS),
                format_func=lambda value: UNIT_LABELS.get(value, value),
                key="don_unit",
            )
            estimated_portions = st.number_input(
                "Estimated meal portions (optional)",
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
                "Preparation date and time",
                value=now_local - timedelta(minutes=30),
                key="don_prep_time",
            )
            last_consumption_time = st.datetime_input(
                "Last consumption date and time",
                value=now_local + timedelta(hours=6),
                key="don_last_time",
            )
            image_file = st.file_uploader(
                "Food image (optional)",
                type=["jpg", "jpeg", "png", "webp"],
                key="don_image",
                help="The image is resized and compressed before it is saved.",
            )
            description = st.text_area(
                "Description (optional)", key="don_description", height=80
            )

        st.markdown("**Pickup details**")
        col1, col2 = st.columns(2)
        with col1:
            pickup_address = st.text_area(
                "Pickup address", value=profile.address, key="don_pickup_address", height=80
            )
            contact_name = st.text_input(
                "Contact name", value=user.full_name, key="don_contact_name"
            )
        with col2:
            pickup_latitude = st.number_input(
                "Pickup latitude",
                min_value=-90.0,
                max_value=90.0,
                value=float(profile.latitude),
                step=0.0001,
                format="%.6f",
                key="don_pickup_latitude",
            )
            pickup_longitude = st.number_input(
                "Pickup longitude",
                min_value=-180.0,
                max_value=180.0,
                value=float(profile.longitude),
                step=0.0001,
                format="%.6f",
                key="don_pickup_longitude",
            )
            contact_phone = st.text_input(
                "Contact phone (optional)",
                value=user.phone or "",
                key="don_contact_phone",
            )

        st.markdown("**Storage and handling**")
        storage_instructions = st.text_area(
            "Storage instructions",
            key="don_storage_instructions",
            height=80,
            placeholder="Example: Keep refrigerated below 5 C in a covered container.",
        )
        handling_instructions = st.text_area(
            "Handling instructions (optional)",
            key="don_handling_instructions",
            height=80,
            placeholder="Example: Reheat before serving. Contains nuts.",
        )

        submitted = st.form_submit_button(
            "Post donation", type="primary", use_container_width=True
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
        st.error("The donation could not be saved. Please try again.")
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
            "Save changes", type="primary", use_container_width=True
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
    st.markdown("**My donations**")
    st.info(FOOD_SAFETY_NOTICE)

    col1, col2 = st.columns(2)
    with col1:
        category_filter = st.selectbox(
            "Filter by category",
            options=["All"] + list(CATEGORIES),
            format_func=lambda value: "All categories"
            if value == "All"
            else CATEGORY_LABELS.get(value, value),
            key="don_filter_category",
        )
    with col2:
        status_filter = st.selectbox(
            "Filter by status",
            options=["All"] + list(DONATION_STATUSES),
            format_func=lambda value: "All statuses"
            if value == "All"
            else STATUS_LABELS.get(value, value),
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
        st.info("No donations match these filters yet.")
        return

    st.caption(f"{len(donations)} donation(s) found.")
    for donation in donations:
        status_text = STATUS_LABELS.get(donation.status, donation.status)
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
    st.markdown("**Status history**")
    labels = {
        donation.id: f"#{donation.id} - {donation.food_name}" for donation in donations
    }
    selected_id = st.selectbox(
        "Select a donation to see its status history",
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


def _render_home(user) -> None:
    header_left, header_right = st.columns([4, 1])
    with header_left:
        st.title("🍱 FoodBridge")
        st.write(f"Signed in as **{user.full_name}** ({user.email})")
    with header_right:
        st.write("")
        st.write("")
        if st.button("Log out", key="logout_button", use_container_width=True):
            sign_out()
            st.rerun()

    st.markdown(f"**Role:** {role_label(user.role)}")
    st.divider()

    if has_role(user, "ngo") and user.ngo_profile is not None:
        profile = user.ngo_profile
        st.subheader(profile.organization_name)
        st.caption(f"Registration number: {profile.registration_number}")
        status = profile.verification_status
        if status == "pending":
            st.warning(
                "Your NGO verification is pending. An administrator will review "
                "the details you submitted."
            )
        elif status == "verified":
            st.success("Your NGO is verified.")
        else:
            st.error("Your NGO verification was rejected.")
            if profile.verification_notes:
                st.write(f"Administrator note: {profile.verification_notes}")
        st.info("The NGO dashboard will be added in Stage 3.")
    elif has_role(user, "donor") and user.donor_profile is not None:
        _render_donor_dashboard(user)
    elif has_role(user, "admin"):
        st.success("Administrator account is active.")
        st.info(
            "Admin tools for NGO verification review and user management are "
            "planned for later stages."
        )
    else:
        st.info("Your role dashboard will be added in the next stage.")


def main() -> None:
    try:
        user = get_signed_in_user()
    except SQLAlchemyError:
        st.error("The database is not reachable right now. Please try again in a moment.")
        return

    if user is None:
        _render_auth_page()
    else:
        _render_home(user)


main()
