"""The appearance setting: saved, loaded, and the window tests (theme_app_cases.py)."""
import pytest

import settings as settings_mod
import ui
import window_cases


def test_default_is_system(plat):
    assert settings_mod.load()["theme"] == "system"


@pytest.mark.parametrize("value", ["system", "light", "dark"])
def test_saved_and_loaded(plat, value):
    s = settings_mod.load()
    s["theme"] = value
    settings_mod.save(s)
    assert settings_mod.load()["theme"] == value


@pytest.mark.parametrize("value, key", [("light", "light"), ("dark", "dark"), ("system", "system"),
                                        (None, "system"), ("purple", "system"), (3, "system")])
def test_unknown_values_mean_system(value, key):
    assert ui.theme_key(value) == key


def test_window_applies_and_switches_the_theme():
    window_cases.run("theme_app_cases.py")
