"""Headless Streamlit UI tests for the Stage 2 auth screens."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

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
    assert {"login_email", "login_password", "donor_email", "ngo_email"} <= keys

    labels = [button.label for button in at.button]
    assert "Log in" in labels
    assert "Create donor account" in labels
    assert "Submit NGO registration" in labels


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
