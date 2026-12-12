#!/usr/bin/env python3
"""
app-theme-screenshots.py: every page of the desktop app, the quick panel and the
dialogs, in light and dark, switching live (no restart).

    desktop-mac/.venv/bin/python design/app-theme-screenshots.py [out folder]

macOS only (it photographs the screen with `screencapture`, so leave the
window alone while it runs). Uses a temporary home folder, a copy of a hosts
file and made-up statistics, so nothing of yours is read or changed.

Order: settings.json says "dark", so the app starts dark (checks the startup
path); then Light and Dark are chosen live with App.set_theme().
Writes <out>/<mode>-<screen>.png (default: screenshots/theme/app/).
"""
from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "screenshots" / "theme" / "app"
OUT.mkdir(parents=True, exist_ok=True)

home = Path(tempfile.mkdtemp(prefix="snip-theme-"))
(home / "etc").mkdir()
(home / "etc" / "hosts").write_text("127.0.0.1 localhost\n")
os.environ["HOME"] = str(home)
os.environ["SNIP_HOSTS"] = str(home / "etc" / "hosts")
sys.path[:0] = [str(ROOT / "desktop-shared"), str(ROOT / "desktop-mac")]

import platform_base  # noqa: E402
from platform_mac import MacPlatform  # noqa: E402

platform_base.install(MacPlatform())
import settings  # noqa: E402

s = settings.load()
s["theme"] = "dark"
settings.save(s)

import customtkinter as ctk  # noqa: E402
import stats_ui  # noqa: E402
import ui  # noqa: E402
import update_ui  # noqa: E402
import updater  # noqa: E402
from controller import Controller  # noqa: E402

# No menu bar icon, update checks or notices while photographing.
ui.App._start_menubar = lambda self: None
ui.App._auto_update_check = lambda self: None
ui.App._old_app_notice = lambda self: None
update_ui.Updates.start = lambda self: None

ctrl = Controller()
rnd = random.Random(7)
db = ctrl.stats
now = db.now()
for h in range(60 * 24, 0, -3):
    db.record(dns={f"ads{rnd.randint(1, 25)}.example.com": rnd.randint(1, 12)},
              chrome={f"tracker{rnd.randint(1, 8)}.example.net": rnd.randint(0, 5)},
              protected_seconds=3600, when=now - timedelta(hours=h))

app = ui.App(ctrl)
app.geometry("920x640+60+60")
app.attributes("-topmost", True)
startup_mode = ctk.get_appearance_mode()


def shot(win, name: str, mode: str, top=None) -> None:
    win.lift()
    if top is not None:  # e.g. the tooltip, which belongs above the window
        top.lift()
    win.update()
    win.after(350)
    win.update()
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    path = OUT / f"{mode}-{name}.png"
    subprocess.run(["screencapture", "-x", "-o", f"-R{x},{y},{w},{h}", str(path)], check=True)
    print("wrote", path.relative_to(ROOT) if path.is_relative_to(ROOT) else path, flush=True)


def scroll(page: str, where: float) -> None:
    scroller = app._scrollers.get(page)
    if scroller is not None:
        scroller._parent_canvas.yview_moveto(where)


def screens(mode: str) -> None:
    for page in app.PAGES:
        app.show_page(page)
        scroll(page, 0)
        shot(app, page.lower(), mode)
        if page in app.SCROLLING:
            scroll(page, 1)
            shot(app, f"{page.lower()}-end", mode)
            scroll(page, 0)
    app.show_page("Dashboard")
    app.attributes("-topmost", False)  # macOS keeps a tooltip under an always-on-top window
    app.lift()
    app.focus_force()
    app.update()
    app.theme_tip.show()
    shot(app, "sidebar-tooltip", mode, top=app.theme_tip._win)
    app.theme_tip.hide()
    app.toggle_panel()
    shot(app.panel, "quick-panel", mode)
    app.panel.close()
    app.attributes("-topmost", False)  # the dialogs go above it
    d = stats_ui.ResetDialog(app, db.lifetime(), lambda: None)
    d.attributes("-topmost", True)
    shot(d, "reset-dialog", mode)
    d.destroy()
    r = updater.Release("1.6.0", "## What's new\n- Light and dark themes, or follow the system\n- A quicker way "
                        "to switch: the sun and moon button in the sidebar\n")
    d = update_ui.NotesDialog(app, r, lambda: None)
    d.attributes("-topmost", True)
    shot(d, "notes-dialog", mode)
    d.destroy()
    app.attributes("-topmost", True)


def run() -> None:
    print(f"started in {startup_mode} (settings.json says dark)", flush=True)
    assert startup_mode == "Dark"
    screens("startup-dark")
    app.set_theme("light")
    assert ctk.get_appearance_mode() == "Light" and settings.load()["theme"] == "light"
    screens("light")
    app.set_theme("dark")
    screens("dark")
    app.destroy()
    os._exit(0)  # the statistics recorder thread


app.after(1200, run)
app.mainloop()
