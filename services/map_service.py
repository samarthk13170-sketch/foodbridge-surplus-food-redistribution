"""Read-only helpers for the interactive map tabs.

The role and account checks happen in the service layer, not only in the UI.
No data is changed here.
"""

from __future__ import annotations

from sqlalchemy import select

from database.db import get_session
from database.models import Allocation, Donation, NgoProfile, User
from utils.i18n import t


class MapPermissionError(Exception):
    """Raised when a user cannot view map data."""


def _require_active_user(session, user_id):
    user = session.get(User, user_id)
    if user is None or not user.is_active:
        raise MapPermissionError(t("This account is not active."))
    return user


def list_verified_ngos_for_donor(donor_id):
    """Return verified NGOs for an active donor's map view.

    Only details already used by matching are returned: organization name,
    city/state, coordinates, service area and accepting status.
    """
    with get_session() as session:
        user = _require_active_user(session, donor_id)
        if user.role != "donor":
            raise MapPermissionError(t("Only active donors can view NGO map data."))

        rows = session.execute(
            select(NgoProfile, User)
            .join(User, User.id == NgoProfile.user_id)
            .where(
                User.role == "ngo",
                User.is_active.is_(True),
                NgoProfile.verification_status == "verified",
            )
            .order_by(NgoProfile.organization_name.asc(), NgoProfile.user_id.asc())
        ).all()

        return [
            {
                "user_id": profile.user_id,
                "organization_name": profile.organization_name,
                "city": profile.city,
                "state": profile.state,
                "latitude": float(profile.latitude),
                "longitude": float(profile.longitude),
                "service_area_km": float(profile.service_area_km),
                "is_accepting": bool(profile.is_accepting),
                "verification_status": profile.verification_status,
            }
            for profile, _ngo_user in rows
        ]


def list_ngo_allocation_pickups(ngo_id):
    """Return this NGO's active allocations with pickup coordinates."""
    with get_session() as session:
        user = _require_active_user(session, ngo_id)
        if user.role != "ngo":
            raise MapPermissionError(t("Only active NGOs can view allocation pickups."))

        rows = session.execute(
            select(Allocation, Donation)
            .join(Donation, Donation.id == Allocation.donation_id)
            .where(
                Allocation.ngo_id == ngo_id,
                Allocation.status.in_(
                    ("accepted", "pickup_scheduled", "collected")
                ),
            )
            .order_by(Allocation.created_at.desc(), Allocation.id.desc())
        ).all()

        return [
            {
                "allocation_id": allocation.id,
                "donation_id": donation.id,
                "food_name": donation.food_name,
                "pickup_address": donation.pickup_address,
                "latitude": float(donation.pickup_latitude),
                "longitude": float(donation.pickup_longitude),
                "status": allocation.status,
            }
            for allocation, donation in rows
        ]
