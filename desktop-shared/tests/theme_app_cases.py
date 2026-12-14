"""The appearance setting in the real window: applied at startup, switched live.

Not collected on its own: test_theme.py runs this file in a separate Python
process, so the windows it opens can't affect the tests that come after.
"""
import tkinter as tk

import customtkinter as ctk
import pytest
from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import AppearanceModeTracker

import settings as settings_mod
import theme as T
import ui
import update_ui


class Recorder:
    """Stands in for the platform's title bar hook; notes when it was called."""

    def __init__(self):
        self.calls = []

    def __call__(self, app, dark):
        self.calls.append((dark, getattr(app, "_snip_started", False)))


@pytest.fixture
def make_app(sandbox, monkeypatch):
    """Builds the real window with the given saved theme (no menu bar, no network)."""
    monkeypatch.setattr(ui.App, "_start_menubar", lambda self: None)
    monkeypatch.setattr(ui.App, "_auto_update_check", lambda self: None)
    monkeypatch.setattr(ui.App, "_old_app_notice", lambda self: None)
    monkeypatch.setattr(update_ui.Updates, "start", lambda self: None)
    monkeypatch.setattr(ui.App, "_start_statistics", lambda self: None)
    apps = []
    hook = Recorder()

    def make(saved):
        from controller import Controller
        s = settings_mod.load()
        s["theme"] = saved
        settings_mod.save(s)
        monkeypatch.setattr(type(platform_current()), "on_appearance_changed", lambda self, app, dark: hook(app, dark))
        real_init = ctk.CTk.__init__

        def spy_init(self, *a, **kw):  # the mode in force when the window is created
            make.mode_at_window = ctk.get_appearance_mode()
            real_init(self, *a, **kw)

        monkeypatch.setattr(ctk.CTk, "__init__", spy_init)
        try:
            app = ui.App(Controller())
            app._snip_started = True
        except tk.TclError as e:
            pytest.skip(f"no display: {e}")
        app.attributes("-alpha", 0.0)
        apps.append(app)
        return app

    make.hook = hook
    yield make
    for app in apps:
        app.destroy()
    ctk.set_appearance_mode("System")


def platform_current():
    import platform_base
    return platform_base.current()


@pytest.mark.parametrize("saved, mode, index", [("dark", "Dark", 1), ("light", "Light", 0)])
def test_applied_at_startup_before_the_window_shows(make_app, saved, mode, index):
    ctk.set_appearance_mode("Light" if mode == "Dark" else "Dark")  # the opposite, to be sure
    app = make_app(saved)
    assert make_app.mode_at_window == mode  # set before the window exists
    assert ctk.get_appearance_mode() == mode
    # the title bar (Windows) and dialogs (Mac) were themed during startup, not later
    assert make_app.hook.calls[0] == (mode == "Dark", False)
    app.update()
    assert app.cget("bg") == T.BG[index]
    assert app.theme_seg.get() == mode


def test_switching_applies_at_once_and_is_saved(make_app):
    app = make_app("dark")
    make_app.hook.calls.clear()
    app.set_theme("light")
    app.update()
    assert ctk.get_appearance_mode() == "Light"
    assert settings_mod.load()["theme"] == "light"
    assert app.cget("bg") == T.BG[0]
    assert app.theme_seg.get() == "Light"
    assert make_app.hook.calls == [(False, make_app.hook.calls[0][1])]  # the title bar follows too
    app._on_theme("Dark")  # the Settings control
    assert settings_mod.load()["theme"] == "dark" and ctk.get_appearance_mode() == "Dark"
    assert app.theme_seg.get() == "Dark" and make_app.hook.calls[-1][0] is True


def test_theme_is_a_settings_row_not_a_sidebar_button(make_app):
    import widgets as W
    app = make_app("system")
    side = app._nav["Dashboard"].master
    assert not any(isinstance(w, W.IconButton) for w in descendants(side))  # no theme button
    settings = list(descendants(app._scrollers["Settings"]))
    sections = [w._text for w in settings if isinstance(w, W.TrackedLabel)]
    assert sections[:2] == ["General", "Appearance"]
    titles = [w.cget("text") for w in settings if isinstance(w, ctk.CTkLabel)]
    assert "Theme" in titles
    for label, key in (("Light", "light"), ("Dark", "dark"), ("System", "system")):
        app._on_theme(label)  # what the segmented control calls
        assert settings_mod.load()["theme"] == key and app.theme_seg.get() == label


def descendants(w):
    for c in w.winfo_children():
        yield c
        yield from descendants(c)


def test_system_follows_the_os_live(make_app, monkeypatch):
    app = make_app("system")
    for os_mode, index in (("Dark", 1), ("Light", 0), ("Dark", 1)):
        monkeypatch.setattr(AppearanceModeTracker, "detect_appearance_mode", staticmethod(lambda m=os_mode: int(m == "Dark")))
        AppearanceModeTracker.update()  # what CustomTkinter's 30 ms loop does
        app.update()
        assert ctk.get_appearance_mode() == os_mode
        assert app.cget("bg") == T.BG[index]
        assert make_app.hook.calls[-1][0] is (os_mode == "Dark")
    assert settings_mod.load()["theme"] == "system"  # following the OS changes nothing saved


def test_a_choice_ignores_the_os(make_app, monkeypatch):
    app = make_app("light")
    monkeypatch.setattr(AppearanceModeTracker, "detect_appearance_mode", staticmethod(lambda: 1))
    AppearanceModeTracker.update()
    app.update()
    assert ctk.get_appearance_mode() == "Light" and app.cget("bg") == T.BG[0]
