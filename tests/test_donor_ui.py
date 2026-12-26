"""Headless Streamlit UI tests for the Stage 3 donor donation screens."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from streamlit.testing.v1 import AppTest

from services.auth_service import register_donor
from services.donation_service import create_donation, list_donations
from tests.conftest import donor_kwargs, make_test_email

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _new_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=60)
    at.session_state["auth_user_id"] = user.id
    return at


def _signed_in_donor(test_accounts):
    email = make_test_email("donorui")
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def test_donor_dashboard_shows_donation_tabs_and_safety_notice(test_accounts):
    user = _signed_in_donor(test_accounts)
    at = _new_app_for(user).run()

    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "Create donation" in tab_labels
    assert "My donations" in tab_labels

    body = " ".join(text.value for text in at.markdown)
    assert "Food donor" in body
    assert "Payment" not in body
    assert any("does not certify" in info.value for info in at.info)
    keys = {widget.key for widget in at.text_input}
    assert "don_food_name" in keys


def test_donor_creates_donation_from_form(test_accounts):
    user = _signed_in_donor(test_accounts)

    at = _new_app_for(user).run()
    at.text_input(key="don_food_name").set_value("Dal and rice")
    at.selectbox(key="don_category").set_value("cooked_meals")
    at.number_input(key="don_quantity").set_value(12.0)
    at.selectbox(key="don_unit").set_value("portions")
    at.text_area(key="don_storage_instructions").set_value("Keep covered and cool.")
    next(b for b in at.button if b.label == "Post donation").click().run()

    assert not at.exception
    assert any("posted with status" in s.value for s in at.success)

    # Switch to My donations tab to verify the new donation appears.
    at.session_state["donor_tabs"] = "My donations"
    at.run()

    donations = list_donations(user.id)
    assert len(donations) == 1
    assert donations[0].food_name == "Dal and rice"
    assert donations[0].status == "available"
    assert donations[0].quantity_total == 12
    assert donations[0].pickup_address == "1 Test Road"

    # The new donation is listed on the My donations tab.
    expander_labels = [expander.label for expander in at.expander]
    assert any("Dal and rice" in label for label in expander_labels)


def test_donor_sees_validation_error_from_form(test_accounts):
    user = _signed_in_donor(test_accounts)

    at = _new_app_for(user).run()
    next(b for b in at.button if b.label == "Post donation").click().run()

    assert not at.exception
    assert any("Food name is required" in e.value for e in at.error)
    assert list_donations(user.id) == []


def test_donor_cancels_donation_from_list(test_accounts):
    user = _signed_in_donor(test_accounts)
    now = datetime.now(timezone.utc)
    donation = create_donation(
        donor_id=user.id,
        food_name="Bread boxes",
        category="bakery",
        food_type="vegetarian",
        quantity=5,
        unit="boxes",
        preparation_time=now - timedelta(hours=1),
        last_consumption_time=now + timedelta(hours=4),
        pickup_address="1 Test Road",
        storage_instructions="Keep dry and sealed.",
    )

    at = _new_app_for(user)
    at.session_state["donor_tabs"] = "My donations"
    at.run()
    assert any("Bread boxes" in expander.label for expander in at.expander)
    at.text_input(key=f"cancel_{donation.id}_reason").set_value("Kept for staff")
    next(b for b in at.button if b.label == "Cancel donation").click().run()

    assert not at.exception
    donations = list_donations(user.id)
    assert donations[0].status == "cancelled"
    assert donations[0].cancellation_reason == "Kept for staff"
