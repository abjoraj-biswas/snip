"""The appearance setting: saved, loaded, and the window tests (theme_app_cases.py)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

import settings as settings_mod
import ui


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
    """theme_app_cases.py in its own process: the windows it opens stay there."""
    here = Path(__file__).parent
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(here / "theme_app_cases.py")],
                         cwd=here.parents[1], capture_output=True, text=True, timeout=300,
                         env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    tail = (run.stdout + run.stderr)[-3000:]
    if run.returncode == 0 and " passed" not in run.stdout:  # every case skipped
        pytest.skip(f"no display for the window tests:\n{tail}")
    assert run.returncode == 0, tail
