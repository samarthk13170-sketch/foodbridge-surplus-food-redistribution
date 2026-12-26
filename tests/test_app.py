"""Headless Streamlit UI tests for the Stage 2 auth screens."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from database.seed import seed_admin
from services.admin_service import (
    AdminPermissionError,
    create_admin_account,
    get_public_impact_stats,
)
from services.auth_service import register_donor, register_ngo
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _new_app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=45)


def test_signed_out_page_shows_login_and_both_registration_forms():
    at = _new_app().run()
    assert not at.exception
    assert "FoodBridge" in at.title[0].value

    keys = {widget.key for widget in at.text_input}
    assert {"login_email", "login_password"} <= keys

    labels = [button.label for button in at.button]
    assert "Log in" in labels
    assert "Donate Surplus Food" in labels
    assert "Join as an NGO" in labels

    # Registration forms open through the auth mode selector.
    at.segmented_control(key="auth_mode").set_value("donor").run()
    assert not at.exception
    assert {"donor_email"} <= {widget.key for widget in at.text_input}
    assert any(b.label == "Create donor account" for b in at.button)

    at.segmented_control(key="auth_mode").set_value("ngo").run()
    assert not at.exception
    assert {"ngo_email"} <= {widget.key for widget in at.text_input}
    assert any(b.label == "Submit NGO registration" for b in at.button)


def test_login_form_signs_in_donor(test_accounts):
    email = make_test_email("uilogin")
    test_accounts.append(email)
    user = register_donor(**donor_kwargs(email))

    at = _new_app().run()
    at.text_input(key="login_email").set_value(email)
    at.text_input(key="login_password").set_value("DonorPass123")
    login_button = next(b for b in at.button if b.label == "Log in")
    login_button.click().run()

    assert not at.exception
    assert at.session_state["auth_user_id"] == user.id
    body = " ".join(text.value for text in at.markdown)
    assert "Food donor" in body

    # Keep widget states present for AppTest before logout.
    at.session_state["auth_mode"] = "login"
    at.session_state["login_role"] = "donor"
    at.session_state["login_email"] = email
    at.session_state["login_password"] = "DonorPass123"
    # Log out returns to the auth page.
    next(b for b in at.button if b.label == "Log out").click().run()
    assert not at.exception
    assert "auth_user_id" not in at.session_state


def test_login_form_shows_error_for_wrong_password(test_accounts):
    email = make_test_email("uiwrong")
    test_accounts.append(email)
    register_donor(**donor_kwargs(email))

    at = _new_app().run()
    at.text_input(key="login_email").set_value(email)
    at.text_input(key="login_password").set_value("WrongPass123")
    next(b for b in at.button if b.label == "Log in").click().run()

    assert not at.exception
    assert "auth_user_id" not in at.session_state
    assert any("Invalid email or password" in e.value for e in at.error)


def test_ngo_landing_shows_pending_verification(test_accounts):
    email = make_test_email("uingo")
    test_accounts.append(email)
    user = register_ngo(**ngo_kwargs(email))

    at = _new_app()
    at.session_state["auth_user_id"] = user.id
    at.run()

    assert not at.exception
    body = " ".join(text.value for text in at.markdown)
    assert "NGO" in body
    assert any("verification is pending" in w.value.lower() for w in at.warning)


def test_admin_landing_shows_admin_role(test_accounts):
    email = make_test_email("uiadmin")
    test_accounts.append(email)
    from database.seed import seed_admin

    admin, _ = seed_admin(email, "UI Admin", "AdminPass123")

    at = _new_app()
    at.session_state["auth_user_id"] = admin.id
    at.run()

    assert not at.exception
    body = " ".join(text.value for text in at.markdown)
    assert "Administrator" in body
    assert any("Administrator account is active" in s.value for s in at.success)


def _new_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=60)
    at.session_state["auth_user_id"] = user.id
    return at


def test_hamburger_menu_opens_closes_and_has_navigation_links():
    at = _new_app().run()
    assert not at.exception
    assert at.button(key="fb_menu_toggle").label == "☰"

    at.button(key="fb_menu_toggle").click().run()
    assert not at.exception
    drawer_markup = " ".join(m.value for m in at.markdown)
    assert '<nav class="fb-drawer"' in drawer_markup
    for target in ("#home", "#how-it-works", "#impact", "#food-safety", "#for-donors", "#for-ngos", "#login-register"):
        assert f'href="{target}"' in drawer_markup
    assert at.button(key="fb_menu_close").label == "✕"

    at.button(key="fb_menu_close").click().run()
    assert not at.exception
    drawer_markup = " ".join(m.value for m in at.markdown)
    assert '<nav class="fb-drawer"' not in drawer_markup


def test_homepage_buttons_set_auth_mode():
    at = _new_app().run()
    assert not at.exception

    at.button(key="hero_donate_btn").click().run()
    assert not at.exception
    assert at.session_state["auth_mode"] == "donor"

    at.button(key="cta_login_btn").click().run()
    assert not at.exception
    assert at.session_state["auth_mode"] == "login"


def test_admin_can_create_administrator_account_service(test_accounts):
    """Test admin creation via the service layer; avoids UI/app startup latency."""
    from services.admin_service import create_admin_account, AdminPermissionError
    from tests.conftest import make_test_email

    admin_email = make_test_email("admincreator")
    test_accounts.append(admin_email)
    admin, _ = seed_admin(admin_email, "Admin Creator", "AdminPass123")
    admin_user_id = admin.id

    new_email = make_test_email("newadmin")
    test_accounts.append(new_email)

    new_admin = create_admin_account(
        admin_id=admin_user_id,
        email=new_email,
        password="AdminPass123",
        full_name="New Admin",
    )
    assert new_admin is not None
    assert new_admin.role == "admin"

    # verify another admin can create another admin
    another_email = make_test_email("anotheradmin")
    test_accounts.append(another_email)
    another_admin = create_admin_account(
        admin_id=admin_user_id,
        email=another_email,
        password="AdminPass123",
        full_name="Another Admin",
    )
    assert another_admin is not None
    assert another_admin.role == "admin"


def test_unauthorized_admin_creation_is_rejected(test_accounts):
    donor_email = make_test_email("donoradmin")
    test_accounts.append(donor_email)
    donor = register_donor(**donor_kwargs(donor_email))

    new_email = make_test_email("rejectedadmin")
    test_accounts.append(new_email)

    with pytest.raises(AdminPermissionError):
        create_admin_account(
            donor.id,
            email=new_email,
            password="AdminPass123",
            full_name="Rejected Admin",
        )


def test_public_impact_stats_have_expected_shape():
    stats = get_public_impact_stats()
    assert set(stats) == {
        "total_donations",
        "completed_donations",
        "registered_donors",
        "verified_ngos",
    }
    assert all(isinstance(value, int) and value >= 0 for value in stats.values())


def test_admin_auth_mode_does_not_expose_admin_registration():
    at = _new_app().run()
    assert not at.exception
    at.segmented_control(key="auth_mode").set_value("admin").run()
    assert not at.exception
    assert not any(b.label == "Create administrator account" for b in at.button)
