"""Closing the window: Snip leaves the Dock (and Cmd+Tab) but keeps running."""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import platform_mac

HERE = Path(__file__).resolve().parents[1]


class FakeApp:
    def __init__(self):
        self.commands, self.bindings = {}, {}
        self.hidden = self.shown = 0

    def createcommand(self, name, fn):
        self.commands[name] = fn

    def bind(self, seq, fn):
        self.bindings[seq] = fn

    def hide_window(self):
        self.hidden += 1

    def show_window(self):
        self.shown += 1

    def quit_app(self):
        pass


def test_cmd_w_hides_and_the_dock_or_a_new_launch_shows(mac):
    app = FakeApp()
    mac.setup_window(app)
    app.bindings["<Command-w>"](None)
    assert app.hidden == 1
    assert app.commands["tk::mac::ReopenApplication"] == app.show_window  # Dock icon, Applications, Launchpad
    assert app.commands["tk::mac::Quit"] == app.quit_app  # Cmd+Q, Snip > Quit


def test_no_lsuielement_so_the_dock_icon_can_show():
    spec = (HERE / "Snip.spec").read_text()
    assert "LSUIElement" not in spec


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_the_dock_icon_goes_and_comes_back():
    """With real AppKit, in its own process: Accessory (menu bar only) while
    hidden, Regular (Dock icon, Cmd+Tab) while shown, as macOS itself reports."""
    script = textwrap.dedent(f"""
        import os, subprocess, sys
        sys.path[:0] = [{str(HERE)!r}, {str(HERE.parent / "desktop-shared")!r}]
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError:
            print("NO DISPLAY"); sys.exit(0)
        root.attributes("-alpha", 0.0)
        from platform_mac import MacPlatform
        def kind():
            out = subprocess.run(["lsappinfo", "info", "-only", "ApplicationType", str(os.getpid())],
                                 capture_output=True, text=True).stdout
            return "UIElement" if "UIElement" in out else "Foreground" if "Foreground" in out else out
        p = MacPlatform()
        p.show_in_dock(root, False); root.update()
        print("hidden", kind())
        p.show_in_dock(root, True); root.update()
        print("shown", kind())
        root.destroy()
    """)
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60,
                         env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}).stdout
    if "NO DISPLAY" in out:
        pytest.skip("no display")
    assert "hidden UIElement" in out and "shown Foreground" in out, out
