"""FoodBridge Streamlit app: welcome page with login and registration.

Stage 2 covers:
- Login with email and password (bcrypt check).
- Donor registration with profile details.
- NGO registration with verification details (status starts as `pending`).
- Basic role-aware landing screen. Role dashboards come in Stage 3.
"""

from __future__ import annotations

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from services.auth_service import (
    DONOR_TYPES,
    AuthError,
    ValidationError,
    authenticate,
    register_donor,
    register_ngo,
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
        profile = user.donor_profile
        st.subheader(profile.organization_name)
        st.success("Your donor account is active.")
        st.info("The donor dashboard will be added in Stage 3.")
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
