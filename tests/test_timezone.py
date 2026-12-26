"""Targeted tests for IST input, UTC storage and IST display conversions."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from services.donation_service import DonationValidationError, _to_utc as donation_to_utc
from utils.time_utils import format_ist, to_24_hour, to_ist_naive, to_utc


def test_naive_ist_midnight_crosses_utc_date_boundary():
    # 12:00 AM IST on 1 Jan 2026 is 18:30 UTC on 31 Dec 2025.
    result = to_utc(datetime(2026, 1, 1, 0, 0))
    assert result == datetime(2025, 12, 31, 18, 30, tzinfo=timezone.utc)
    assert result.tzinfo == timezone.utc


def test_naive_ist_noon_and_late_evening_convert_correctly():
    # 12:00 PM IST is 06:30 UTC on the same date.
    noon = to_utc(datetime(2026, 1, 1, 12, 0))
    assert noon == datetime(2026, 1, 1, 6, 30, tzinfo=timezone.utc)

    # 11:59 PM IST is 18:29 UTC on the same date.
    late = to_utc(datetime(2026, 1, 1, 23, 59))
    assert late == datetime(2026, 1, 1, 18, 29, tzinfo=timezone.utc)

    # 00:01 IST is 18:31 UTC on the previous date.
    early = to_utc(datetime(2026, 1, 1, 0, 1))
    assert early == datetime(2025, 12, 31, 18, 31, tzinfo=timezone.utc)


def test_twelve_hour_clock_conversion():
    assert to_24_hour(12, "AM") == 0
    assert to_24_hour(12, "PM") == 12
    assert to_24_hour(1, "AM") == 1
    assert to_24_hour(1, "PM") == 13
    assert to_24_hour(11, "PM") == 23


def test_aware_datetimes_keep_their_meaning():
    from utils.time_utils import IST

    # An aware IST datetime converts the same way as a naive IST datetime.
    aware_ist = datetime(2026, 1, 1, 0, 0, tzinfo=IST)
    assert to_utc(aware_ist) == datetime(
        2025, 12, 31, 18, 30, tzinfo=timezone.utc
    )
    # An aware UTC datetime is returned unchanged.
    aware_utc = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    assert to_utc(aware_utc) == aware_utc


def test_display_and_form_values_use_ist():
    stored = datetime(2025, 12, 31, 18, 30, tzinfo=timezone.utc)
    assert to_ist_naive(stored) == datetime(2026, 1, 1, 0, 0)
    assert format_ist(stored) == "01 Jan 2026, 12:00 AM"

    noon_utc = datetime(2026, 1, 1, 6, 30, tzinfo=timezone.utc)
    assert to_ist_naive(noon_utc) == datetime(2026, 1, 1, 12, 0)
    assert format_ist(noon_utc) == "01 Jan 2026, 12:00 PM"
    assert format_ist(None) == "-"
    assert to_ist_naive(None) is None


def test_donation_service_treats_naive_values_as_ist():
    value = donation_to_utc(datetime(2026, 1, 1, 0, 0), "Preparation time")
    assert value == datetime(2025, 12, 31, 18, 30, tzinfo=timezone.utc)

    with pytest.raises(DonationValidationError):
        donation_to_utc(None, "Preparation time")
    with pytest.raises(DonationValidationError):
        donation_to_utc("2026-01-01 00:00", "Preparation time")
