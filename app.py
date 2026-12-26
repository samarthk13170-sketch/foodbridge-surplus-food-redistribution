"""FoodBridge Streamlit app: authentication and donor donation management.

Stage 2: login, donor and NGO registration, role-aware landing.
Stage 3: donor donation management (create, list with filters, edit, cancel,
status lifecycle and food safety notices).
"""

from __future__ import annotations

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from datetime import datetime, time, timedelta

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
    AllocationPermissionError,
    AllocationStateError,
    AllocationValidationError,
    accept_donation,
    cancel_allocation,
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
    create_admin_account,
    get_admin_dashboard_stats,
    get_ngo_dashboard_stats,
    get_public_impact_stats,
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
from utils.i18n import get_language, render_language_selector, t, tf
from utils.time_utils import IST, format_ist, to_24_hour, to_ist_naive, to_utc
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

st.markdown(
    """
    <style>
      :root { --fb-green: #2e7d32; --fb-green-light: #4caf50; --fb-amber: #f57c00; }
      .stApp { background: linear-gradient(180deg, #f7fbf7 0%, #ffffff 100%); }
      h1, h2, h3 { color: #1b5e20; font-weight: 700; }
      .stButton > button { background-color: #2e7d32; color: white; border-radius: 8px; border: none; }
      .stButton > button:hover { background-color: #1b5e20; color: white; }
      [data-testid="stMetric"] { background: #e8f5e9; padding: 10px; border-radius: 8px; }
      .stExpander { border: 1px solid #c8e6c9; border-radius: 8px; }
      hr { border-color: #c8e6c9; }
      .st-key-fb_header {
        padding-bottom: 0.75rem;
        border-bottom: 1px solid #c8e6c9;
        margin-bottom: 0.75rem;
      }
      .st-key-fb_header h1 { margin-bottom: 0; padding-bottom: 0; }
      .st-key-fb_language { display: flex; justify-content: flex-end; }
      .st-key-fb_language .stSelectbox {
        width: 100%;
        max-width: 190px;
        margin-left: auto;
      }
      .st-key-fb_language div[data-baseweb="select"] > div {
        background-color: #f1f8f1;
        border: 1px solid #c8e6c9;
        border-radius: 10px;
        color: #1b5e20;
        font-weight: 600;
        min-height: 2.35rem;
      }
      .st-key-fb_language div[data-baseweb="select"] > div:hover {
        border-color: #2e7d32;
      }
      .st-key-fb_language div[data-baseweb="select"] > div:focus-within {
        border-color: #2e7d32;
        box-shadow: 0 0 0 2px rgba(46, 125, 50, 0.15);
      }
      .st-key-fb_language div[data-baseweb="select"] span { color: #1b5e20; }
      /* Landing page and auth styles */
      .stApp:has(.st-key-fb_landing) { background: #faf6ee; }
      .st-key-fb_landing { max-width: 1120px; margin: 0 auto; }
      .fb-section { scroll-margin-top: 5rem; }
      .fb-hero {
        display: flex; gap: 2rem; align-items: center; justify-content: space-between;
        padding: 2.2rem 2rem; border-radius: 24px;
        background: linear-gradient(135deg, #edf6ee 0%, #fdf6e8 100%);
        border: 1px solid #dbe9d8; box-shadow: 0 10px 30px rgba(31, 92, 58, 0.08);
      }
      .fb-hero-copy { flex: 1.4; min-width: 0; }
      .fb-eyebrow {
        display: inline-block; padding: 0.25rem 0.75rem; border-radius: 999px;
        background: #e3f1e3; color: #1f5c3a; font-weight: 700; font-size: 0.78rem;
        letter-spacing: 0.04em; text-transform: uppercase;
      }
      .fb-hero-title {
        font-size: clamp(1.8rem, 4vw, 3rem); line-height: 1.12; color: #1b4d32;
        margin: 0.8rem 0 0.7rem; font-weight: 800; white-space: normal;
      }
      .fb-hero-desc { color: #3f4f45; font-size: 1.05rem; line-height: 1.6; margin: 0; max-width: 36rem; }
      .fb-hero-art { flex: 1; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; max-width: 300px; }
      .fb-hero-tile {
        background: #fff; border: 1px solid #e8dfce; border-radius: 18px; padding: 1rem;
        text-align: center; font-size: 2rem; box-shadow: 0 6px 18px rgba(31, 92, 58, 0.07);
      }
      .fb-hero-tile span { display: block; font-size: 0.72rem; color: #5c6b60; font-weight: 600; margin-top: 0.35rem; }
      .fb-section-gap { margin-top: 2.5rem; }
      .fb-section-title { font-size: clamp(1.4rem, 2.6vw, 2rem); color: #1b4d32; font-weight: 800; margin: 0 0 0.35rem; white-space: normal; }
      .fb-section-sub { color: #5c6b60; margin: 0 0 1.2rem; }
      .fb-stats-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
      .fb-stat-card {
        background: #fff; border: 1px solid #e8dfce; border-radius: 18px; padding: 1.2rem 1rem;
        text-align: center; box-shadow: 0 6px 18px rgba(31, 92, 58, 0.06);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
      }
      .fb-stat-card:hover { transform: translateY(-3px); box-shadow: 0 12px 26px rgba(31, 92, 58, 0.12); }
      .fb-stat-value { font-size: 2rem; font-weight: 800; color: #1f5c3a; line-height: 1.1; }
      .fb-stat-label { color: #5c6b60; font-size: 0.9rem; margin-top: 0.35rem; }
      .fb-grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
      .fb-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
      .fb-card {
        background: #fff; border: 1px solid #ebe3d4; border-radius: 18px; padding: 1.2rem 1.25rem;
        box-shadow: 0 6px 18px rgba(31, 92, 58, 0.05);
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
      }
      .fb-card:hover { transform: translateY(-3px); border-color: #cfe3cf; box-shadow: 0 12px 26px rgba(31, 92, 58, 0.11); }
      .fb-card h3 { margin: 0 0 0.45rem; font-size: 1.05rem; color: #1f5c3a; }
      .fb-card p { margin: 0; color: #4c5b51; font-size: 0.93rem; line-height: 1.55; }
      .fb-card-icon { font-size: 1.5rem; margin-bottom: 0.5rem; }
      .fb-steps { margin: 0.6rem 0 0; padding-left: 1.2rem; color: #3f4f45; line-height: 1.75; }
      .fb-cta {
        margin-top: 2.5rem; padding: 2rem; border-radius: 24px;
        background: linear-gradient(135deg, #1f5c3a 0%, #2e7d32 60%, #a8641f 160%);
        color: #fff; text-align: center; box-shadow: 0 14px 34px rgba(31, 92, 58, 0.18);
      }
      .fb-cta h2 { color: #fff; margin: 0 0 0.5rem; font-size: clamp(1.5rem, 3vw, 2.1rem); white-space: normal; }
      .fb-cta p { color: #e9f5ea; margin: 0 auto 0.4rem; max-width: 42rem; }
      .fb-auth-shell {
        margin-top: 1.5rem; padding: 1.5rem; border-radius: 22px; background: #fff;
        border: 1px solid #e8dfce; box-shadow: 0 8px 24px rgba(31, 92, 58, 0.07);
      }
      .fb-auth-title { margin: 0 0 0.25rem; color: #1b4d32; font-size: 1.6rem; font-weight: 800; white-space: normal; }
      .fb-auth-sub { margin: 0 0 0.8rem; color: #5c6b60; }
      .fb-auth-note { background: #f7faf6; border: 1px solid #dfeadf; border-radius: 12px; padding: 0.75rem 1rem; color: #3f4f45; font-size: 0.92rem; }
      .st-key-fb_menu_toggle { position: fixed; top: 0.9rem; left: 0.9rem; z-index: 1000004; width: auto; }
      .st-key-fb_menu_toggle button {
        background: transparent; color: #1f5c3a; border: 1px solid #cfe3cf; border-radius: 10px;
        font-size: 1.2rem; padding: 0; width: 2.4rem; height: 2.4rem; min-height: 2.4rem; box-shadow: none;
      }
      .st-key-fb_menu_toggle button:hover { background: #e8f5e9; color: #1f5c3a; }
      .stApp:has(.st-key-fb_menu_toggle) .st-key-fb_header h1 { padding-left: 2.7rem; }
      .fb-drawer-overlay { position: fixed; inset: 0; background: rgba(16, 35, 24, 0.45); z-index: 1000000; }
      .fb-drawer {
        position: fixed; top: 0; left: 0; height: 100vh; width: min(320px, 84vw);
        background: #fdfaf3; border-right: 1px solid #e6dcc9;
        box-shadow: 6px 0 28px rgba(16, 35, 24, 0.2); z-index: 1000001;
        padding: 1.4rem 1.1rem; overflow-y: auto; animation: fbSlideIn 0.2s ease-out;
      }
      @keyframes fbSlideIn { from { transform: translateX(-100%); } to { transform: translateX(0); } }
      .fb-drawer-brand {
        font-size: 1.25rem; font-weight: 800; color: #1b4d32; padding: 0.2rem 0.5rem 1rem;
        border-bottom: 1px solid #e6dcc9; margin-bottom: 0.75rem;
      }
      .fb-nav-link {
        display: flex; align-items: center; gap: 0.7rem; padding: 0.7rem 0.75rem;
        border-radius: 12px; color: #254335; text-decoration: none; font-weight: 600;
        font-size: 0.98rem; transition: background 0.15s ease, color 0.15s ease;
      }
      .fb-nav-link:hover { background: #e8f2e8; color: #1f5c3a; }
      .fb-nav-icon { width: 1.6rem; text-align: center; font-size: 1.05rem; }
      .fb-nav-sep { height: 1px; background: #e6dcc9; margin: 0.6rem 0.4rem; }
      .fb-nav-login { color: #8a4a1c; }
      .fb-nav-login:hover { background: #fbefdf; color: #6b3612; }
      .st-key-fb_menu_close { position: fixed; top: 1rem; left: calc(min(320px, 84vw) - 3.2rem); z-index: 1000002; width: auto; }
      .st-key-fb_menu_close button {
        width: 2.3rem; height: 2.3rem; min-height: 2.3rem; padding: 0; border-radius: 999px;
        background: #1f5c3a; color: #fff; font-size: 1rem; line-height: 1; border: none;
      }
      .st-key-fb_menu_close button:hover { background: #16452c; color: #fff; }
      .st-key-fb_final_cta {
        margin-top: 2.5rem; padding: 2rem; border-radius: 24px;
        background: linear-gradient(135deg, #1f5c3a 0%, #2e7d32 60%, #a8641f 160%);
        box-shadow: 0 14px 34px rgba(31, 92, 58, 0.18);
      }
      .st-key-fb_final_cta h2 { color: #fff; margin: 0 0 0.5rem; font-size: clamp(1.5rem, 3vw, 2.1rem); white-space: normal; }
      .st-key-fb_final_cta p { color: #e9f5ea; margin: 0 0 0.6rem; max-width: 42rem; }
      .st-key-fb_final_cta .stButton > button { background: #fff; color: #1f5c3a; font-weight: 700; }
      .st-key-fb_final_cta .stButton > button:hover { background: #eef7ee; color: #16452c; }
      .st-key-fb_auth_panel { margin-top: 1.5rem; padding: 1.5rem; border-radius: 22px; background: #fff; border: 1px solid #e8dfce; box-shadow: 0 8px 24px rgba(31, 92, 58, 0.07); }
      @media (max-width: 768px) {
        .stApp { font-size: 14px; }
        .stButton > button { width: 100%; }
        [data-testid="stMetric"] { padding: 6px; }
        h1 { font-size: 1.8rem; }
        h2 { font-size: 1.4rem; }
        h3 { font-size: 1.2rem; }
        .st-key-fb_header { padding-bottom: 0.5rem; margin-bottom: 0.5rem; }
        .st-key-fb_header h1 { font-size: 1.5rem; white-space: nowrap; }
        .st-key-fb_language .stSelectbox { max-width: 150px; }
        .st-key-fb_language div[data-baseweb="select"] > div {
          font-size: 0.85rem;
          min-height: 2.1rem;
          padding-left: 0.4rem;
          padding-right: 0.25rem;
        }
      }
      @media (max-width: 768px) {
        .fb-hero { flex-direction: column; align-items: stretch; padding: 1.5rem 1.25rem; gap: 1.25rem; }
        .fb-hero-art { max-width: none; grid-template-columns: repeat(4, minmax(0, 1fr)); }
        .fb-hero-tile { padding: 0.65rem 0.4rem; font-size: 1.5rem; }
        .fb-stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .fb-grid-2, .fb-grid-3 { grid-template-columns: 1fr; }
        .st-key-fb_final_cta, .st-key-fb_auth_panel { padding: 1.25rem 1rem; }
        .fb-drawer { width: min(300px, 85vw); }
        .st-key-fb_menu_close { left: calc(min(300px, 85vw) - 3.2rem); }
        .stApp:has(.st-key-fb_menu_toggle) .st-key-fb_header h1 { padding-left: 2.3rem; }
        .st-key-fb_menu_toggle button { width: 2.2rem; height: 2.2rem; min-height: 2.2rem; }
      }
      @media (max-width: 480px) {
        .st-key-fb_header h1 { font-size: 1.3rem; }
        .st-key-fb_language .stSelectbox { max-width: 140px; }
        .fb-stat-value { font-size: 1.6rem; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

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

ALLOCATION_STATUS_LABELS = {
    "accepted": "Accepted",
    "pickup_scheduled": "Pickup scheduled",
    "collected": "Collected",
    "distributed": "Distributed",
    "cancelled": "Cancelled",
    "expired": "Expired",
}

VERIFICATION_STATUS_LABELS = {
    "pending": "Pending",
    "verified": "Verified",
    "rejected": "Rejected",
}


def _handle_db_error(exc: SQLAlchemyError) -> None:
    st.error(t("The database is not reachable right now. Please try again in a moment."))


def _show_config_error() -> None:
    st.error(
        t(
            "The app is not configured yet. Add DATABASE_URL to the app "
            "secrets or to the local .env file."
        )
    )


def _render_login() -> None:
    st.subheader(t("Log in"))
    st.caption(
        t(
            "Existing donor and NGO accounts log in with the email and "
            "password used at registration."
        )
    )
    role = st.radio(
        t("Log in as"),
        options=["donor", "ngo"],
        format_func=lambda value, lang=get_language(): t(
            "Donor" if value == "donor" else "NGO", lang
        ),
        horizontal=True,
        key=_lang_key("login_role"),
    )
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
        if user.role != role:
            chosen = t("Donor" if role == "donor" else "NGO")
            st.error(tf("This account is not registered as {role}.", role=chosen))
            return
        sign_in(user)
        st.rerun()


def _render_admin_login() -> None:
    st.subheader(t("Administrator login"))
    st.caption(
        t(
            "Only existing administrators can log in here. New administrator "
            "accounts are created by a signed-in administrator from the admin "
            "dashboard. Public admin registration is not allowed."
        )
    )
    with st.form("admin_login_form"):
        email = st.text_input(t("Email"), key="admin_login_email")
        password = st.text_input(
            t("Password"), type="password", key="admin_login_password"
        )
        submitted = st.form_submit_button(
            t("Admin log in"), type="primary", width="stretch"
        )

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
        if user.role != "admin":
            st.error(t("This account is not an administrator account."))
            return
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
                t("Password"), type="password", key="donor_password", help=t(PASSWORD_HELP)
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
                format_func=lambda value, lang=get_language(): t(
                    DONOR_TYPE_LABELS.get(value, value), lang
                ),
                key=_lang_key("donor_type"),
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
                help=t("From Google Maps: right-click the pickup point and copy the coordinates."),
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
                t("Password"), type="password", key="ngo_password", help=t(PASSWORD_HELP)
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
                help=t("From Google Maps: right-click the NGO location and copy the coordinates."),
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
            help=t(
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
        st.error(t("Registration failed. Please try again."))
    else:
        sign_in(user)
        st.rerun()


AUTH_MODE_LABELS = {
    "login": "Log in",
    "donor": "Register as donor",
    "ngo": "Register as NGO",
    "admin": "Administrator",
}


def _set_auth_mode(mode: str) -> None:
    st.session_state["fb_pending_auth_mode"] = mode
    st.session_state["fb_scroll_to_auth"] = True


def _render_matching_explanation() -> None:
    st.markdown(f"#### {t('How FoodBridge Matching Works')}")
    st.write(
        t(
            "FoodBridge connects surplus food from donors with NGOs that can "
            "collect and distribute it."
        )
    )
    st.markdown(
        "1. " + t("Donor creates a donation.") + " "
        + t("The donor enters food details, quantity, category, preparation "
            "time, last consumption time, pickup address and location. The "
            "donation is saved and becomes available to eligible NGOs.")
    )
    st.markdown(
        "2. " + t("Suitable NGOs are identified.") + " "
        + t("FoodBridge checks NGO verification status, location and "
            "distance from the pickup point, service area, food category, "
            "quantity and available capacity.")
    )
    st.markdown(
        "3. " + t("Donations are matched or recommended.") + " "
        + t("The matching service ranks NGOs using distance, urgency and "
            "capacity. It shows why an NGO is recommended. Matching is "
            "rule-based, not AI decision making.")
    )
    st.markdown(
        "4. " + t("NGO accepts a donation.") + " "
        + t("A verified NGO reviews available and recommended donations and "
            "accepts an eligible donation. FoodBridge prevents two NGOs from "
            "accepting the same remaining quantity.")
    )
    st.markdown(
        "5. " + t("Pickup and distribution are coordinated.") + " "
        + t("Donor and NGO can view pickup information. The NGO coordinates "
            "collection and updates collection and distribution status.")
    )


def _render_hero() -> None:
    tiles = [
        ("🍱", t("Meals")),
        ("🥗", t("Fresh produce")),
        ("🤝", t("Community")),
        ("🌱", t("Less waste")),
    ]
    tiles_html = "".join(
        f'<div class="fb-hero-tile">{icon}<span>{label}</span></div>'
        for icon, label in tiles
    )
    st.markdown(
        f"""
        <div id="home" class="fb-section fb-hero">
          <div class="fb-hero-copy">
            <span class="fb-eyebrow">🍱 FoodBridge</span>
            <h2 class="fb-hero-title">{t('Turn Surplus Food Into Meals. Make Every Meal Count.')}</h2>
            <p class="fb-hero-desc">{t('FoodBridge connects food donors with verified NGOs to redistribute surplus edible food, reduce food waste and support communities.')}</p>
          </div>
          <div class="fb-hero-art">{tiles_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col1, col2, _spacer = st.columns([1.3, 1.3, 3])
    with col1:
        st.button(
            t("Donate Surplus Food"),
            key="hero_donate_btn",
            type="primary",
            width="stretch",
            on_click=_set_auth_mode,
            args=("donor",),
        )
    with col2:
        st.button(
            t("Join as an NGO"),
            key="hero_ngo_btn",
            width="stretch",
            on_click=_set_auth_mode,
            args=("ngo",),
        )


def _render_impact_stats() -> None:
    try:
        stats = get_public_impact_stats()
    except Exception:
        stats = {
            "total_donations": 0,
            "completed_donations": 0,
            "registered_donors": 0,
            "verified_ngos": 0,
        }
    cards = [
        (t("Total Donations"), stats["total_donations"]),
        (t("Completed Donations"), stats["completed_donations"]),
        (t("Registered Donors"), stats["registered_donors"]),
        (t("Verified NGOs"), stats["verified_ngos"]),
    ]
    cards_html = "".join(
        f'<div class="fb-stat-card"><div class="fb-stat-value">{value}</div>'
        f'<div class="fb-stat-label">{label}</div></div>'
        for label, value in cards
    )
    st.markdown(
        f"""
        <div id="impact" class="fb-section fb-section-gap">
          <h2 class="fb-section-title">{t('Our Impact')}</h2>
          <p class="fb-section-sub">{t('Live figures from FoodBridge.')}</p>
          <div class="fb-stats-grid">{cards_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_how_it_works() -> None:
    donor_steps = [
        t("Register your organization."),
        t("List your surplus food."),
        t("Get suitable NGO matches."),
        t("Confirm allocation and pickup."),
    ]
    ngo_steps = [
        t("Register your NGO."),
        t("Complete verification."),
        t("Discover suitable donations."),
        t("Accept and collect food."),
    ]
    donor_html = "".join(f"<li>{step}</li>" for step in donor_steps)
    ngo_html = "".join(f"<li>{step}</li>" for step in ngo_steps)
    st.markdown(
        f"""
        <div id="how-it-works" class="fb-section fb-section-gap">
          <h2 class="fb-section-title">{t('How FoodBridge Works')}</h2>
          <p class="fb-section-sub">{t('Two simple workflows connect surplus food with communities.')}</p>
          <div class="fb-grid-2">
            <div class="fb-card">
              <div class="fb-card-icon">🍽️</div>
              <h3>{t('For Donors')}</h3>
              <ol class="fb-steps">{donor_html}</ol>
            </div>
            <div class="fb-card">
              <div class="fb-card-icon">🤲</div>
              <h3>{t('For NGOs')}</h3>
              <ol class="fb-steps">{ngo_html}</ol>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _render_matching_explanation()


def _render_food_safety() -> None:
    points = [
        (
            "🧼",
            t("Food quality and safe handling"),
            t("Donors describe how the food was stored and handled so NGOs can check it before collection."),
        ),
        (
            "⏱️",
            t("Consumption deadlines"),
            t("Each donation shows a last consumption time, so NGOs can plan a safe pickup and distribution."),
        ),
        (
            "📝",
            t("Accurate food descriptions and quantities"),
            t("Clear details about food type, quantity and preparation time help NGOs decide if they can accept."),
        ),
        (
            "✅",
            t("Verified NGO participation"),
            t("Only NGOs approved by a FoodBridge administrator can accept and collect donations."),
        ),
        (
            "📍",
            t("Pickup coordination"),
            t("Donors and NGOs see pickup details, contact information and status updates in one place."),
        ),
    ]
    cards_html = "".join(
        f'<div class="fb-card"><div class="fb-card-icon">{icon}</div>'
        f'<h3>{title}</h3><p>{body}</p></div>'
        for icon, title, body in points
    )
    st.markdown(
        f"""
        <div id="food-safety" class="fb-section fb-section-gap">
          <h2 class="fb-section-title">{t('Food Safety and Trust')}</h2>
          <p class="fb-section-sub">{t('Clear information helps every pickup go safely.')}</p>
          <div class="fb-grid-2">{cards_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(t(FOOD_SAFETY_NOTICE))


def _render_why_foodbridge() -> None:
    features = [
        (
            "♻️",
            t("Reduce food waste"),
            t("Give surplus edible food a second purpose instead of sending it to waste."),
        ),
        (
            "🤝",
            t("Connect donors with suitable NGOs"),
            t("FoodBridge brings donors and verified NGOs together in one shared space."),
        ),
        (
            "📍",
            t("Location-based matching"),
            t("Rule-based recommendations rank NGOs by distance, urgency and capacity. Matching is not AI decision making."),
        ),
        (
            "⚖️",
            t("Partial food allocation"),
            t("An NGO can accept part of a donation when it cannot take the full quantity."),
        ),
        (
            "🔔",
            t("Notifications and pickup coordination"),
            t("In-app notifications keep donors and NGOs informed about requests, approvals and pickups."),
        ),
        (
            "🌐",
            t("Multilingual accessibility"),
            t("Use FoodBridge in English, Hindi or Marathi at any time."),
        ),
    ]
    cards_html = "".join(
        f'<div class="fb-card"><div class="fb-card-icon">{icon}</div>'
        f'<h3>{title}</h3><p>{body}</p></div>'
        for icon, title, body in features
    )
    st.markdown(
        f"""
        <div id="why-foodbridge" class="fb-section fb-section-gap">
          <h2 class="fb-section-title">{t('Why FoodBridge?')}</h2>
          <p class="fb-section-sub">{t('Practical tools for donors and NGOs working to share food.')}</p>
          <div class="fb-grid-3">{cards_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_final_cta() -> None:
    with st.container(key="fb_final_cta"):
        st.markdown(
            f"""
            <div id="cta" class="fb-section">
              <h2>{t('Be Part of the Solution. Share Food, Spread Hope.')}</h2>
              <p>{t('Whether you have surplus food or a community to serve, FoodBridge connects you with the right partner.')}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        col1, col2, col3 = st.columns(3)
        with col1:
            st.button(
                t("Register as Donor"),
                key="cta_donor_btn",
                width="stretch",
                on_click=_set_auth_mode,
                args=("donor",),
            )
        with col2:
            st.button(
                t("Register as NGO"),
                key="cta_ngo_btn",
                width="stretch",
                on_click=_set_auth_mode,
                args=("ngo",),
            )
        with col3:
            st.button(
                t("Existing User Login"),
                key="cta_login_btn",
                width="stretch",
                on_click=_set_auth_mode,
                args=("login",),
            )


def _render_auth_section() -> None:
    with st.container(key="fb_auth_panel"):
        st.markdown(
            f"""
            <h2 id="login-register" class="fb-section fb-auth-title">{t('Login or Register')}</h2>
            <p class="fb-auth-sub">{t('Access your FoodBridge account')}</p>
            """,
            unsafe_allow_html=True,
        )
        # Apply a pending mode request from a hero/CTA button click.
        pending = st.session_state.pop("fb_pending_auth_mode", None)
        if pending and pending in AUTH_MODE_LABELS:
            # Clear widget state so the new value takes effect.
            st.session_state.pop("auth_mode", None)
            st.session_state["auth_mode"] = pending
        if st.session_state.get("auth_mode") not in AUTH_MODE_LABELS:
            st.session_state["auth_mode"] = "login"
        mode = st.segmented_control(
            t("Choose an option"),
            options=list(AUTH_MODE_LABELS),
            format_func=lambda code, lang=get_language(): t(
                AUTH_MODE_LABELS[code], lang
            ),
            key="auth_mode",
            required=True,
            width="stretch",
        )
        if mode == "donor":
            _render_donor_registration()
        elif mode == "ngo":
            _render_ngo_registration()
        elif mode == "admin":
            _render_admin_login()
        else:
            _render_login()

    # Scroll the auth section into view after a hero/CTA button click.
    if st.session_state.pop("fb_scroll_to_auth", False):
        st.markdown(
            '<script>document.getElementById("login-register").scrollIntoView({behavior:"smooth"});</script>',
            unsafe_allow_html=True,
        )


def _render_auth_page() -> None:
    with st.container(key="fb_landing"):
        _render_hero()
        _render_impact_stats()
        _render_how_it_works()
        _render_food_safety()
        _render_why_foodbridge()
        _render_final_cta()
        _render_auth_section()


def _render_donor_dashboard(user) -> None:
    profile = user.donor_profile
    st.subheader(profile.organization_name)
    st.success(t("Your donor account is active."))

    create_tab, list_tab, match_tab, map_tab, notifications_tab = st.tabs(
        [t("Create donation"), t("My donations"), t("Recommended NGOs"),
         t("Map"), t("Notifications")],
        on_change="rerun",
        key="donor_tabs",
    )
    if create_tab.open or st.session_state.get("donor_tabs") == t("Create donation"):
        with create_tab:
            _render_create_donation(user)
    if list_tab.open or st.session_state.get("donor_tabs") == t("My donations"):
        with list_tab:
            _render_my_donations(user)
    if match_tab.open or st.session_state.get("donor_tabs") == t("Recommended NGOs"):
        with match_tab:
            _render_donor_matching(user)
    if map_tab.open or st.session_state.get("donor_tabs") == t("Map"):
        with map_tab:
            _render_donor_map(user)
    if notifications_tab.open or st.session_state.get("donor_tabs") == t("Notifications"):
        with notifications_tab:
            _render_notifications(user)


FOOD_SAFETY_NOTICE = (
    "FoodBridge helps coordinate food donations. FoodBridge does not certify "
    "food safety. The donor is responsible for safe storage and handling of "
    "the food. NGOs should check the food before distribution."
)


def _local_naive(value: datetime | None) -> datetime | None:
    """Convert a stored UTC datetime to IST for form inputs."""
    return to_ist_naive(value)


def _format_time(value: datetime | None) -> str:
    return format_ist(value)


def _lang_key(key: str) -> str:
    """Use a fresh widget key per language so formatted labels refresh."""
    language = get_language()
    return key if language == "en" else f"{key}_{language}"


def _datetime_picker_12h(label: str, key: str, value: datetime) -> datetime:
    """Render a 12-hour AM/PM date-time picker.

    The picker shows IST wall-clock time and returns a timezone-aware UTC
    datetime for storage.
    """
    # Ensure value is naive for the picker widgets.
    if value is not None and value.tzinfo is not None:
        value = value.astimezone(IST).replace(tzinfo=None)
    if value is None:
        value = datetime.now(IST).replace(tzinfo=None, microsecond=0)
    # Top-level date selector.
    picked_date = st.date_input(
        label, value=value.date(), key=f"{key}_date"
    )
    col_h, col_m, col_ampm = st.columns(3)
    with col_h:
        hour = st.selectbox(
            t("Hour"),
            options=list(range(1, 13)),
            index=(value.hour % 12) - 1 if value.hour % 12 != 0 else 11,
            key=f"{key}_hour",
        )
    with col_m:
        minute = st.selectbox(
            t("Minute"),
            options=list(range(0, 60)),
            index=value.minute,
            format_func=lambda x: f"{x:02d}",
            key=f"{key}_minute",
        )
    with col_ampm:
        ampm_default = "AM" if value.hour < 12 else "PM"
        ampm = st.selectbox(
            t("AM/PM"),
            options=["AM", "PM"],
            index=0 if ampm_default == "AM" else 1,
            key=f"{key}_ampm",
        )
    # Convert 12-hour to 24-hour.
    hour24 = to_24_hour(hour, ampm)
    # The picker shows IST wall-clock time. Convert to UTC for storage.
    local_dt = datetime.combine(picked_date, time(hour24, minute))
    return to_utc(local_dt)


def _short_food_type(food_type: str | None) -> str:
    value = (food_type or "").strip().lower()
    if value == "vegetarian":
        return t("Veg")
    if value == "non_vegetarian":
        return t("Non-Veg")
    return value.replace("_", " ").title() or "-"


def _format_score(value) -> str:
    if value is None:
        return t("Not available")
    try:
        return f"{float(value):.1f} / 100"
    except (TypeError, ValueError):
        return t("Not available")


def _format_distance(value) -> str:
    if value is None:
        return t("Not available")
    try:
        return f"{float(value):.2f} km"
    except (TypeError, ValueError):
        return t("Not available")


def _format_travel_estimate(minutes) -> str:
    if minutes is None:
        return t("Estimate not available")
    try:
        value = float(minutes)
    except (TypeError, ValueError):
        return t("Estimate not available")
    if value < 1:
        return t(
            "Less than 1 minute (straight-line estimate at 30 km/h; "
            "not road navigation)"
        )
    return t(
        "About {minutes:.0f} minutes (straight-line estimate at 30 km/h; "
        "not road navigation)"
    ).format(minutes=value)


def _format_remaining_portions(value) -> str:
    if value is None:
        return t("Not available")
    try:
        return f"{float(value):.2f} {t('portions')}"
    except (TypeError, ValueError):
        return t("Not available")


def _render_score_reasons(reasons, title: str) -> None:
    st.markdown(f"**{title}**")
    if not reasons:
        st.write(t("Score details are not available."))
        return
    for reason in reasons:
        st.markdown(f"- {reason}")


def _render_ngo_match_card(match, rank: int) -> None:
    score = _format_score(getattr(match, "priority_score", None))
    header = f"#{rank} - {match.organization_name} - {t('Match score')} {score}"
    with st.expander(header, expanded=(rank == 1)):
        parts = [part for part in (match.city, match.state) if part]
        location = ", ".join(parts) if parts else t("Location not provided")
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
    header = f"#{match.donation_id} - {match.food_name} - {t('Match score')} {score}"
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
                t("Quantity to accept"),
                min_value=0.01,
                max_value=max_quantity,
                value=max_quantity,
                step=0.5,
                format="%.2f",
                key=f"match_accept_qty_{match.donation_id}",
            )
            portions = st.number_input(
                t("Estimated portions (optional)"),
                min_value=0.01,
                max_value=9999999.99,
                value=None,
                step=1.0,
                format="%.2f",
                key=f"match_accept_portions_{match.donation_id}",
            )
            submitted = st.form_submit_button(
                t("Accept recommended donation") + f" #{match.donation_id}",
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
                    t("The donation could not be accepted. Please try again.")
                )
            else:
                st.success(t("Donation accepted (allocation #") + str(allocation.id) + ").")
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
            f"{donation.quantity_remaining} "
            f"{t(UNIT_LABELS.get(donation.unit, donation.unit))} {t('remaining')}"
        )
        for donation in open_donations
    }
    selected_id = st.selectbox(
        t("Select your donation"),
        options=list(labels),
        format_func=lambda value: labels[value],
        key=_lang_key("donor_match_donation"),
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
    st.caption(
        t("{count} eligible NGO(s) found, ranked by priority score.").format(
            count=len(matches)
        )
    )
    for rank, match in enumerate(matches, start=1):
        _render_ngo_match_card(match, rank)


def _render_create_donation(user) -> None:
    profile = user.donor_profile
    st.markdown(f"**{t('New donation')}**")
    st.info(t(FOOD_SAFETY_NOTICE))
    st.caption(
        t(
            "Food handling and storage: keep hot food hot and cold food cold. "
            "Store food in clean, covered containers. Refrigerate leftovers quickly. "
            "Enter the real preparation time and a safe last consumption time."
        )
    )

    # Session defaults for pickup coordinates. The Map tab can update these
    # session values through the location picker before this form renders.
    if st.session_state.get("don_pickup_owner") != user.id:
        st.session_state["don_pickup_owner"] = user.id
        st.session_state["don_pickup_latitude"] = float(profile.latitude)
        st.session_state["don_pickup_longitude"] = float(profile.longitude)

    now_local = datetime.now(IST).replace(tzinfo=None, microsecond=0)
    with st.form("create_donation_form"):
        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input(t("Food name"), key="don_food_name")
            category = st.selectbox(
                t("Food category"),
                options=list(CATEGORIES),
                format_func=lambda value, lang=get_language(): t(
                    CATEGORY_LABELS.get(value, value), lang
                ),
                key=_lang_key("don_category"),
            )
            food_type = st.radio(
                t("Food type"),
                options=list(FOOD_TYPES),
                format_func=lambda value, lang=get_language(): t(
                    FOOD_TYPE_LABELS.get(value, value), lang
                ),
                horizontal=True,
                key=_lang_key("don_food_type"),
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
                format_func=lambda value, lang=get_language(): t(
                    UNIT_LABELS.get(value, value), lang
                ),
                key=_lang_key("don_unit"),
            )
            estimated_portions = st.number_input(
                t("Estimated meal portions (optional)"),
                min_value=0.01,
                max_value=9999999.99,
                value=None,
                step=1.0,
                format="%.2f",
                key="don_portions",
                help=t(
                    "Used later to match NGO daily capacity. If empty, the "
                    "quantity value is used."
                ),
            )
        with col2:
            preparation_time = _datetime_picker_12h(
                t("Preparation date and time"),
                "don_prep_time",
                now_local - timedelta(minutes=30),
            )
            last_consumption_time = _datetime_picker_12h(
                t("Last consumption date and time"),
                "don_last_time",
                now_local + timedelta(hours=6),
            )
            image_file = st.file_uploader(
                t("Food image (optional)"),
                type=["jpg", "jpeg", "png", "webp"],
                key="don_image",
                help=t("The image is resized and compressed before it is saved."),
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
            placeholder=t("Example: Keep refrigerated below 5 C in a covered container."),
        )
        handling_instructions = st.text_area(
            t("Handling instructions (optional)"),
            key="don_handling_instructions",
            height=80,
            placeholder=t("Example: Reheat before serving. Contains nuts."),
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
            t(
                "Donation #{donation_id} ({food_name}) posted with status "
                "'{status}'. Open the 'My donations' tab to see it."
            ).format(
                donation_id=donation.id,
                food_name=donation.food_name,
                status=t(STATUS_LABELS.get(donation.status, donation.status)),
            )
        )


def _render_donation_details(donation: Donation) -> None:
    st.write(
        f"**{t('Status')}:** {t(STATUS_LABELS.get(donation.status, donation.status))}"
    )
    st.write(
        f"**{t('Quantity')}:** {donation.quantity_remaining} {t('remaining of')} "
        f"{donation.quantity_total} {t(UNIT_LABELS.get(donation.unit, donation.unit))}"
    )
    st.write(
        f"**{t('Category')}:** {t(CATEGORY_LABELS.get(donation.category, donation.category))} | "
        f"**{t('Food type')}:** {t(FOOD_TYPE_LABELS.get(donation.food_type, donation.food_type))}"
    )
    if donation.description:
        st.write(f"**{t('Description')}:** {donation.description}")
    st.write(f"**{t('Prepared')}:** {_format_time(donation.preparation_time)}")
    st.write(
        f"**{t('Last consumption')}:** {_format_time(donation.last_consumption_time)}"
    )
    st.write(
        f"**{t('Pickup address')}:** {donation.pickup_address} "
        f"({t('coordinates')}: {donation.pickup_latitude:.4f}, {donation.pickup_longitude:.4f})"
    )
    contact = donation.contact_name or "-"
    if donation.contact_phone:
        contact = f"{contact}, {donation.contact_phone}"
    st.write(f"**{t('Contact')}:** {contact}")
    st.write(f"**{t('Storage instructions')}:** {donation.storage_instructions}")
    st.write(f"**{t('Handling instructions')}:** {donation.handling_instructions}")
    if donation.status == "cancelled" and donation.cancellation_reason:
        st.write(f"**{t('Cancellation reason')}:** {donation.cancellation_reason}")
    if donation.image_data:
        st.image(donation.image_data, caption=t("Donation image"), width=320)


def _render_edit_donation_form(donation: Donation, donor_id: int) -> None:
    key = donation.id
    has_image = donation.image_data is not None
    with st.form(f"edit_donation_form_{key}"):
        st.markdown(f"**{t('Edit donation')}**")
        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input(
                t("Food name"), value=donation.food_name, key=f"edit_{key}_food_name"
            )
            category = st.selectbox(
                t("Food category"),
                options=list(CATEGORIES),
                index=list(CATEGORIES).index(donation.category),
                format_func=lambda value, lang=get_language(): t(
                    CATEGORY_LABELS.get(value, value), lang
                ),
                key=_lang_key(f"edit_{key}_category"),
            )
            food_type = st.radio(
                t("Food type"),
                options=list(FOOD_TYPES),
                index=list(FOOD_TYPES).index(donation.food_type),
                format_func=lambda value, lang=get_language(): t(
                    FOOD_TYPE_LABELS.get(value, value), lang
                ),
                horizontal=True,
                key=_lang_key(f"edit_{key}_food_type"),
            )
            quantity = st.number_input(
                t("Quantity"),
                min_value=0.01,
                max_value=9999999.99,
                value=float(donation.quantity_total),
                step=0.5,
                format="%.2f",
                key=f"edit_{key}_quantity",
            )
            unit = st.selectbox(
                t("Unit"),
                options=list(UNITS),
                index=list(UNITS).index(donation.unit),
                format_func=lambda value, lang=get_language(): t(
                    UNIT_LABELS.get(value, value), lang
                ),
                key=_lang_key(f"edit_{key}_unit"),
            )
            estimated_portions = st.number_input(
                t("Estimated meal portions (optional)"),
                min_value=0.01,
                max_value=9999999.99,
                value=None
                if donation.unit == "portions"
                else float(donation.portions_total),
                step=1.0,
                format="%.2f",
                key=f"edit_{key}_portions",
                help=t("Ignored when the unit is portions. Empty means use the quantity."),
            )
        with col2:
            preparation_time = _datetime_picker_12h(
                t("Preparation date and time"),
                f"edit_{key}_prep_time",
                _local_naive(donation.preparation_time),
            )
            last_consumption_time = _datetime_picker_12h(
                t("Last consumption date and time"),
                f"edit_{key}_last_time",
                _local_naive(donation.last_consumption_time),
            )
            new_image = st.file_uploader(
                t("Replace image (optional)"),
                type=["jpg", "jpeg", "png", "webp"],
                key=f"edit_{key}_image",
            )
            remove_image = False
            if has_image:
                remove_image = st.checkbox(
                    t("Remove current image"), key=f"edit_{key}_remove_image"
                )
            description = st.text_area(
                t("Description (optional)"),
                value=donation.description or "",
                key=f"edit_{key}_description",
                height=80,
            )

        col1, col2 = st.columns(2)
        with col1:
            pickup_address = st.text_area(
                t("Pickup address"),
                value=donation.pickup_address,
                key=f"edit_{key}_pickup_address",
                height=80,
            )
            contact_name = st.text_input(
                t("Contact name"),
                value=donation.contact_name or "",
                key=f"edit_{key}_contact_name",
            )
        with col2:
            pickup_latitude = st.number_input(
                t("Pickup latitude"),
                min_value=-90.0,
                max_value=90.0,
                value=float(donation.pickup_latitude),
                step=0.0001,
                format="%.6f",
                key=f"edit_{key}_pickup_latitude",
            )
            pickup_longitude = st.number_input(
                t("Pickup longitude"),
                min_value=-180.0,
                max_value=180.0,
                value=float(donation.pickup_longitude),
                step=0.0001,
                format="%.6f",
                key=f"edit_{key}_pickup_longitude",
            )
            contact_phone = st.text_input(
                t("Contact phone (optional)"),
                value=donation.contact_phone or "",
                key=f"edit_{key}_contact_phone",
            )

        storage_instructions = st.text_area(
            t("Storage instructions"),
            value=donation.storage_instructions,
            key=f"edit_{key}_storage_instructions",
            height=80,
        )
        handling_value = (
            "" if donation.handling_instructions == "No special handling instructions provided by the donor." else donation.handling_instructions
        )
        handling_instructions = st.text_area(
            t("Handling instructions (optional)"),
            value=handling_value,
            key=f"edit_{key}_handling_instructions",
            height=80,
        )

        saved = st.form_submit_button(
            t("Save changes"), type="primary", width="stretch"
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
        st.error(t("The changes could not be saved. Please try again."))
    else:
        st.success(t("Donation updated."))
        st.rerun()


def _render_cancel_donation_form(donation: Donation, donor_id: int) -> None:
    key = donation.id
    with st.form(f"cancel_donation_form_{key}"):
        reason = st.text_input(
            t("Cancellation reason"),
            key=f"cancel_{key}_reason",
            placeholder=t("Example: Food was kept for another use."),
        )
        cancelled = st.form_submit_button(t("Cancel donation"))

    if not cancelled:
        return

    try:
        cancel_donation(donation.id, donor_id, reason)
    except DonationError as exc:
        st.error(str(exc))
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error(t("The donation could not be cancelled. Please try again."))
    else:
        st.success(t("Donation cancelled."))
        st.rerun()


def _render_my_donations(user) -> None:
    st.markdown(f"**{t('My donations')}**")
    st.info(t(FOOD_SAFETY_NOTICE))

    col1, col2 = st.columns(2)
    with col1:
        category_filter = st.selectbox(
            t("Filter by category"),
            options=["All"] + list(CATEGORIES),
            format_func=lambda value, lang=get_language(): t("All categories", lang)
            if value == "All"
            else t(CATEGORY_LABELS.get(value, value), lang),
            key=_lang_key("don_filter_category"),
        )
    with col2:
        status_filter = st.selectbox(
            t("Filter by status"),
            options=["All"] + list(DONATION_STATUSES),
            format_func=lambda value, lang=get_language(): t("All statuses", lang)
            if value == "All"
            else t(STATUS_LABELS.get(value, value), lang),
            key=_lang_key("don_filter_status"),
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

    st.caption(t("{count} donation(s) found.").format(count=len(donations)))
    for donation in donations:
        status_text = t(STATUS_LABELS.get(donation.status, donation.status))
        header = f"#{donation.id} - {donation.food_name} - {status_text}"
        with st.expander(header, expanded=False):
            _render_donation_details(donation)
            editable = can_edit_donation(donation)
            cancellable = can_cancel_donation(donation)
            if donation.status in ("fully_allocated", "distributed", "expired", "cancelled"):
                st.info(
                    t(
                        "This donation is {status}. It can no longer be edited "
                        "or cancelled."
                    ).format(status=status_text.lower())
                )
            elif editable and not cancellable:
                st.info(
                    t(
                        "Pickup is already scheduled or completed for part of "
                        "this donation, so it cannot be cancelled."
                    )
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
        previous = (
            t(STATUS_LABELS.get(entry.previous_status, entry.previous_status))
            if entry.previous_status
            else t("New")
        )
        new = t(STATUS_LABELS.get(entry.new_status, entry.new_status))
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
        profile_tab, notifications_tab = st.tabs(
            [t("Profile"), t("Notifications")],
            on_change="rerun",
            key="ngo_pending_tabs",
        )
        if profile_tab.open or st.session_state.get("ngo_pending_tabs") == t("Profile"):
            with profile_tab:
                _render_ngo_profile(user)
        if notifications_tab.open or st.session_state.get("ngo_pending_tabs") == t("Notifications"):
            with notifications_tab:
                _render_notifications(user)
        return

    tabs = st.tabs(
        [t("Dashboard"), t("Available donations"), t("My allocations"),
         t("Map"), t("Profile"), t("Notifications")],
        on_change="rerun",
        key="ngo_verified_tabs",
    )
    if tabs[0].open or st.session_state.get("ngo_verified_tabs") == t("Dashboard"):
        with tabs[0]:
            _render_ngo_dashboard_overview(user)
    if tabs[1].open or st.session_state.get("ngo_verified_tabs") == t("Available donations"):
        with tabs[1]:
            _render_ngo_available_donations_fragment(user)
    if tabs[2].open or st.session_state.get("ngo_verified_tabs") == t("My allocations"):
        with tabs[2]:
            _render_ngo_allocations(user)
    if tabs[3].open or st.session_state.get("ngo_verified_tabs") == t("Map"):
        with tabs[3]:
            _render_ngo_map(user)
    if tabs[4].open or st.session_state.get("ngo_verified_tabs") == t("Profile"):
        with tabs[4]:
            _render_ngo_profile(user)
    if tabs[5].open or st.session_state.get("ngo_verified_tabs") == t("Notifications"):
        with tabs[5]:
            _render_notifications(user)


def _render_ngo_dashboard_overview(user) -> None:
    try:
        stats = get_ngo_dashboard_stats(user.id)
    except (AdminError, AllocationError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error(t("Could not load dashboard statistics."))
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
    st.write(f"{t('Daily capacity')}: {stats['daily_capacity']:.0f} {t('portions')}")
    st.write(f"{t('Open capacity')}: {stats['open_capacity']:.0f} {t('portions')}")
    accepting_text = t("Yes") if stats["is_accepting"] else t("No")
    st.write(f"{t('Accepting donations')}: {accepting_text}")


@st.fragment(run_every=30)
def _render_ngo_available_donations_fragment(user) -> None:
    st.markdown(f"**{t('Available donations')}**")
    st.info(t(FOOD_SAFETY_NOTICE))

    col1, col2, col3 = st.columns(3)
    with col1:
        category_filter = st.selectbox(
            t("Filter by category"),
            options=["All"] + list(CATEGORIES),
            format_func=lambda v, lang=get_language(): t("All categories", lang)
            if v == "All"
            else t(CATEGORY_LABELS.get(v, v), lang),
            key=_lang_key("ngo_filter_category"),
        )
    with col2:
        food_type_filter = st.selectbox(
            t("Filter by food type"),
            options=["All", "vegetarian", "non_vegetarian"],
            format_func=lambda v, lang=get_language(): t("All types", lang)
            if v == "All"
            else t(FOOD_TYPE_LABELS.get(v, v), lang),
            key=_lang_key("ngo_filter_food_type"),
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
        t(
            "Ranked by priority score: 40% distance, 40% urgency and 20% capacity. "
            "Travel time is a straight-line estimate only, not road navigation. "
            "Matching is a recommendation only; accepting still uses the normal "
            "allocation rules."
        )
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
            t("{count} recommended donation(s), highest priority first.").format(
                count=len(recommendations)
            )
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
        st.error(t("Could not load donations."))
        return

    if not donations:
        st.info(t("No available donations match your filters."))
        return

    st.caption(t("{count} donation(s) found.").format(count=len(donations)))
    for donation in donations:
        unit_label = t(UNIT_LABELS.get(donation.unit, donation.unit))
        header = (
            f"#{donation.id} - {donation.food_name} - "
            f"{donation.quantity_remaining} {unit_label} {t('remaining')}"
        )
        with st.expander(header, expanded=False):
            st.write(f"**{t('Category')}:** {t(CATEGORY_LABELS.get(donation.category, donation.category))}")
            st.write(f"**{t('Food type')}:** {t(FOOD_TYPE_LABELS.get(donation.food_type, donation.food_type))}")
            st.write(
                f"**{t('Quantity remaining')}:** {donation.quantity_remaining} "
                f"{t('remaining of')} {donation.quantity_total} {unit_label}"
            )
            st.write(f"**{t('Prepared')}:** {_format_time(donation.preparation_time)}")
            st.write(f"**{t('Last consumption')}:** {_format_time(donation.last_consumption_time)}")
            st.write(f"**{t('Pickup address')}:** {donation.pickup_address}")
            st.write(f"**{t('Coordinates')}:** {donation.pickup_latitude:.4f}, {donation.pickup_longitude:.4f}")
            st.write(f"**{t('Storage instructions')}:** {donation.storage_instructions}")
            if donation.handling_instructions and donation.handling_instructions != "No special handling instructions provided by the donor.":
                st.write(f"**{t('Handling instructions')}:** {donation.handling_instructions}")
            if donation.image_data:
                st.image(donation.image_data, caption=t("Donation image"), width=240)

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
                    st.error(t("The donation could not be accepted. Please try again."))
                else:
                    st.success(t("Donation accepted (allocation #") + str(allocation.id) + ").")
                    st.rerun()


def _render_ngo_allocations(user) -> None:
    st.markdown(f"**{t('My allocations')}**")

    status_filter = st.selectbox(
        t("Filter by status"),
        options=["All", "accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"],
        format_func=lambda v, lang=get_language(): t("All statuses", lang)
        if v == "All"
        else t(ALLOCATION_STATUS_LABELS.get(v, v.replace("_", " ").title()), lang),
        key=_lang_key("ngo_alloc_status_filter"),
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
        status_text = t(
            ALLOCATION_STATUS_LABELS.get(alloc.status, alloc.status.replace("_", " ").title())
        )
        header = (
            f"{t('Allocation')} #{alloc.id} - {t('Donation')} #{alloc.donation_id} - "
            f"{status_text}"
        )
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
                    scheduled = _datetime_picker_12h(
                        t("Pickup date and time"),
                        f"schedule_time_{alloc.id}",
                        datetime.now(IST).replace(tzinfo=None, microsecond=0) + timedelta(hours=2),
                    )
                    submit = st.form_submit_button(t("Schedule pickup"))
                if submit:
                    try:
                        schedule_pickup(alloc.id, user.id, scheduled)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not schedule pickup."))
                    else:
                        st.success(t("Pickup scheduled."))
                        st.rerun()

                with st.form(f"cancel_alloc_form_{alloc.id}"):
                    reason = st.text_input(
                        t("Cancellation reason"), key=f"cancel_alloc_reason_{alloc.id}"
                    )
                    cancel = st.form_submit_button(t("Cancel allocation"))
                if cancel:
                    try:
                        cancel_allocation(alloc.id, user.id, reason)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not cancel allocation."))
                    else:
                        st.success(t("Allocation cancelled."))
                        st.rerun()

            elif alloc.status == "pickup_scheduled":
                with st.form(f"collect_form_{alloc.id}"):
                    collected_qty = st.number_input(
                        t("Actual collected quantity (optional)"),
                        min_value=0.01,
                        max_value=float(alloc.quantity),
                        value=float(alloc.quantity),
                        step=0.5,
                        format="%.2f",
                        key=f"collected_qty_{alloc.id}",
                    )
                    collect = st.form_submit_button(t("Mark as collected"))
                if collect:
                    try:
                        mark_collected(alloc.id, user.id, collected_qty)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not mark as collected."))
                    else:
                        st.success(t("Marked as collected."))
                        st.rerun()

                with st.form(f"cancel_alloc_form2_{alloc.id}"):
                    reason = st.text_input(
                        t("Cancellation reason"), key=f"cancel_alloc_reason2_{alloc.id}"
                    )
                    cancel = st.form_submit_button(t("Cancel allocation"))
                if cancel:
                    try:
                        cancel_allocation(alloc.id, user.id, reason)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not cancel allocation."))
                    else:
                        st.success(t("Allocation cancelled."))
                        st.rerun()

            elif alloc.status == "collected":
                if st.button(t("Mark as distributed"), key=f"dist_btn_{alloc.id}"):
                    try:
                        mark_distributed(alloc.id, user.id)
                    except (AllocationError, AllocationPermissionError, AllocationStateError, AllocationValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not mark as distributed."))
                    else:
                        st.success(t("Marked as distributed."))
                        st.rerun()


def _render_ngo_profile(user) -> None:
    profile = user.ngo_profile
    st.markdown(f"**{t('NGO profile')}**")
    st.write(f"**{t('Organization name')}:** {profile.organization_name}")
    st.write(f"**{t('Registration number')}:** {profile.registration_number}")
    st.write(f"**{t('Contact person')}:** {profile.contact_person or '-'}")
    st.write(f"**{t('Address')}:** {profile.address}")
    st.write(f"**{t('City')}:** {profile.city}")
    st.write(f"**{t('State')}:** {profile.state or '-'}")
    st.write(f"**{t('Pincode')}:** {profile.pincode or '-'}")
    st.write(f"**{t('Latitude')}:** {profile.latitude}")
    st.write(f"**{t('Longitude')}:** {profile.longitude}")
    st.write(f"**{t('Service area')}:** {profile.service_area_km} km")
    st.write(f"**{t('Daily capacity')}:** {profile.daily_capacity_portions} {t('portions')}")
    st.write(
        f"**{t('Accepting donations')}:** {t('Yes') if profile.is_accepting else t('No')}"
    )
    st.write(
        f"**{t('Verification status')}:** "
        f"{t(VERIFICATION_STATUS_LABELS.get(profile.verification_status, profile.verification_status))}"
    )
    if profile.verification_notes:
        st.write(f"**{t('Verification notes')}:** {profile.verification_notes}")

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

    tabs = st.tabs(
        [t("Overview"), t("NGO verification"), t("Users"),
         t("Administrators"), t("Donations"), t("Allocations"),
         t("Matching"), t("Map"), t("Notifications")],
        on_change="rerun",
        key="admin_tabs",
    )
    if tabs[0].open or st.session_state.get("admin_tabs") == t("Overview"):
        with tabs[0]:
            _render_admin_overview(user)
    if tabs[1].open or st.session_state.get("admin_tabs") == t("NGO verification"):
        with tabs[1]:
            _render_admin_ngo_verification(user)
    if tabs[2].open or st.session_state.get("admin_tabs") == t("Users"):
        with tabs[2]:
            _render_admin_users(user)
    if tabs[3].open or st.session_state.get("admin_tabs") == t("Administrators"):
        with tabs[3]:
            _render_admin_administrators(user)
    if tabs[4].open or st.session_state.get("admin_tabs") == t("Donations"):
        with tabs[4]:
            _render_admin_donations(user)
    if tabs[5].open or st.session_state.get("admin_tabs") == t("Allocations"):
        with tabs[5]:
            _render_admin_allocations(user)
    if tabs[6].open or st.session_state.get("admin_tabs") == t("Matching"):
        with tabs[6]:
            _render_admin_matching(user)
    if tabs[7].open or st.session_state.get("admin_tabs") == t("Map"):
        with tabs[7]:
            _render_admin_map(user)
    if tabs[8].open or st.session_state.get("admin_tabs") == t("Notifications"):
        with tabs[8]:
            _render_notifications(user)


def _render_admin_overview(user) -> None:
    try:
        stats = get_admin_dashboard_stats(user.id)
    except Exception:
        st.error(t("Could not load dashboard statistics."))
        return

    st.markdown(f"**{t('User statistics')}**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(t("Total users"), stats["total_users"])
    with col2:
        st.metric(t("Donors"), stats["total_donors"])
    with col3:
        st.metric(t("NGOs"), stats["total_ngos"])
    with col4:
        st.metric(t("Admins"), stats["total_admins"])

    st.divider()
    st.markdown(f"**{t('NGO verification')}**")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(t("Pending"), stats["pending_verifications"])
    with col2:
        st.metric(t("Verified"), stats["verified_ngos"])
    with col3:
        st.metric(t("Rejected"), stats["rejected_ngos"])

    st.divider()
    st.markdown(f"**{t('Donation statistics')}**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(t("Total donations"), stats["total_donations"])
    with col2:
        st.metric(t("Available"), stats["available_donations"])
    with col3:
        st.metric(t("Partially allocated"), stats["partially_allocated_donations"])
    with col4:
        st.metric(t("Fully allocated"), stats["fully_allocated_donations"])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(t("Distributed"), stats["distributed_donations"])
    with col2:
        st.metric(t("Expired"), stats["expired_donations"])
    with col3:
        st.metric(t("Cancelled"), stats["cancelled_donations"])

    st.divider()
    st.markdown(f"**{t('Allocation statistics')}**")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(t("Total allocations"), stats["total_allocations"])
    with col2:
        st.metric(t("Accepted"), stats["accepted_allocations"])
    with col3:
        st.metric(t("Pickup scheduled"), stats["pickup_scheduled_allocations"])
    with col4:
        st.metric(t("Collected"), stats["collected_allocations"])

    col1, col2 = st.columns(2)
    with col1:
        st.metric(t("Distributed allocations"), stats["distributed_allocations"])
    with col2:
        st.metric(t("Collected quantity"), f"{stats['collected_quantity']:.2f}")

    st.divider()
    st.markdown(f"**{t('Charts')}**")
    try:
        import plotly.express as px
        import pandas as pd

        donation_data = pd.DataFrame({
            t("Status"): [
                t(label)
                for label in (
                    "Available", "Partial", "Full", "Distributed", "Expired", "Cancelled"
                )
            ],
            t("Count"): [
                stats["available_donations"],
                stats["partially_allocated_donations"],
                stats["fully_allocated_donations"],
                stats["distributed_donations"],
                stats["expired_donations"],
                stats["cancelled_donations"],
            ],
        })
        fig = px.pie(
            donation_data,
            values=t("Count"),
            names=t("Status"),
            title=t("Donation Status Distribution"),
        )
        st.plotly_chart(fig, width="stretch")

        ngo_data = pd.DataFrame({
            t("Status"): [t("Pending"), t("Verified"), t("Rejected")],
            t("Count"): [
                stats["pending_verifications"],
                stats["verified_ngos"],
                stats["rejected_ngos"],
            ],
        })
        fig2 = px.bar(
            ngo_data,
            x=t("Status"),
            y=t("Count"),
            title=t("NGO Verification Status"),
        )
        st.plotly_chart(fig2, width="stretch")
    except Exception:
        st.warning(t("Charts could not be rendered."))


def _render_admin_ngo_verification(user) -> None:
    st.markdown(f"**{t('Pending NGO applications')}**")
    try:
        pending = list_pending_ngos(user.id)
    except Exception:
        st.error(t("Could not load pending NGOs."))
        return

    if not pending:
        st.info(t("No pending NGO applications."))
    else:
        for u, profile in pending:
            with st.expander(f"{profile.organization_name} ({u.email})", expanded=False):
                st.write(f"**{t('Full name')}:** {u.full_name}")
                st.write(f"**{t('Email')}:** {u.email}")
                st.write(f"**{t('Phone')}:** {u.phone or '-'}")
                st.write(f"**{t('Organization')}:** {profile.organization_name}")
                st.write(f"**{t('Registration number')}:** {profile.registration_number}")
                st.write(f"**{t('Contact person')}:** {profile.contact_person or '-'}")
                st.write(f"**{t('Address')}:** {profile.address}")
                st.write(f"**{t('City')}:** {profile.city}")
                st.write(f"**{t('State')}:** {profile.state or '-'}")
                st.write(f"**{t('Pincode')}:** {profile.pincode or '-'}")
                st.write(f"**{t('Latitude')}:** {profile.latitude}")
                st.write(f"**{t('Longitude')}:** {profile.longitude}")
                st.write(f"**{t('Service area')}:** {profile.service_area_km} km")
                st.write(
                    f"**{t('Daily capacity')}:** {profile.daily_capacity_portions} {t('portions')}"
                )
                st.write(f"**{t('Verification details')}:** {profile.verification_details or '-'}")

                col1, col2 = st.columns(2)
                with col1:
                    with st.form(f"approve_form_{u.id}"):
                        approve = st.form_submit_button(t("Approve"), type="primary")
                    if approve:
                        try:
                            approve_ngo(user.id, u.id)
                        except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error(t("Could not approve NGO."))
                        else:
                            st.success(t("NGO approved."))
                            st.rerun()
                with col2:
                    with st.form(f"reject_form_{u.id}"):
                        reason = st.text_input(
                            t("Rejection reason"), key=f"reject_reason_{u.id}"
                        )
                        reject = st.form_submit_button(t("Reject"))
                    if reject:
                        try:
                            reject_ngo(user.id, u.id, reason)
                        except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error(t("Could not reject NGO."))
                        else:
                            st.success(t("NGO rejected."))
                            st.rerun()

    st.divider()
    st.markdown(f"**{t('Verified NGOs')}**")
    try:
        verified = list_ngos_by_status(user.id, "verified")
    except Exception:
        st.error(t("Could not load verified NGOs."))
        return
    if not verified:
        st.info(t("No verified NGOs."))
    else:
        for u, profile in verified:
            st.write(f"- {profile.organization_name} ({u.email})")

    st.divider()
    st.markdown(f"**{t('Rejected NGOs')}**")
    try:
        rejected = list_ngos_by_status(user.id, "rejected")
    except Exception:
        st.error(t("Could not load rejected NGOs."))
        return
    if not rejected:
        st.info(t("No rejected NGOs."))
    else:
        for u, profile in rejected:
            st.write(
                f"- {profile.organization_name} ({u.email}) - "
                f"{profile.verification_notes or t('No reason')}"
            )


def _render_admin_users(user) -> None:
    st.markdown(f"**{t('Registered users')}**")
    role_filter = st.selectbox(
        t("Filter by role"),
        options=["All", "donor", "ngo", "admin"],
        format_func=lambda v, lang=get_language(): t("All", lang)
        if v == "All"
        else t(role_label(v), lang),
        key=_lang_key("admin_user_role_filter"),
    )
    active_filter = st.selectbox(
        t("Filter by status"),
        options=["All", "Active", "Inactive"],
        format_func=lambda v, lang=get_language(): t("All statuses", lang)
        if v == "All"
        else t(v, lang),
        key=_lang_key("admin_user_active_filter"),
    )

    try:
        users = list_all_users(
            user.id,
            role=None if role_filter == "All" else role_filter,
            is_active=None if active_filter == "All" else (active_filter == "Active"),
        )
    except Exception:
        st.error(t("Could not load users."))
        return

    if not users:
        st.info(t("No users found."))
        return

    st.caption(t("{count} user(s) found.").format(count=len(users)))
    for u in users:
        status_text = t("Active") if u.is_active else t("Inactive")
        header = (
            f"#{u.id} - {u.full_name} ({u.email}) - {t(role_label(u.role))} - "
            f"{status_text}"
        )
        with st.expander(header, expanded=False):
            st.write(f"**{t('Role')}:** {t(role_label(u.role))}")
            st.write(f"**{t('Email')}:** {u.email}")
            st.write(f"**{t('Full name')}:** {u.full_name}")
            st.write(f"**{t('Phone')}:** {u.phone or '-'}")
            st.write(f"**{t('Active')}:** {t('Yes') if u.is_active else t('No')}")
            st.write(f"**{t('Created')}:** {_format_time(u.created_at)}")
            st.write(f"**{t('Last login')}:** {_format_time(u.last_login_at)}")

            if u.role != "admin" and u.id != user.id:
                if st.button(
                    t("Deactivate") if u.is_active else t("Activate"),
                    key=f"toggle_user_{u.id}",
                ):
                    try:
                        toggle_user_active(user.id, u.id)
                    except (AdminError, AdminPermissionError, AdminValidationError) as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error(t("Could not update user status."))
                    else:
                        st.success(t("User status updated."))
                        st.rerun()


def _render_admin_administrators(user) -> None:
    st.markdown(f"**{t('Create a new administrator')}**")
    st.info(
        t(
            "Only a signed-in administrator can create another administrator "
            "account. Public admin registration is not allowed."
        )
    )
    with st.form("create_admin_form"):
        st.markdown(f"**{t('Account')}**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input(t("Full name"), key="new_admin_full_name")
            email = st.text_input(t("Email"), key="new_admin_email")
        with col2:
            phone = st.text_input(t("Phone (optional)"), key="new_admin_phone")
            password = st.text_input(
                t("Password"),
                type="password",
                key="new_admin_password",
                help=t(PASSWORD_HELP),
            )
            confirm = st.text_input(
                t("Confirm password"),
                type="password",
                key="new_admin_confirm",
            )
        submitted = st.form_submit_button(
            t("Create administrator account"), type="primary", width="stretch"
        )

    if not submitted:
        return

    if password != confirm:
        st.error(t("Passwords do not match."))
        return

    try:
        new_admin = create_admin_account(
            user.id,
            email=email,
            password=password,
            full_name=full_name,
            phone=phone,
        )
    except (AdminError, AuthError) as exc:
        st.error(str(exc))
    except MissingSettingError:
        _show_config_error()
    except SQLAlchemyError as exc:
        _handle_db_error(exc)
    except Exception:
        st.error(t("The administrator account could not be created. Please try again."))
    else:
        st.success(
            tf("Administrator account created for {email}.", email=new_admin.email)
        )


def _render_admin_donations(user) -> None:
    st.markdown(f"**{t('All donations')}**")
    status_filter = st.selectbox(
        t("Filter by status"),
        options=["All"] + list(DONATION_STATUSES),
        format_func=lambda v, lang=get_language(): t("All statuses", lang)
        if v == "All"
        else t(STATUS_LABELS.get(v, v), lang),
        key=_lang_key("admin_donation_status_filter"),
    )
    category_filter = st.selectbox(
        t("Filter by category"),
        options=["All"] + list(CATEGORIES),
        format_func=lambda v, lang=get_language(): t("All categories", lang)
        if v == "All"
        else t(CATEGORY_LABELS.get(v, v), lang),
        key=_lang_key("admin_donation_category_filter"),
    )

    try:
        donations = list_all_donations(
            user.id,
            status=None if status_filter == "All" else status_filter,
            category=None if category_filter == "All" else category_filter,
        )
    except Exception:
        st.error(t("Could not load donations."))
        return

    if not donations:
        st.info(t("No donations found."))
        return

    st.caption(t("{count} donation(s) found.").format(count=len(donations)))
    for d in donations:
        status_text = t(STATUS_LABELS.get(d.status, d.status))
        header = (
            f"#{d.id} - {d.food_name} - {status_text} - {t('Donor')} #{d.donor_id}"
        )
        with st.expander(header, expanded=False):
            st.write(f"**{t('Status')}:** {status_text}")
            st.write(f"**{t('Category')}:** {t(CATEGORY_LABELS.get(d.category, d.category))}")
            st.write(f"**{t('Food type')}:** {t(FOOD_TYPE_LABELS.get(d.food_type, d.food_type))}")
            st.write(
                f"**{t('Quantity')}:** {d.quantity_remaining} {t('remaining of')} "
                f"{d.quantity_total} {t(UNIT_LABELS.get(d.unit, d.unit))}"
            )
            st.write(f"**{t('Prepared')}:** {_format_time(d.preparation_time)}")
            st.write(f"**{t('Last consumption')}:** {_format_time(d.last_consumption_time)}")
            st.write(f"**{t('Pickup address')}:** {d.pickup_address}")
            st.write(f"**{t('Created')}:** {_format_time(d.created_at)}")


def _render_admin_allocations(user) -> None:
    st.markdown(f"**{t('All allocations')}**")
    status_filter = st.selectbox(
        t("Filter by status"),
        options=["All", "accepted", "pickup_scheduled", "collected", "distributed", "cancelled", "expired"],
        format_func=lambda v, lang=get_language(): t("All statuses", lang)
        if v == "All"
        else t(ALLOCATION_STATUS_LABELS.get(v, v.replace("_", " ").title()), lang),
        key=_lang_key("admin_alloc_status_filter"),
    )

    try:
        allocations = list_all_allocations(
            user.id,
            status=None if status_filter == "All" else status_filter,
        )
    except Exception:
        st.error(t("Could not load allocations."))
        return

    if not allocations:
        st.info(t("No allocations found."))
        return

    st.caption(t("{count} allocation(s) found.").format(count=len(allocations)))
    for a in allocations:
        status_text = t(
            ALLOCATION_STATUS_LABELS.get(a.status, a.status.replace("_", " ").title())
        )
        header = (
            f"{t('Allocation')} #{a.id} - {t('Donation')} #{a.donation_id} - "
            f"{t('NGO')} #{a.ngo_id} - {status_text}"
        )
        with st.expander(header, expanded=False):
            st.write(f"**{t('Quantity')}:** {a.quantity}")
            st.write(f"**{t('Portions')}:** {a.portions}")
            st.write(f"**{t('Status')}:** {status_text}")
            st.write(f"**{t('Accepted at')}:** {_format_time(a.accepted_at)}")
            if a.pickup_scheduled_at:
                st.write(f"**{t('Pickup scheduled')}:** {_format_time(a.pickup_scheduled_at)}")
            if a.pickup_completed_at:
                st.write(f"**{t('Collected at')}:** {_format_time(a.pickup_completed_at)}")
            if a.distributed_at:
                st.write(f"**{t('Distributed at')}:** {_format_time(a.distributed_at)}")
            if a.cancellation_reason:
                st.write(f"**{t('Cancellation reason')}:** {a.cancellation_reason}")


def _render_admin_matching(user) -> None:
    st.markdown(f"**{t('Donation matching')}**")
    st.info(
        t(
            "Matching is a recommendation only. It does not create an allocation. "
            "Only active, verified and eligible NGOs are shown."
        )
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
        st.info(t("No open donations are available for matching right now."))
        return

    labels = {
        donation.donation_id: (
            f"#{donation.donation_id} - {donation.food_name} - "
            f"{donation.quantity_remaining} {t(UNIT_LABELS.get(donation.unit, donation.unit))} - "
            f"{t(STATUS_LABELS.get(donation.status, donation.status))}"
        )
        for donation in donations
    }
    selected_id = st.selectbox(
        t("Select a donation"),
        options=list(labels),
        format_func=lambda value: labels[value],
        key=_lang_key("admin_match_donation"),
    )
    selected = next(
        (donation for donation in donations if donation.donation_id == selected_id),
        None,
    )
    if selected is None:
        st.info(t("Select a donation to inspect matching NGOs."))
        return

    st.markdown(f"**{t('Donation details')}**")
    st.write(f"**{t('Donation')}:** #{selected.donation_id} - {selected.food_name}")
    st.write(
        f"**{t('Status')}:** {t(STATUS_LABELS.get(selected.status, selected.status))}"
    )
    st.write(
        f"**{t('Category')}:** {t(CATEGORY_LABELS.get(selected.category, selected.category))} | "
        f"**{t('Food type')}:** {_short_food_type(selected.food_type)}"
    )
    unit_label = t(UNIT_LABELS.get(selected.unit, selected.unit))
    st.write(
        f"**{t('Quantity')}:** {selected.quantity_remaining} {t('remaining of')} "
        f"{selected.quantity_total} {unit_label}"
    )
    st.write(f"**{t('Listed portions')}:** {selected.portions_total} {t('portions')}")
    st.write(
        f"**{t('Last consumption')}:** {_format_time(selected.last_consumption_time)}"
    )
    st.write(f"**{t('Pickup address')}:** {selected.pickup_address}")

    if not st.button(t("Show matching NGOs"), key="admin_match_find"):
        st.caption(
            t("Click 'Show matching NGOs' to see ranked eligible NGOs for this donation.")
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
    st.markdown(f"**{t('Ranked eligible NGOs')}**")
    if not matches:
        st.info(t("No eligible NGOs match this donation right now."))
        return
    st.caption(
        t("{count} eligible NGO(s) found, ranked by priority score.").format(
            count=len(matches)
        )
    )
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
        st.error(t("Notifications could not be loaded. Please try again."))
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
                st.error(t("Notifications could not be updated. Please try again."))
            else:
                st.success(
                    t("{count} notification(s) marked as read.").format(count=updated)
                )
                st.rerun()

    if not notifications:
        st.info(t("You have no notifications yet."))
        return

    st.caption(
        t("{count} notification(s), newest first.").format(count=len(notifications))
    )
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
                    st.caption(
                        t("Read at {time}").format(
                            time=_format_time(notification.read_at)
                        )
                    )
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
                            t("The notification could not be updated. Please try again.")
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
        st.error(t("Could not load map data."))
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
        st.error(t("Could not load map data."))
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
            t("Only within my service area"), value=True, key="ngo_map_within_area"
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
        st.error(t("Could not load map data."))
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


NAV_ITEMS = (
    ("home", "🏠", "Home", True),
    ("how-it-works", "🧭", "How It Works", True),
    ("impact", "📊", "Our Impact", True),
    ("food-safety", "🛡️", "Food Safety", True),
    ("for-donors", "🍽️", "For Donors", True),
    ("for-ngos", "🤲", "For NGOs", True),
    ("login-register", "🔐", "Login / Register", False),
)


def _render_nav_drawer(user=None) -> None:
    """Render the sliding navigation drawer and its close button."""
    links = []
    if user is None:
        for target, icon, label, _is_section in NAV_ITEMS:
            css_class = "fb-nav-link fb-nav-login" if target == "login-register" else "fb-nav-link"
            if target == "login-register":
                links.append('<div class="fb-nav-sep"></div>')
            links.append(
                f'<a class="{css_class}" href="#{target}" target="_self">'
                f'<span class="fb-nav-icon">{icon}</span><span>{t(label)}</span></a>'
            )
    else:
        # Authenticated user: show role-appropriate navigation.
        role = getattr(user, "role", None)
        links.append(
            f'<a class="fb-nav-link" href="#" target="_self">'
            f'<span class="fb-nav-icon">🏠</span><span>{t("Dashboard / Home")}</span></a>'
        )
        if role == "donor":
            links.append(
                f'<a class="fb-nav-link" href="#" target="_self">'
                f'<span class="fb-nav-icon">🍽️</span><span>{t("My donations")}</span></a>'
            )
        elif role == "ngo":
            links.append(
                f'<a class="fb-nav-link" href="#" target="_self">'
                f'<span class="fb-nav-icon">📦</span><span>{t("Available donations")}</span></a>'
            )
            links.append(
                f'<a class="fb-nav-link" href="#" target="_self">'
                f'<span class="fb-nav-icon">👤</span><span>{t("Profile")}</span></a>'
            )
        elif role == "admin":
            links.append(
                f'<a class="fb-nav-link" href="#" target="_self">'
                f'<span class="fb-nav-icon">👥</span><span>{t("Users")}</span></a>'
            )
            links.append(
                f'<a class="fb-nav-link" href="#" target="_self">'
                f'<span class="fb-nav-icon">✅</span><span>{t("NGO verification")}</span></a>'
            )
        links.append('<div class="fb-nav-sep"></div>')
        for target, icon, label, _is_section in (
            ("how-it-works", "🧭", "How It Works", True),
            ("food-safety", "🛡️", "Food Safety", True),
            ("for-donors", "🍽️", "For Donors", True),
            ("for-ngos", "🤲", "For NGOs", True),
        ):
            links.append(
                f'<a class="fb-nav-link" href="#{target}" target="_self">'
                f'<span class="fb-nav-icon">{icon}</span><span>{t(label)}</span></a>'
            )
    links_html = "".join(links)
    st.markdown(
        f"""
        <div class="fb-drawer-overlay"></div>
        <nav class="fb-drawer" aria-label="{t('Navigation menu')}">
          <div class="fb-drawer-brand">🍱 FoodBridge</div>
          {links_html}
        </nav>
        """,
        unsafe_allow_html=True,
    )
    if user is not None:
        if st.button(t("Log out"), key="fb_menu_logout", width="stretch"):
            sign_out()
            st.session_state["fb_menu_open"] = False
            st.rerun()
    if st.button("✕", key="fb_menu_close", help=t("Close menu")):
        st.session_state["fb_menu_open"] = False
        st.rerun()


def _render_header(show_menu: bool = False, user=None) -> None:
    """Show the FoodBridge brand on the left and language selector on the right."""
    with st.container(key="fb_header"):
        brand_col, lang_col = st.columns([3, 2], vertical_alignment="center")
        with brand_col:
            if show_menu:
                if st.button("☰", key="fb_menu_toggle", help=t("Open menu")):
                    st.session_state["fb_menu_open"] = not st.session_state.get(
                        "fb_menu_open", False
                    )
                    st.rerun()
            st.title("🍱 FoodBridge")
        with lang_col:
            with st.container(key="fb_language"):
                render_language_selector()
    if show_menu and st.session_state.get("fb_menu_open"):
        _render_nav_drawer(user=user)


def _render_home(user) -> None:
    header_left, header_right = st.columns([4, 1])
    with header_left:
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
        st.info(t("Your role dashboard will be added in the next stage."))


def main() -> None:
    user = None
    config_error = False
    database_error = False
    try:
        user = get_signed_in_user()
    except MissingSettingError:
        config_error = True
    except SQLAlchemyError:
        database_error = True

    _render_header(show_menu=True, user=user)
    st.session_state.setdefault("auth_mode", "login")
    st.session_state.setdefault("login_role", "donor")
    if config_error:
        _show_config_error()
        return
    if database_error:
        st.error(t("The database is not reachable right now. Please try again in a moment."))
        return

    if user is None:
        _render_auth_page()
    else:
        _render_home(user)


main()
