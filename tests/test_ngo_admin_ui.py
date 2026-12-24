"""Headless Streamlit UI tests for the Stage 4 NGO and admin dashboards."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from database.seed import seed_admin
from services.admin_service import approve_ngo
from services.auth_service import register_ngo
from tests.conftest import make_test_email, ngo_kwargs

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _new_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=60)
    at.session_state["auth_user_id"] = user.id
    return at


def _admin(test_accounts):
    email = make_test_email("uiadmin4")
    test_accounts.append(email)
    admin, _ = seed_admin(email, "UI Admin Stage4", "AdminPass123")
    return admin


def _ngo(test_accounts):
    email = make_test_email("uingo4")
    test_accounts.append(email)
    return register_ngo(**ngo_kwargs(email))


def test_pending_ngo_does_not_get_donation_tabs(test_accounts):
    user = _ngo(test_accounts)
    at = _new_app_for(user).run()

    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "Available donations" not in tab_labels
    assert any("verification is pending" in w.value.lower() for w in at.warning)


def test_verified_ngo_dashboard_shows_tabs_and_safety_notice(test_accounts):
    admin = _admin(test_accounts)
    ngo = _ngo(test_accounts)
    approve_ngo(admin.id, ngo.id)

    at = _new_app_for(ngo).run()

    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    for label in ("Dashboard", "Available donations", "My allocations", "Profile"):
        assert label in tab_labels

    body = " ".join(text.value for text in at.markdown)
    assert "NGO activity summary" in body
    assert "Daily capacity" in body
    assert any("does not certify" in info.value for info in at.info)


def test_admin_dashboard_shows_all_tabs_and_never_shows_password_hash(test_accounts):
    admin = _admin(test_accounts)
    at = _new_app_for(admin).run()

    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    for label in ("Overview", "NGO verification", "Users", "Donations", "Allocations"):
        assert label in tab_labels

    assert any("Administrator account is active" in s.value for s in at.success)
    body = " ".join(text.value for text in at.markdown)
    assert "User statistics" in body
    assert "NGO verification" in body
    metric_labels = [metric.label for metric in at.metric]
    assert "Total users" in metric_labels
    assert "Total donations" in metric_labels
    assert "Total allocations" in metric_labels

    rendered = " ".join(str(getattr(el, "value", "")) for el in at.markdown)
    rendered += " ".join(str(getattr(el, "value", "")) for el in at.caption)
    rendered += " ".join(str(el.label) for el in at.expander)
    assert "$2b$" not in rendered
