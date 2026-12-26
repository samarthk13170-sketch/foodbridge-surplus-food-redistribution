"""Tests for the offline English/Hindi/Marathi interface translations."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

import pytest

from database.seed import seed_admin
from services.admin_service import approve_ngo
from services.auth_service import register_donor, register_ngo
from tests.conftest import donor_kwargs, make_test_email, ngo_kwargs
from utils.i18n import DEFAULT_LANGUAGE, LANGUAGES, TRANSLATIONS, t, tf

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_supported_languages_are_english_hindi_marathi():
    assert list(LANGUAGES) == ["en", "hi", "mr"]
    assert DEFAULT_LANGUAGE == "en"
    assert LANGUAGES["hi"] == "हिन्दी"
    assert LANGUAGES["mr"] == "मराठी"


def test_english_returns_the_same_text():
    assert t("Log in", "en") == "Log in"
    assert t("Notifications", "en") == "Notifications"


def test_hindi_and_marathi_translations():
    assert t("Log in", "hi") == "लॉग इन करें"
    assert t("Log in", "mr") == "लॉग इन करा"
    assert t("Notifications", "hi") == "सूचनाएँ"
    assert t("Notifications", "mr") == "सूचना"
    assert t("Map", "mr") == "नकाशा"


def test_unknown_text_falls_back_to_english():
    assert t("Some untranslated label", "hi") == "Some untranslated label"
    assert t("Some untranslated label", "mr") == "Some untranslated label"
    assert t("", "hi") == ""


def test_every_translation_entry_has_hindi_and_marathi_text():
    assert len(TRANSLATIONS) > 100
    for english, values in TRANSLATIONS.items():
        assert values.get("hi"), f"Missing Hindi text for {english!r}"
        assert values.get("mr"), f"Missing Marathi text for {english!r}"


def test_signed_out_page_language_switch_works_without_database():
    at = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    assert not at.exception
    assert "FoodBridge" in at.title[0].value
    assert len(at.sidebar.selectbox) == 0
    selector = at.selectbox(key="ui_language_selector")
    assert selector.value == LANGUAGES["en"]

    at.text_input(key="login_email").set_value("keep@example.com").run()
    # Language switching in auth mode selector
    auth_mode = at.segmented_control(key="auth_mode")
    assert auth_mode.options == [t("Log in"), t("Register as donor"), t("Register as NGO"), t("Administrator")]

    selector = at.selectbox(key="ui_language_selector")
    selector.set_value(LANGUAGES["hi"]).run()
    assert not at.exception
    auth_mode = at.segmented_control(key="auth_mode")
    assert auth_mode.options == [t("Log in", "hi"), t("Register as donor", "hi"), t("Register as NGO", "hi"), t("Administrator", "hi")]

    assert any(t("Turn Surplus Food Into Meals. Make Every Meal Count.", "hi") in m.value for m in at.markdown)
    assert at.text_input(key="login_email").value == "keep@example.com"

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["mr"]).run()
    assert not at.exception
    auth_mode = at.segmented_control(key="auth_mode")
    assert auth_mode.options == [t("Log in", "mr"), t("Register as donor", "mr"), t("Register as NGO", "mr"), t("Administrator", "mr")]

    assert at.text_input(key="login_email").value == "keep@example.com"

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["en"]).run()
    assert not at.exception
    auth_mode = at.segmented_control(key="auth_mode")
    assert auth_mode.options == [t("Log in"), t("Register as donor"), t("Register as NGO"), t("Administrator")]

    assert at.text_input(key="login_email").value == "keep@example.com"

def test_tf_translates_template_and_preserves_dynamic_values():
    assert (
        tf(
            "{field} must be between {low:g} and {high:g}.",
            "hi",
            field="Latitude",
            low=-90.0,
            high=90.0,
        )
        == "Latitude -90 और 90 के बीच होना चाहिए।"
    )
    assert (
        tf(
            "Quantity cannot be less than the quantity already allocated ({allocated}).",
            "mr",
            allocated="12.50",
        )
        == "प्रमाण आधीच वाटप केलेल्या प्रमाणापेक्षा (12.50) कमी असू शकत नाही."
    )
    assert (
        tf("{field} is required.", "en", field="Quantity")
        == "Quantity is required."
    )
    # A broken translated template falls back to the English template.
    assert tf("Broken {missing} template", "hi") == "Broken {missing} template"


@pytest.mark.parametrize(
    ("language", "password_msg", "category_msg", "latitude_msg", "reason_prefix"),
    [
        (
            "en",
            "Password must be at least 8 characters long.",
            "Select a valid food category filter.",
            "Latitude must be between -90 and 90.",
            "Distance:",
        ),
        (
            "hi",
            "पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।",
            "मान्य भोजन श्रेणी फ़िल्टर चुनें।",
            "अक्षांश -90 और 90 के बीच होना चाहिए।",
            "दूरी:",
        ),
        (
            "mr",
            "पासवर्ड किमान 8 अक्षरांचा असणे आवश्यक आहे.",
            "वैध अन्न श्रेणी फिल्टर निवडा.",
            "अक्षांश -90 आणि 90 दरम्यान असणे आवश्यक आहे.",
            "अंतर:",
        ),
    ],
)
def test_dynamic_errors_and_matching_reasons_in_all_languages(
    monkeypatch, language, password_msg, category_msg, latitude_msg, reason_prefix
):
    import utils.i18n as i18n

    monkeypatch.setattr(i18n, "get_language", lambda: language)

    from algorithms.distance import DistanceValidationError, validate_coordinates
    from algorithms.matching import MatchInfeasibleError, score_pair
    from services.admin_service import AdminValidationError, reject_ngo
    from services.auth_service import ValidationError, validate_password
    from services.donation_service import (
        DonationValidationError,
        _parse_quantity,
        prepare_image,
    )
    from services.matching_service import (
        MatchingValidationError,
        find_matching_donations,
    )
    from services.notification_service import (
        NotificationValidationError,
        create_notification,
    )

    with pytest.raises(ValidationError) as exc:
        validate_password("short")
    assert str(exc.value) == password_msg

    with pytest.raises(MatchingValidationError) as exc:
        find_matching_donations(1, category="invalid")
    assert str(exc.value) == category_msg

    with pytest.raises(MatchingValidationError) as exc:
        find_matching_donations(1, limit=0)
    assert str(exc.value) == t(
        "Limit must be a whole number between 1 and {max_limit}.", language
    ).format(max_limit=200)
    assert "200" in str(exc.value)

    with pytest.raises(DistanceValidationError) as exc:
        validate_coordinates(100, 0)
    assert str(exc.value) == latitude_msg

    with pytest.raises(DonationValidationError) as exc:
        _parse_quantity("abc", "Quantity")
    assert str(exc.value).startswith(t("Quantity", language))
    if language != "en":
        assert "Quantity must be" not in str(exc.value)

    with pytest.raises(DonationValidationError) as exc:
        prepare_image(b"", None)
    assert str(exc.value) == t("The uploaded image file is empty.", language)

    with pytest.raises(AdminValidationError) as exc:
        reject_ngo(1, 1, "x")
    assert str(exc.value) == t(
        "Rejection reason must be at least 3 characters.", language
    )
    assert "3" in str(exc.value)

    with pytest.raises(NotificationValidationError) as exc:
        create_notification(
            user_id=0, title="", message="", notification_type="bad"
        )
    assert str(exc.value) == t(
        "notification_type must be one of {types}", language
    ).format(
        types=(
            "info",
            "donation",
            "allocation",
            "pickup",
            "verification",
            "expiry",
            "system",
        )
    )
    assert "info" in str(exc.value)

    kwargs = dict(
        ngo_latitude=18.5308,
        ngo_longitude=73.8478,
        service_area_km=25.0,
        open_capacity_portions=100.0,
        pickup_latitude=18.5204,
        pickup_longitude=73.8567,
        minutes_left=60.0,
        portions_needed=50.0,
    )
    result = score_pair(**kwargs)
    assert len(result.reasons) == 4
    assert result.reasons[0].startswith(reason_prefix)
    assert f"{result.distance_km:.1f}" in result.reasons[0]
    assert f"{result.travel_minutes:.0f}" in result.reasons[0]
    assert "25" in result.reasons[0]
    assert "30" in result.reasons[0]
    assert "1.0" in result.reasons[1]
    assert "24" in result.reasons[1]
    assert "100.0" in result.reasons[2]
    assert "50.0" in result.reasons[2]
    assert f"{result.priority_score:.1f}" in result.reasons[3]
    if language == "en":
        assert result.reasons[0] == (
            f"Distance: {result.distance_km:.1f} km of 25 km service area; "
            f"estimated travel {result.travel_minutes:.0f} minutes at 30 km/h "
            "straight-line."
        )
    else:
        assert "Distance:" not in result.reasons[0]
        assert "Urgency:" not in result.reasons[1]
        assert "Capacity:" not in result.reasons[2]
        assert "Priority:" not in result.reasons[3]

    missing = score_pair(**{**kwargs, "open_capacity_portions": None})
    missing_text = t(
        "Capacity: portion data is missing or invalid; capacity score is "
        "not available and counts as 0 points.",
        language,
    )
    assert missing.reasons[2] == missing_text
    assert f"{missing.priority_score:.1f}" in missing.reasons[3]

    with pytest.raises(MatchInfeasibleError) as exc:
        score_pair(**{**kwargs, "minutes_left": 0})
    assert str(exc.value) == t(
        "Donation has passed its last consumption time.", language
    )


def _dashboard_app_for(user) -> AppTest:
    at = AppTest.from_file(str(APP_PATH), default_timeout=60)
    at.session_state["auth_user_id"] = user.id
    return at


def _admin_account(test_accounts):
    email = make_test_email("i18nadmin")
    test_accounts.append(email)
    admin, _ = seed_admin(email, "I18N Admin", "AdminPass123")
    return admin


def test_donor_dashboard_header_selector_switches_all_languages(test_accounts):
    email = make_test_email("i18ndonor")
    test_accounts.append(email)
    donor = register_donor(**donor_kwargs(email))

    at = _dashboard_app_for(donor).run()
    assert not at.exception
    assert "FoodBridge" in at.title[0].value
    assert len(at.sidebar.selectbox) == 0
    assert at.selectbox(key="ui_language_selector").value == LANGUAGES["en"]
    assert "Create donation" in [tab.label for tab in at.tabs]

    at.text_input(key="don_food_name").set_value("Keep me").run()

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["hi"]).run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "दान बनाएँ" in tab_labels
    assert "मेरे दान" in tab_labels
    assert at.text_input(key="don_food_name").value == "Keep me"

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["mr"]).run()
    assert not at.exception
    tab_labels = [tab.label for tab in at.tabs]
    assert "देणगी तयार करा" in tab_labels
    assert "माझ्या देणग्या" in tab_labels
    assert at.text_input(key="don_food_name").value == "Keep me"

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["en"]).run()
    assert not at.exception
    assert "Create donation" in [tab.label for tab in at.tabs]
    assert at.text_input(key="don_food_name").value == "Keep me"


def test_ngo_dashboard_header_selector_switches_all_languages(test_accounts):
    admin = _admin_account(test_accounts)
    email = make_test_email("i18nngo")
    test_accounts.append(email)
    ngo = register_ngo(**ngo_kwargs(email))
    approve_ngo(admin.id, ngo.id)

    at = _dashboard_app_for(ngo).run()
    assert not at.exception
    assert "FoodBridge" in at.title[0].value
    assert len(at.sidebar.selectbox) == 0
    assert at.selectbox(key="ui_language_selector").value == LANGUAGES["en"]
    for label in ("Dashboard", "Available donations", "My allocations", "Profile"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["hi"]).run()
    assert not at.exception
    for label in ("डैशबोर्ड", "उपलब्ध दान", "मेरे आवंटन", "प्रोफ़ाइल"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["mr"]).run()
    assert not at.exception
    for label in ("डॅशबोर्ड", "उपलब्ध देणगी", "माझे वाटप", "प्रोफाइल"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["en"]).run()
    assert not at.exception
    assert "Available donations" in [tab.label for tab in at.tabs]


def test_admin_dashboard_header_selector_switches_all_languages(test_accounts):
    admin = _admin_account(test_accounts)

    at = _dashboard_app_for(admin).run()
    assert not at.exception
    assert "FoodBridge" in at.title[0].value
    assert len(at.sidebar.selectbox) == 0
    assert at.selectbox(key="ui_language_selector").value == LANGUAGES["en"]
    for label in ("Overview", "NGO verification", "Users", "Donations", "Allocations"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["hi"]).run()
    assert not at.exception
    assert "प्रशासक डैशबोर्ड" in [s.value for s in at.subheader]
    for label in ("अवलोकन", "NGO सत्यापन", "उपयोगकर्ता", "दान", "आवंटन"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["mr"]).run()
    assert not at.exception
    assert "प्रशासक डॅशबोर्ड" in [s.value for s in at.subheader]
    for label in ("आढावा", "NGO पडताळणी", "वापरकर्ते", "देणगी", "वाटप"):
        assert label in [tab.label for tab in at.tabs]

    at.selectbox(key="ui_language_selector").set_value(LANGUAGES["en"]).run()
    assert not at.exception
    assert "Overview" in [tab.label for tab in at.tabs]
