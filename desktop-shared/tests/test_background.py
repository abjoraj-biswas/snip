"""Closing the window keeps Snip running in the menu bar / tray (the window
tests are in background_app_cases.py)."""
import settings as settings_mod
import window_cases


def test_the_notice_has_not_been_shown_by_default(plat):
    assert settings_mod.load()["background_notice_shown"] is False


def test_closing_hides_and_reopening_shows():
    window_cases.run("background_app_cases.py")
