"""Tests for the FoodBridge notification service (Stage 6 Module 1)."""

from __future__ import annotations

import pytest
from datetime import datetime, timedelta, timezone

from tests.conftest import make_test_email

from services.notification_service import (
    NotificationError,
    NotificationPermissionError,
    NotificationValidationError,
    create_notification,
    get_user_notifications,
    get_unread_notification_count,
    mark_notification_read,
    mark_all_notifications_read,
    get_notification_history,
)


# ---------------------------------------------------------------------------
# Helper to get a test donor user
# ---------------------------------------------------------------------------


def _make_donor_user(test_accounts):
    """Register a donor and return the user object."""
    from services.auth_service import register_donor

    email = make_test_email("notif_donor")
    test_accounts.append(email)
    user = register_donor(
        email=email,
        password="DonorPass123",
        full_name="Test Donor",
        organization_name="Test Kitchen",
        donor_type="restaurant",
        address="1 Test Road",
        city="Pune",
        latitude=18.5204,
        longitude=73.8567,
        phone="+919876543210",
        contact_person="Test Contact",
        state="Maharashtra",
        pincode="411001",
    )
    return user


# ---------------------------------------------------------------------------
# Tests: create_notification
# ---------------------------------------------------------------------------


def test_create_notification_success(test_accounts):
    """Successful notification creation."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    notif = create_notification(
        user_id=logged_in.id,
        title="Test notification",
        message="This is a test notification",
        notification_type="info",
    )
    assert notif is not None
    assert notif.user_id == logged_in.id
    assert notif.title == "Test notification"
    assert notif.message == "This is a test notification"
    assert notif.notification_type == "info"
    assert notif.is_read is False
    assert notif.read_at is None


def test_create_notification_invalid_type(test_accounts):
    """Invalid notification type raises error."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    with pytest.raises(NotificationValidationError):
        create_notification(
            user_id=logged_in.id,
            title="Test",
            message="msg",
            notification_type="invalid_type",
        )


def test_create_notification_missing_title(test_accounts):
    """Missing title raises error."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    with pytest.raises(NotificationValidationError):
        create_notification(
            user_id=logged_in.id,
            title="",
            message="msg",
            notification_type="info",
        )


def test_create_notification_missing_message(test_accounts):
    """Missing message raises error."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    with pytest.raises(NotificationValidationError):
        create_notification(
            user_id=logged_in.id,
            title="Test",
            message="",
            notification_type="info",
        )


def test_create_notification_nonexistent_user(test_accounts):
    """A notification for a user that does not exist raises a validation error."""
    with pytest.raises(NotificationValidationError):
        create_notification(
            user_id=999999999,
            title="Test",
            message="msg",
            notification_type="info",
        )


def test_create_notification_duplicate_with_same_event(test_accounts):
    """Duplicate notification check avoids creating a second row for same event."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # First creation
    notif1 = create_notification(
        user_id=logged_in.id,
        title="Same event",
        message="msg",
        notification_type="info",
    )
    # Second call with same event identifiers should return existing
    notif2 = create_notification(
        user_id=logged_in.id,
        title="Same event",
        message="msg",
        notification_type="info",
    )
    assert notif1.id == notif2.id  # Same object returned


def test_create_notification_different_titles_different_notifications(test_accounts):
    """Different titles create different notifications even with same type."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    notif1 = create_notification(
        user_id=logged_in.id,
        title="Title A",
        message="msg A",
        notification_type="info",
    )
    notif2 = create_notification(
        user_id=logged_in.id,
        title="Title B",
        message="msg B",
        notification_type="info",
    )
    # Different titles should create separate notifications
    assert notif1.id != notif2.id


def test_create_notification_donation_reference(test_accounts):
    """Notification with donation_id reference uses past preparation time."""
    from services.donation_service import create_donation

    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # Use past preparation time (30 min ago) and last consumption (6h from now)
    prep_time = datetime.now(timezone.utc) - timedelta(minutes=30)
    last_consume = datetime.now(timezone.utc) + timedelta(hours=6)
    donation = create_donation(
        donor_id=logged_in.id,
        food_name="Test Food",
        category="cooked_meals",
        food_type="vegetarian",
        quantity=10.0,
        unit="portions",
        preparation_time=prep_time,
        last_consumption_time=last_consume,
        pickup_address="Test Address",
        pickup_latitude=18.5204,
        pickup_longitude=73.8567,
        storage_instructions="Keep cold",
        handling_instructions="Reheat before serving",
    )
    notif = create_notification(
        user_id=logged_in.id,
        title="New donation",
        message="A new donation is available",
        notification_type="donation",
        donation_id=donation.id,
    )
    assert notif.donation_id == donation.id


# ---------------------------------------------------------------------------
# Tests: get_user_notifications
# ---------------------------------------------------------------------------


def test_get_user_notifications_retrieves_list(test_accounts):
    """Retrieve notifications for a user."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # Create two notifications with different titles
    create_notification(
        user_id=logged_in.id,
        title="Notif A",
        message="Message A",
        notification_type="info",
    )
    create_notification(
        user_id=logged_in.id,
        title="Notif B",
        message="Message B",
        notification_type="info",
    )
    notifs = get_user_notifications(user_id=logged_in.id)
    assert len(notifs) >= 2


def test_get_user_notifications_unread_only(test_accounts):
    """unread_only returns only unread notifications."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # Create and mark one read
    notif1 = create_notification(
        user_id=logged_in.id,
        title="Notif A",
        message="Message A",
        notification_type="info",
    )
    mark_notification_read(notif1.id, logged_in.id)
    # Create another unread with different title
    create_notification(
        user_id=logged_in.id,
        title="Notif B",
        message="Message B",
        notification_type="info",
    )
    unread = get_user_notifications(user_id=logged_in.id, unread_only=True)
    assert len(unread) == 1
    assert unread[0].title == "Notif B"


def test_get_user_notifications_newest_first(test_accounts):
    """Notifications are newest first."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    n1 = create_notification(
        user_id=logged_in.id,
        title="First",
        message="First message",
        notification_type="info",
    )
    n2 = create_notification(
        user_id=logged_in.id,
        title="Second",
        message="Second message",
        notification_type="info",
    )
    notifs = get_user_notifications(user_id=logged_in.id)
    # Newest first means the later-created one should be at index 0
    assert notifs[0].id == n2.id


def test_get_user_notifications_limit(test_accounts):
    """limit restricts number of results."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # Create 3 notifications with different titles to avoid duplicate avoidance
    for i in range(3):
        create_notification(
            user_id=logged_in.id,
            title=f"Test {i}",
            message="msg",
            notification_type="info",
        )
    notifs = get_user_notifications(user_id=logged_in.id, limit=2)
    assert len(notifs) == 2


def test_get_user_notifications_invalid_user(test_accounts):
    """Invalid user_id raises error."""
    with pytest.raises(NotificationValidationError):
        get_user_notifications(user_id=-1)


# ---------------------------------------------------------------------------
# Tests: mark_notification_read
# ---------------------------------------------------------------------------


def test_mark_notification_read_success(test_accounts):
    """Mark one notification as read."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    notif = create_notification(
        user_id=logged_in.id,
        title="Test",
        message="msg",
        notification_type="info",
    )
    result = mark_notification_read(notif.id, logged_in.id)
    assert result is True
    # Verify it's marked read
    refreshed = get_user_notifications(user_id=logged_in.id, unread_only=True)
    assert len(refreshed) == 0


def test_mark_notification_read_wrong_user(test_accounts):
    """Another user cannot mark this notification read."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    other_email = make_test_email("other_user")
    test_accounts.append(other_email)
    from services.auth_service import register_donor as reg_other

    other_user = reg_other(
        email=other_email,
        password="DonorPass123",
        full_name="Other Donor",
        organization_name="Other Kitchen",
        donor_type="restaurant",
        address="2 Test Road",
        city="Pune",
        latitude=18.5304,
        longitude=73.8478,
        phone="+919876543211",
        contact_person="Other Contact",
        state="Maharashtra",
        pincode="411002",
    )
    other_logged_in = authenticate(other_email, "DonorPass123")
    notif = create_notification(
        user_id=logged_in.id,
        title="Test",
        message="msg",
        notification_type="info",
    )
    # Other user tries to mark it read
    result = mark_notification_read(notif.id, other_logged_in.id)
    assert result is False


def test_mark_notification_read_nonexistent(test_accounts):
    """Non-existent notification returns False."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    result = mark_notification_read(99999, logged_in.id)
    assert result is False


def test_mark_notification_read_owns_but_already_read(test_accounts):
    """Mark already-read notification still works."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    notif = create_notification(
        user_id=logged_in.id,
        title="Test",
        message="msg",
        notification_type="info",
    )
    # Mark as read first time
    mark_notification_read(notif.id, logged_in.id)
    # Mark again
    result = mark_notification_read(notif.id, logged_in.id)
    assert result is True


# ---------------------------------------------------------------------------
# Tests: mark_all_notifications_read
# ---------------------------------------------------------------------------


def test_mark_all_notifications_read(test_accounts):
    """Mark all unread notifications as read."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    # Create three unread notifications with different titles
    for _ in range(3):
        create_notification(
            user_id=logged_in.id,
            title=f"Test {_}",
            message="msg",
            notification_type="info",
        )
    # Mark all read
    count = mark_all_notifications_read(logged_in.id)
    assert count == 3
    # Verify all are now read
    unread = get_user_notifications(user_id=logged_in.id, unread_only=True)
    assert len(unread) == 0


def test_mark_all_no_unread(test_accounts):
    """Mark all when there are no unread does not error."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    count = mark_all_notifications_read(logged_in.id)
    assert count == 0


def test_mark_all_invalid_user(test_accounts):
    """Invalid user_id raises error."""
    with pytest.raises(NotificationValidationError):
        mark_all_notifications_read(-1)


# ---------------------------------------------------------------------------
# Tests: get_unread_notification_count
# ---------------------------------------------------------------------------


def test_unread_count_basic(test_accounts):
    """Basic unread count."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    count = get_unread_notification_count(logged_in.id)
    assert isinstance(count, int)
    assert count >= 0


def test_unread_count_after_mark_read(test_accounts):
    """Unread count after marking one read."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    notif = create_notification(
        user_id=logged_in.id,
        title="Test",
        message="msg",
        notification_type="info",
    )
    count_before = get_unread_notification_count(logged_in.id)
    mark_notification_read(notif.id, logged_in.id)
    count_after = get_unread_notification_count(logged_in.id)
    assert count_after == count_before - 1


def test_unread_count_invalid_user(test_accounts):
    """Invalid user_id raises error."""
    with pytest.raises(NotificationValidationError):
        get_unread_notification_count(-1)


# ---------------------------------------------------------------------------
# Tests: get_notification_history
# ---------------------------------------------------------------------------


def test_notification_history_basic(test_accounts):
    """Basic notification history retrieval."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    create_notification(
        user_id=logged_in.id,
        title="History test",
        message="msg",
        notification_type="info",
    )
    history = get_notification_history(user_id=logged_in.id)
    assert len(history) >= 1


def test_notification_history_empty(test_accounts):
    """Empty history for user with no notifications."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    history = get_notification_history(user_id=logged_in.id)
    assert len(history) == 0


def test_notification_history_user_isolation(test_accounts):
    """User only sees their own notifications."""
    user = _make_donor_user(test_accounts)
    from services.auth_service import authenticate

    logged_in = authenticate(user.email, "DonorPass123")
    other_email = make_test_email("isolate_other")
    test_accounts.append(other_email)
    from services.auth_service import register_donor as reg_other

    other_user = reg_other(
        email=other_email,
        password="DonorPass123",
        full_name="Other Donor",
        organization_name="Other Kitchen",
        donor_type="restaurant",
        address="2 Test Road",
        city="Pune",
        latitude=18.5304,
        longitude=73.8478,
        phone="+919876543211",
        contact_person="Other Contact",
        state="Maharashtra",
        pincode="411002",
    )
    other_logged_in = authenticate(other_email, "DonorPass123")
    # Create notification for the other user
    create_notification(
        user_id=other_logged_in.id,
        title="Other user notif",
        message="msg",
        notification_type="info",
    )
    # The original user should not see it
    history = get_notification_history(user_id=logged_in.id)
    own_titles = {n.title for n in history}
    assert "Other user notif" not in own_titles


# ---------------------------------------------------------------------------
# Run tests when invoked directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    pytest.main([__file__, "-v"])