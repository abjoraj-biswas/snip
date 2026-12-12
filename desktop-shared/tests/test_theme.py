"""The appearance setting: saved, loaded, and the window tests (theme_app_cases.py)."""
import os
import signal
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
    """theme_app_cases.py in its own process: the windows it opens stay there.
    If it hangs, every thread's stack is printed (faulthandler) and it fails."""
    here = Path(__file__).parent
    proc = subprocess.Popen(
        [sys.executable, "-X", "faulthandler", "-m", "pytest", "-v", "-s", "-p", "no:cacheprovider",
         str(here / "theme_app_cases.py")],
        cwd=here.parents[1], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        out, _ = proc.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        if hasattr(signal, "SIGABRT") and sys.platform != "win32":
            proc.send_signal(signal.SIGABRT)  # faulthandler prints all stacks
        else:
            proc.kill()
        out, _ = proc.communicate()
        pytest.fail(f"the window tests hung:\n{out[-8000:]}")
    if proc.returncode == 0 and " passed" not in out:  # every case skipped
        pytest.skip(f"no display for the window tests:\n{out[-3000:]}")
    assert proc.returncode == 0, out[-6000:]
