"""Streamlit session helpers for the signed-in FoodBridge user.

Only the user id is kept in session state. The password is never stored.
"""

from __future__ import annotations

import streamlit as st

from database.models import User
from services.auth_service import get_user_by_id

SESSION_KEY = "auth_user_id"

ROLE_LABELS = {
    "donor": "Food donor",
    "ngo": "NGO",
    "admin": "Administrator",
}


def sign_in(user: User) -> None:
    """Remember the user in this browser session."""
    st.session_state[SESSION_KEY] = int(user.id)


def sign_out() -> None:
    """Clear the signed-in user from this browser session."""
    st.session_state.pop(SESSION_KEY, None)


def get_signed_in_user() -> User | None:
    """Return the signed-in user, or None when signed out or deactivated."""
    user_id = st.session_state.get(SESSION_KEY)
    if not user_id:
        return None
    user = get_user_by_id(int(user_id))
    if user is None or not user.is_active:
        st.session_state.pop(SESSION_KEY, None)
        return None
    return user


def has_role(user: User | None, *roles: str) -> bool:
    """Return True when the user has one of the given roles."""
    return user is not None and user.role in roles


def role_label(role: str) -> str:
    """Return a readable role name."""
    return ROLE_LABELS.get(role, role.title())
