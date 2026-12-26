"""Headless Streamlit UI tests for the Stage 6 notification tabs."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from database.seed import seed_admin
from services.admin_service import approve_ngo, update_ngo_profile
from services.auth_service import register_donor, register_ngo
from services.notification_service import (
    create_notification,
    get_unread_notification_count,
    get_user_notifications,
)
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _new_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.session_state["auth_user_id"] = user.id
    return at


def _admin(test_accounts, label="uinotifadmin"):
    email = make_test_email(label)
    test_accounts.append(email)
    admin, _ = seed_admin(email, "Notification UI Admin", "AdminPass123")
    return admin


def _donor(test_accounts, label="uinotifdonor"):
    email = make_test_email(label)
    test_accounts.append(email)
    return register_donor(**donor_kwargs(email))


def _ngo(test_accounts, *, verified=True, admin=None):
    email = make_test_email("uinotifngo")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))
    if verified:
        if admin is None:
            admin = _admin(test_accounts)
        approve_ngo(admin.id, ngo.id)
    return ngo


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


def _unread_metric(at) -> str:
    metric = next(m for m in at.metric if m.label == "Unread notifications")
    return str(metric.value)


def test_donor_notifications_own_only_newest_first_and_read_actions(test_accounts):
    donor = _donor(test_accounts)
    other = _donor(test_accounts, label="uinotifother")
    first = create_notification(
        user_id=donor.id,
        title="First notice",
        message="First body",
        notification_type="info",
    )
    second = create_notification(
        user_id=donor.id,
        title="Second notice",
        message="Second body",
        notification_type="donation",
    )
    create_notification(
        user_id=other.id,
        title="Other private notice",
        message="Other body",
        notification_type="info",
    )

    at = _new_app_for(donor)
    at.session_state["donor_tabs"] = "Notifications"
    at.run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "Notifications" in tab_labels
    body = _rendered_text(at)
    assert "Only notifications addressed to your own account are shown." in body
    assert "First notice" in body
    assert "Second notice" in body
    assert "Other private notice" not in body
    assert "Other body" not in body
    assert _unread_metric(at) == "2"

    labels = [expander.label for expander in at.expander]
    second_index = next(i for i, label in enumerate(labels) if "Second notice" in label)
    first_index = next(i for i, label in enumerate(labels) if "First notice" in label)
    assert second_index < first_index
    assert "[Unread]" in labels[second_index]
    assert "[Unread]" in labels[first_index]

    # Mark one notification as read.
    at.button(key=f"notif_read_{first.id}").click().run()
    assert not at.exception
    assert get_unread_notification_count(donor.id) == 1
    rows = {row.id: row for row in get_user_notifications(user_id=donor.id)}
    assert rows[first.id].is_read is True
    assert rows[second.id].is_read is False
    assert rows[first.id].read_at is not None

    at = _new_app_for(donor)
    at.session_state["donor_tabs"] = "Notifications"
    at.run()
    labels = [expander.label for expander in at.expander]
    assert any("[Read]" in label and "First notice" in label for label in labels)
    assert _unread_metric(at) == "1"

    # Mark all notifications as read.
    next(b for b in at.button if b.label == "Mark all as read").click().run()
    assert not at.exception
    assert get_unread_notification_count(donor.id) == 0
    assert all(row.is_read for row in get_user_notifications(user_id=donor.id))

    # Refresh reruns without errors and keeps the history visible.
    at = _new_app_for(donor)
    at.session_state["donor_tabs"] = "Notifications"
    at.run()
    assert _unread_metric(at) == "0"
    next(b for b in at.button if b.label == "Refresh notifications").click().run()
    assert not at.exception
    assert "Second notice" in _rendered_text(at)


def test_ngo_notifications_show_verification_and_allocation_updates(test_accounts):
    admin = _admin(test_accounts)
    ngo = _ngo(test_accounts, admin=admin)
    other_ngo = _ngo(test_accounts, admin=admin)
    # Pause both NGOs so new-donation alerts from other tests running in
    # parallel cannot add notifications to this test's accounts.
    update_ngo_profile(ngo.id, is_accepting=False)
    update_ngo_profile(other_ngo.id, is_accepting=False)
    create_notification(
        user_id=ngo.id,
        title="Allocation cancelled",
        message="An NGO has cancelled their allocation: Vehicle broke down",
        notification_type="allocation",
    )
    create_notification(
        user_id=other_ngo.id,
        title="Other NGO only notice",
        message="Not for this NGO",
        notification_type="info",
    )

    at = _new_app_for(ngo)
    at.session_state["ngo_verified_tabs"] = "Notifications"
    at.run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "Notifications" in tab_labels
    body = _rendered_text(at)
    assert "Verification request submitted" in body
    assert "NGO verification approved" in body
    assert "Verification" in body
    assert "Allocation cancelled" in body
    assert "Allocation" in body
    assert "Vehicle broke down" in body
    assert "Other NGO only notice" not in body
    # The NGO has at least registration, approval and the seeded cancellation.
    # Both NGOs are paused, so no further alerts arrive after the page run.
    expected_unread = get_unread_notification_count(ngo.id)
    assert expected_unread >= 3
    assert _unread_metric(at) == str(expected_unread)


def test_pending_ngo_sees_verification_notification(test_accounts):
    ngo = _ngo(test_accounts, verified=False)
    at = _new_app_for(ngo)
    at.session_state["ngo_pending_tabs"] = "Notifications"
    at.run()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == ["Profile", "Notifications"]
    body = _rendered_text(at)
    assert "Verification request submitted" in body
    assert _unread_metric(at) == "1"


def test_admin_notifications_show_only_own_history(test_accounts):
    admin = _admin(test_accounts)
    other_admin = _admin(test_accounts, label="uinotifadmin2")
    donor = _donor(test_accounts)
    create_notification(
        user_id=admin.id,
        title="Admin own notice",
        message="For the signed-in admin account",
        notification_type="system",
    )
    create_notification(
        user_id=donor.id,
        title="Private donor notice",
        message="Not for the admin",
        notification_type="info",
    )
    create_notification(
        user_id=other_admin.id,
        title="Other admin notice",
        message="Not for this admin",
        notification_type="info",
    )

    at = _new_app_for(admin)
    at.session_state["admin_tabs"] = "Notifications"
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
        "Notifications",
    ):
        assert label in tab_labels
    body = _rendered_text(at)
    assert "Admin own notice" in body
    assert "For the signed-in admin account" in body
    assert "Private donor notice" not in body
    assert "Not for the admin" not in body
    assert "Other admin notice" not in body
    assert _unread_metric(at) == "1"
