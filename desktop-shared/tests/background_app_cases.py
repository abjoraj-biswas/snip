"""Closing the window keeps Snip running, like Adobe Creative Cloud.

Not collected on its own: test_background.py runs this file in a separate
Python process (see window_cases.py).
"""
import tkinter as tk

import pytest

import settings as settings_mod
import ui
import update_ui


class FakeBar:
    """Stands in for the menu bar / tray icon."""

    def __init__(self):
        self.stopped = False

    def stop(self):
        self.stopped = True

    def refresh(self):
        pass


@pytest.fixture
def make_app(sandbox, monkeypatch):
    """The real window, with a fake menu bar icon and a record of Dock changes."""
    import platform_base
    dock = []
    monkeypatch.setattr(type(platform_base.current()), "show_in_dock",
                        lambda self, app, shown: dock.append(shown))
    monkeypatch.setattr(ui.App, "_auto_update_check", lambda self: None)
    monkeypatch.setattr(ui.App, "_old_app_notice", lambda self: None)
    monkeypatch.setattr(update_ui.Updates, "start", lambda self: None)
    monkeypatch.setattr(ui.App, "_start_statistics", lambda self: None)
    apps = []

    def make(menubar=True, start_hidden=False):
        from controller import Controller

        def start(self):
            self.menubar = FakeBar() if menubar else None

        monkeypatch.setattr(ui.App, "_start_menubar", start)
        try:
            app = ui.App(Controller(), start_hidden=start_hidden)
        except tk.TclError as e:
            pytest.skip(f"no display: {e}")
        app.attributes("-alpha", 0.0)
        app.update()
        apps.append(app)
        return app

    make.dock = dock
    yield make
    for app in apps:
        try:
            app.destroy()
        except tk.TclError:
            pass  # quit_app destroyed it already


def shown(app) -> bool:
    return app.state() != "withdrawn"


def gone(app) -> bool:
    """quit_app destroyed the window (and its Tcl interpreter)."""
    try:
        return not app.winfo_exists()
    except tk.TclError:
        return True


def test_closing_hides_the_window_and_the_dock_icon(make_app):
    app = make_app()
    assert shown(app)
    app.tk.call(app.protocol("WM_DELETE_WINDOW"))  # the red close button / X
    app.update()
    assert not shown(app)
    assert make_app.dock[-1] is False
    assert app.winfo_exists() and not app.menubar.stopped  # still running


def test_the_notice_comes_once_and_is_remembered(make_app):
    app = make_app()
    app.hide_window()
    app.after(400)
    app.update()
    assert app.notice is not None and app.notice.winfo_exists()
    assert "still running in the" in app.notice.label.cget("text")
    assert settings_mod.load()["background_notice_shown"] is True
    first = app.notice
    first.close()
    app.show_window()
    app.hide_window()
    app.after(400)
    app.update()
    assert app.notice is first  # no second notice


def test_reopening_brings_the_window_and_the_dock_icon_back(make_app):
    app = make_app()
    app.hide_window()
    app.show_window()  # menu bar "Open Snip", the Dock, a second launch, Applications
    app.update()
    assert shown(app)
    assert make_app.dock[-2:] == [False, True]


def test_closing_twice_changes_nothing(make_app):
    app = make_app()
    app.hide_window()
    n = len(make_app.dock)
    app.hide_window()
    assert len(make_app.dock) == n


def test_open_at_login_starts_hidden_without_a_dock_icon(make_app):
    app = make_app(start_hidden=True)
    assert not shown(app)
    assert make_app.dock and make_app.dock[0] is False  # straight to the menu bar


def test_start_hidden_without_a_menu_bar_icon_shows_the_window(make_app):
    app = make_app(menubar=False, start_hidden=True)
    assert shown(app) and make_app.dock[-1] is True


# Last: after quit_app has destroyed a window, Tk can't make a new one in the
# same process (a real quit ends the process).
def test_without_a_menu_bar_icon_closing_quits(make_app):
    app = make_app(menubar=False)
    app.hide_window()
    assert gone(app)


def test_quitting_stops_the_background_extras(make_app):
    app = make_app()
    bar = app.menubar
    app.quit_app()
    assert bar.stopped and gone(app)
