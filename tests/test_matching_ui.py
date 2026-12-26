"""Headless Streamlit UI tests for Stage 5 Module 3 matching views."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select, update
from streamlit.testing.v1 import AppTest

from database.db import get_session
from database.models import Allocation, User
from database.seed import seed_admin
from services.admin_service import (
    AdminPermissionError,
    approve_ngo,
    update_ngo_profile,
)
from services.auth_service import register_donor, register_ngo
from services.donation_service import create_donation, get_donation
from services.matching_service import (
    DonationMatch,
    MatchingNotFoundError,
    MatchingPermissionError,
    NgoMatch,
    find_matching_ngos_for_donation,
    list_donations_for_matching_admin,
)
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.session_state["auth_user_id"] = user.id
    return at


def _admin(test_accounts):
    email = make_test_email("uimatchadmin")
    test_accounts.append(email)
    admin, _ = seed_admin(email, "Matching UI Admin", "AdminPass123")
    return admin


def _donor(test_accounts):
    email = make_test_email("uimatchdonor")
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _ngo(test_accounts, *, admin=None, verified=True, **overrides):
    email = make_test_email("uimatchngo")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email, **overrides))
    if verified:
        if admin is None:
            admin = _admin(test_accounts)
        approve_ngo(admin.id, ngo.id)
    return ngo


def _donation(donor_id, quantity=20, **overrides):
    now = _now()
    values = {
        "donor_id": donor_id,
        "food_name": "Fresh veg meals",
        "category": "cooked_meals",
        "food_type": "vegetarian",
        "quantity": quantity,
        "unit": "portions",
        "preparation_time": now - timedelta(hours=1),
        "last_consumption_time": now + timedelta(hours=6),
        "pickup_address": "1 Test Road",
        "storage_instructions": "Keep covered and cool.",
    }
    values.update(overrides)
    return create_donation(**values)


def _rendered_text(at) -> str:
    parts = []
    for name in (
        "markdown",
        "caption",
        "info",
        "success",
        "warning",
        "error",
        "title",
    ):
        for element in getattr(at, name, []):
            value = getattr(element, "value", "")
            if value:
                parts.append(str(value))
    for expander in at.expander:
        parts.append(str(expander.label))
    for metric in at.metric:
        parts.append(f"{metric.label}: {metric.value}")
    return " ".join(parts)


def test_ngo_recommendations_show_scores_reasons_and_keep_four_tabs(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)

    at = _new_app_for(ngo)
    at.session_state["ngo_verified_tabs"] = "Available donations"
    at.run()
    assert not at.exception

    tab_labels = [tab.label for tab in at.tabs]
    assert tab_labels == [
        "Dashboard",
        "Available donations",
        "My allocations",
        "Map",
        "Profile",
        "Notifications",
    ]

    body = _rendered_text(at)
    assert "Recommended Donations" in body
    assert donation.food_name in body
    assert "Cooked meals" in body
    assert "Veg" in body
    assert "Available quantity" in body
    assert "Remaining portions" in body
    assert "Pickup location" in body
    assert "Distance:" in body
    assert "Estimated travel time" in body
    assert "straight-line estimate" in body
    assert "not road navigation" in body
    assert "Last consumption time" in body
    assert "Why this score?" in body
    assert "Urgency:" in body
    assert "Capacity:" in body
    assert "Priority:" in body

    expander_labels = [expander.label for expander in at.expander]
    assert any(
        donation.food_name in label and "Match score" in label
        for label in expander_labels
    )

    metric_labels = [metric.label for metric in at.metric]
    for label in ("Match score", "Distance score", "Urgency score", "Capacity score"):
        assert label in metric_labels
    match_score_metric = next(m for m in at.metric if m.label == "Match score")
    assert "/ 100" in str(match_score_metric.value)

    # Refresh reruns the read-only matching call without errors.
    next(b for b in at.button if b.label == "Refresh recommendations").click().run()
    assert not at.exception
    assert any(
        donation.food_name in expander.label for expander in at.expander
    )


def test_ngo_with_no_matches_sees_message(test_accounts):
    admin = _admin(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    update_ngo_profile(ngo.id, is_accepting=False)

    at = _new_app_for(ngo)
    at.session_state["ngo_verified_tabs"] = "Available donations"
    at.run()
    assert not at.exception
    assert any(
        "No matching donations are available for your NGO right now."
        in info.value
        for info in at.info
    )


def test_ngo_accepts_recommendation_through_accept_donation(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=10)

    at = _new_app_for(ngo)
    at.session_state["ngo_verified_tabs"] = "Available donations"
    at.run()
    assert not at.exception
    button = next(
        b
        for b in at.button
        if b.label.startswith("Accept recommended donation")
    )
    button.click().run()
    assert not at.exception

    with get_session() as session:
        allocations = session.scalars(
            select(Allocation).where(Allocation.donation_id == donation.id)
        ).all()
        assert len(allocations) == 1
        assert allocations[0].ngo_id == ngo.id
        assert allocations[0].status == "accepted"
        assert allocations[0].quantity == Decimal("10.00")

    saved = get_donation(donation.id, donor.id)
    assert saved.status == "fully_allocated"
    assert saved.quantity_remaining == Decimal("0.00")


def test_donor_matching_view_is_own_only_and_hides_private_info(test_accounts):
    admin = _admin(test_accounts)
    donor1 = _donor(test_accounts)
    donor2 = _donor(test_accounts)
    ngo = _ngo(
        test_accounts,
        admin=admin,
        organization_name="Helping Hands NGO",
    )
    own_donation = _donation(donor1.id, quantity=20, food_name="Donor One Meals")
    other_donation = _donation(donor2.id, quantity=20, food_name="Other Donor Meals")

    at = _new_app_for(donor1)
    at.session_state["donor_tabs"] = "Recommended NGOs"
    at.run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "Create donation" in tab_labels
    assert "My donations" in tab_labels
    assert "Recommended NGOs" in tab_labels
    assert "Overview" not in tab_labels
    assert "Matching" not in tab_labels

    selectbox = at.selectbox(key="donor_match_donation")
    assert selectbox.value == own_donation.id
    body = _rendered_text(at)
    assert "Best-matched NGOs" in body
    assert other_donation.food_name not in body

    next(b for b in at.button if b.label == "Find matching NGOs").click().run()
    assert not at.exception

    body = _rendered_text(at)
    assert "Helping Hands NGO" in body
    assert "Match score" in body
    assert "NGO name" in body
    assert "Distance" in body
    assert "Estimated travel time" in body
    assert "straight-line estimate" in body
    assert "NGO open capacity" in body
    assert "Portions needed for this donation" in body
    assert "Why this NGO is recommended" in body
    assert "Urgency:" in body
    assert "Capacity:" in body
    assert "Priority:" in body
    assert any("Helping Hands NGO" in e.label for e in at.expander)

    # No private NGO or user secrets are rendered on the donor view.
    assert ngo.email not in body
    assert ngo.ngo_profile.registration_number not in body
    assert "$2b$" not in body
    assert donor2.email not in body

    # Another donor's donation cannot be matched by this donor.
    with pytest.raises(MatchingNotFoundError):
        find_matching_ngos_for_donation(other_donation.id, donor1.id)
    with pytest.raises(AdminPermissionError):
        list_donations_for_matching_admin(donor1.id)


def test_admin_matching_view_and_active_admin_only(test_accounts):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin, organization_name="Admin Match NGO")
    donation = _donation(donor.id, quantity=20, food_name="Admin Match Meals")

    at = _new_app_for(admin)
    at.session_state["admin_tabs"] = "Matching"
    at.run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    for label in (
        "Overview",
        "NGO verification",
        "Users",
        "Donations",
        "Allocations",
        "Matching",
    ):
        assert label in tab_labels

    at.selectbox(key="admin_match_donation").set_value(donation.id)
    next(b for b in at.button if b.label == "Show matching NGOs").click().run()
    assert not at.exception

    body = _rendered_text(at)
    assert "Donation matching" in body
    assert "Donation details" in body
    assert "Admin Match Meals" in body
    assert "Ranked eligible NGOs" in body
    assert "Admin Match NGO" in body
    assert "Match score" in body
    assert "Why this NGO is recommended" in body
    assert "Urgency:" in body
    assert "Priority:" in body
    assert "$2b$" not in body

    # The Matching tab itself must not show NGO emails, registration numbers
    # or password hashes. Other admin tabs keep their existing user fields.
    markdown_values = [markdown.value for markdown in at.markdown]
    matching_start = next(
        index
        for index, value in enumerate(markdown_values)
        if "Donation matching" in value
    )
    matching_expanders = [
        expander.label
        for expander in at.expander
        if "Admin Match NGO" in expander.label
    ]
    assert matching_expanders
    matching_text = " ".join(markdown_values[matching_start:]) + " " + " ".join(
        matching_expanders
    )
    assert ngo.email not in matching_text
    assert ngo.ngo_profile.registration_number not in matching_text
    assert "$2b$" not in matching_text

    # Inactive admins cannot use the admin matching helper or service.
    inactive_admin = _admin(test_accounts)
    with get_session() as session:
        session.execute(
            update(User)
            .where(User.id == inactive_admin.id)
            .values(is_active=False)
        )
    with pytest.raises(AdminPermissionError):
        list_donations_for_matching_admin(inactive_admin.id)
    with pytest.raises(MatchingPermissionError):
        find_matching_ngos_for_donation(donation.id, inactive_admin.id)

    at_inactive = _new_app_for(inactive_admin).run()
    assert not at_inactive.exception
    inactive_tabs = [tab.label for tab in at_inactive.tabs]
    assert "Matching" not in inactive_tabs
    assert "Donation matching" not in _rendered_text(at_inactive)


def test_missing_coordinates_and_missing_scores_do_not_crash(
    test_accounts, monkeypatch
):
    admin = _admin(test_accounts)
    donor = _donor(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    donation = _donation(donor.id, quantity=20)
    now = _now()

    fake_donation_match = DonationMatch(
        donation_id=donation.id,
        food_name="Monkeypatched Meals",
        category="cooked_meals",
        food_type="vegetarian",
        quantity_remaining=Decimal("20.00"),
        unit="portions",
        remaining_portions=None,
        pickup_address="1 Test Road",
        last_consumption_time=now + timedelta(hours=3),
        distance_km=1.5,
        travel_minutes=3.0,
        minutes_left=180.0,
        distance_score=94.0,
        urgency_score=87.5,
        capacity_score=None,
        priority_score=72.6,
        reasons=(
            "Distance: 1.5 km of 25 km service area; estimated travel 3 minutes at 30 km/h straight-line.",
            "Urgency: 3.0 hours left before last consumption time; 87.5 of 100 on a 24-hour window.",
            "Capacity: portion data is missing or invalid; capacity score is not available and counts as 0 points.",
            "Priority: 0.40 x 94.0 + 0.40 x 87.5 + 0.20 x 0.0 (capacity unavailable) = 72.6 of 100.",
        ),
    )
    monkeypatch.setattr(
        "services.matching_service.find_matching_donations",
        lambda *args, **kwargs: [fake_donation_match],
    )

    at = _new_app_for(ngo)
    at.session_state["ngo_verified_tabs"] = "Available donations"
    at.run()
    assert not at.exception
    body = _rendered_text(at)
    assert "Monkeypatched Meals" in body
    assert any(
        "Remaining portions" in markdown.value and "Not available" in markdown.value
        for markdown in at.markdown
    )
    capacity_metric = next(m for m in at.metric if m.label == "Capacity score")
    assert capacity_metric.value == "Not available"

    # Missing/invalid NGO coordinates produce no matches without a crash.
    monkeypatch.setattr(
        "services.matching_service.find_matching_donations",
        lambda *args, **kwargs: [],
    )
    at_no_location = _new_app_for(ngo)
    at_no_location.session_state["ngo_verified_tabs"] = "Available donations"
    at_no_location.run()
    assert not at_no_location.exception
    assert any(
        "No matching donations are available for your NGO right now."
        in info.value
        for info in at_no_location.info
    )

    # Missing capacity score in the donor NGO card must not crash either.
    fake_ngo_match = NgoMatch(
        ngo_id=987654321,
        organization_name="Missing Score NGO",
        city="Pune",
        state="Maharashtra",
        distance_km=2.0,
        travel_minutes=4.0,
        minutes_left=180.0,
        open_capacity_portions=10.0,
        portions_needed=20.0,
        distance_score=92.0,
        urgency_score=87.5,
        capacity_score=None,
        priority_score=71.8,
        reasons=(
            "Distance: 2.0 km of 25 km service area; estimated travel 4 minutes at 30 km/h straight-line.",
            "Urgency: 3.0 hours left before last consumption time; 87.5 of 100 on a 24-hour window.",
            "Capacity: portion data is missing or invalid; capacity score is not available and counts as 0 points.",
            "Priority: 0.40 x 92.0 + 0.40 x 87.5 + 0.20 x 0.0 (capacity unavailable) = 71.8 of 100.",
        ),
    )
    monkeypatch.setattr(
        "services.matching_service.find_matching_ngos_for_donation",
        lambda *args, **kwargs: [fake_ngo_match],
    )
    at_donor = _new_app_for(donor)
    at_donor.session_state["donor_tabs"] = "Recommended NGOs"
    at_donor.run()
    assert not at_donor.exception
    next(b for b in at_donor.button if b.label == "Find matching NGOs").click().run()
    assert not at_donor.exception
    donor_body = _rendered_text(at_donor)
    assert "Missing Score NGO" in donor_body
    assert "Why this NGO is recommended" in donor_body
    donor_capacity_metric = next(
        m for m in at_donor.metric if m.label == "Capacity score"
    )
    assert donor_capacity_metric.value == "Not available"
