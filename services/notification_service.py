"""Notification service for FoodBridge.

Sends and retrieves in-app notifications for donors, NGOs and admins.
Reuses the existing notifications table and Notification ORM model.
Never creates duplicate notifications for the same event.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from sqlalchemy import select, update as sql_update, func

from database.db import get_session
from database.models import Notification, User
from utils.i18n import t, tf

logger = logging.getLogger(__name__)


class NotificationError(Exception):
    """Base error for notification operations."""


class NotificationValidationError(NotificationError):
    """A notification field is missing or not valid."""


class NotificationPermissionError(NotificationError):
    """The user is not allowed to perform this notification action."""


VALID_NOTIFICATION_TYPES = (
    "info",
    "donation",
    "allocation",
    "pickup",
    "verification",
    "expiry",
    "system",
)


# ---------------------------------------------------------------------------
# Core operations
# ---------------------------------------------------------------------------


def create_notification(
    *,
    user_id: int,
    title: str,
    message: str,
    notification_type: str,
    donation_id: int | None = None,
    allocation_id: int | None = None,
) -> Notification:
    """Create a notification for a specified recipient.

    Avoids duplicate notifications for the same event by checking for an
    existing notification with the same user_id, notification_type and
    optional references (donation_id, allocation_id).

    Parameters
    ----------
    user_id: int
        Recipient user ID.
    title: str
        Short notification title.
    message: str
        Full notification message.
    notification_type: str
        One of 'info', 'donation', 'allocation', 'pickup',
        'verification', 'expiry', 'system'.
    donation_id: int | None
        Optional donation reference.
    allocation_id: int | None
        Optional allocation reference.

    Returns
    -------
    Notification
        The created or existing notification object.

    Raises
    ------
    NotificationValidationError
        When required fields are missing or the type is invalid.
    """
    notification_type = (notification_type or "").strip().lower()
    if not notification_type or notification_type not in VALID_NOTIFICATION_TYPES:
        raise NotificationValidationError(
            tf(
                "notification_type must be one of {types}",
                types=VALID_NOTIFICATION_TYPES,
            )
        )

    title = (title or "").strip()
    if not title:
        raise NotificationValidationError(t("title is required."))

    message = (message or "").strip()
    if not message:
        raise NotificationValidationError(t("message is required."))

    if len(title) > 200:
        raise NotificationValidationError(t("title must be 200 characters or fewer."))
    if len(message) > 1000:
        raise NotificationValidationError(t("message must be 1000 characters or fewer."))

    if not isinstance(user_id, int) or user_id <= 0:
        raise NotificationValidationError(t("user_id must be a positive integer."))

    if donation_id is not None and (not isinstance(donation_id, int) or donation_id <= 0):
        raise NotificationValidationError(t("donation_id must be a positive integer."))
    if allocation_id is not None and (not isinstance(allocation_id, int) or allocation_id <= 0):
        raise NotificationValidationError(t("allocation_id must be a positive integer."))

    with get_session() as session:
        # The recipient must be an existing user. This gives a clear error
        # instead of a foreign-key failure at flush time.
        if session.get(User, user_id) is None:
            raise NotificationValidationError(t("Recipient user not found."))

        # Check for an existing notification with the same event identifiers.
        # Each reference is matched exactly: equal to the value, or NULL when
        # no reference is given, so events for different donations do not
        # collide.
        conds = [
            Notification.user_id == user_id,
            Notification.notification_type == notification_type,
            Notification.title == title,
            (
                Notification.donation_id.is_(None)
                if donation_id is None
                else Notification.donation_id == donation_id
            ),
            (
                Notification.allocation_id.is_(None)
                if allocation_id is None
                else Notification.allocation_id == allocation_id
            ),
        ]

        existing = session.scalar(select(Notification).where(*conds))
        if existing is not None:
            return existing

        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            donation_id=donation_id,
            allocation_id=allocation_id,
            is_read=False,
            read_at=None,
        )
        session.add(notification)
        session.flush()
        return notification


# ---------------------------------------------------------------------------
# Retrieve notifications
# ---------------------------------------------------------------------------


def get_user_notifications(
    user_id: int,
    *,
    unread_only: bool = False,
    limit: int | None = None,
) -> list[Notification]:
    """Retrieve only the specified authenticated user's notifications.

    Newest first.

    Parameters
    ----------
    user_id: int
        The authenticated user.
    unread_only: bool
        When True, return only unread notifications.
    limit: int | None
        Maximum number of rows to return. None means all.

    Returns
    -------
    list[Notification]
        Notification objects ordered by created_at DESC.
    """
    if not isinstance(user_id, int) or user_id <= 0:
        raise NotificationValidationError(t("user_id must be a positive integer."))

    if limit is not None:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise NotificationValidationError(t("limit must be a positive integer."))

    with get_session() as session:
        statement = select(Notification).where(Notification.user_id == user_id)

        if unread_only:
            statement = statement.where(Notification.is_read.is_(False))

        statement = statement.order_by(
            Notification.created_at.desc(), Notification.id.desc()
        )

        if limit is not None:
            statement = statement.limit(limit)

        rows = session.execute(statement).scalars().all()
        return list(rows)


def get_unread_notification_count(user_id: int) -> int:
    """Return the authenticated user's unread notification count."""
    if not isinstance(user_id, int) or user_id <= 0:
        raise NotificationValidationError(t("user_id must be a positive integer."))

    with get_session() as session:
        count = session.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
        )
        return int(count or 0)


def get_notification_history(
    user_id: int, limit: int | None = None
) -> list[Notification]:
    """Return notification history in descending chronological order.

    Does not expose another user's records.
    """
    return get_user_notifications(user_id=user_id, unread_only=False, limit=limit)


# ---------------------------------------------------------------------------
# Mark notifications as read
# ---------------------------------------------------------------------------


def mark_notification_read(notification_id: int, user_id: int) -> bool:
    """Mark one notification as read.

    Verify ownership before updating.
    Returns True when the notification was found and marked read.
    Returns False when the notification does not belong to the user.
    """
    if not isinstance(notification_id, int) or notification_id <= 0:
        raise NotificationValidationError(t("notification_id must be a positive integer."))
    if not isinstance(user_id, int) or user_id <= 0:
        raise NotificationValidationError(t("user_id must be a positive integer."))

    with get_session() as session:
        notification = session.scalar(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )
        if notification is None:
            return False

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = datetime.now(timezone.utc)
            session.flush()

        return True


def mark_all_notifications_read(user_id: int) -> int:
    """Mark only the authenticated user's unread notifications as read.

    Returns the number of notifications that were updated.
    """
    if not isinstance(user_id, int) or user_id <= 0:
        raise NotificationValidationError(t("user_id must be a positive integer."))

    with get_session() as session:
        result = session.execute(
            sql_update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        return result.rowcount or 0


def send_notification_safely(
    *,
    event: str,
    user_id: int,
    title: str,
    message: str,
    notification_type: str,
    donation_id: int | None = None,
    allocation_id: int | None = None,
) -> Notification | None:
    """Best-effort notification for a business event. Never raises.

    Call this after the primary business transaction has committed. A
    notification failure is logged and does not affect the primary operation.
    Logs contain only identifiers and the error class, never the notification
    text or user-supplied content.
    """
    try:
        return create_notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            donation_id=donation_id,
            allocation_id=allocation_id,
        )
    except Exception as exc:  # noqa: BLE001 - best-effort notification
        logger.warning(
            "Notification failed for event %s "
            "(user_id=%s, donation_id=%s, allocation_id=%s, type=%s): %s",
            event,
            user_id,
            donation_id,
            allocation_id,
            notification_type,
            type(exc).__name__,
        )
        return None