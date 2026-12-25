"""Tests for the offline English/Hindi/Marathi interface translations."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from utils.i18n import DEFAULT_LANGUAGE, LANGUAGES, TRANSLATIONS, t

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
    assert [tab.label for tab in at.tabs] == [
        "Log in",
        "Register as donor",
        "Register as NGO",
    ]
    selector = at.sidebar.selectbox(key="ui_language_selector")
    assert selector.value == LANGUAGES["en"]

    selector.set_value(LANGUAGES["hi"]).run()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == [
        "लॉग इन करें",
        "दानदाता के रूप में पंजीकरण",
        "NGO के रूप में पंजीकरण",
    ]
    assert "AI-संचालित" in at.subheader[0].value

    at.sidebar.selectbox(key="ui_language_selector").set_value(LANGUAGES["mr"]).run()
    assert not at.exception
    assert "लॉग इन करा" in [tab.label for tab in at.tabs]
    assert "AI-आधारित" in at.subheader[0].value

    at.sidebar.selectbox(key="ui_language_selector").set_value(LANGUAGES["en"]).run()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == [
        "Log in",
        "Register as donor",
        "Register as NGO",
    ]
