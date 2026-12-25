#!/usr/bin/env python3
"""Phantom Forge IDE - native GTK4 + WebKitGTK 6.0 Wayland window.

A borderless desktop wrapper that loads the Phantom Forge IDE UI from a
loopback backend and installs the launcher session token as an HttpOnly
cookie before the UI loads. Navigation outside the loopback origin is
blocked. F11 toggles fullscreen; Ctrl+Q quits cleanly.
"""
import os
import sys
from urllib.parse import urlparse

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")
gi.require_version("Soup", "3.0")

from gi.repository import Gtk, WebKit, Gdk, Gio, Soup  # noqa: E402

APPLICATION_ID = "local.phantom.ide"
DEFAULT_URL = "http://127.0.0.1:4317"
DARK_BG = "#08080a"
SESSION_COOKIE_NAME = "phantom_session"


def is_loopback_uri(uri):
    """Return True only for http(s)/ws(s) URIs whose host is loopback."""
    if not uri:
        return False
    try:
        parsed = urlparse(uri)
    except Exception:
        return False
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if scheme not in ("http", "https", "ws", "wss"):
        return False
    if host not in ("127.0.0.1", "localhost", "::1"):
        return False
    return True


class PhantomWindow(Gtk.ApplicationWindow):
    def __init__(self, app, url):
        super().__init__(application=app)
        self.set_title("Phantom Forge IDE")
        self.set_default_size(1440, 900)
        # Borderless: drop OS window decorations.
        self.set_decorated(False)

        # Dark canvas background #08080a for the window and web view.
        css = b"""
        window { background: #08080a; }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        rgba = Gdk.RGBA()
        rgba.parse(DARK_BG)

        self.webview = WebKit.WebView()
        self.webview.set_background_color(rgba)
        self.webview.set_size_request(1440, 900)

        # Install the session cookie before any navigation occurs.
        self._install_session_cookie()

        # Restrict navigation and new windows to the loopback origin.
        self.webview.connect("decide-policy", self._on_decide_policy)

        self.webview.load_uri(url)
        self.set_child(self.webview)

        # Quit the application (and therefore this process) when the window
        # is closed by the window manager.
        self.connect("close-request", lambda *_: (app.quit(), True)[1])

    # ------------------------------------------------------------------
    # Session cookie
    # ------------------------------------------------------------------
    def _install_session_cookie(self):
        token = os.environ.get("PHANTOM_SESSION_TOKEN")
        if not token:
            return
        cookie_manager = self.webview.get_cookie_manager()
        if cookie_manager is None:
            return
        cookie = Soup.Cookie.new(
            SESSION_COOKIE_NAME, token, "127.0.0.1", "/", 0
        )
        cookie.http_only = True
        cookie.secure = False  # loopback HTTP, not HTTPS
        try:
            cookie.same_site_policy = Soup.SameSitePolicy.STRICT_MODE
        except Exception:
            pass

        def on_added(source, result, *args):  # noqa: ARG001
            try:
                source.add_cookie_finish(result)
            except Exception:
                pass

        cookie_manager.add_cookie(cookie, None, on_added, None)

    # ------------------------------------------------------------------
    # Navigation policy: only loopback origin, no file:///remote schemes.
    # ------------------------------------------------------------------
    def _on_decide_policy(self, webview, decision, decision_type):  # noqa: ARG002
        if decision_type in (
            WebKit.PolicyDecisionType.NAVIGATION_ACTION,
            WebKit.PolicyDecisionType.NEW_WINDOW_ACTION,
        ):
            try:
                nav_action = decision.get_navigation_action()
                request = nav_action.get_request()
                uri = request.get_uri()
            except Exception:
                uri = None
            if uri and not is_loopback_uri(uri):
                decision.ignore()
                return True
        decision.use()
        return True


class PhantomApp(Gtk.Application):
    def __init__(self):
        self.url = os.environ.get("PHANTOM_URL", DEFAULT_URL)
        self.window = None
        super().__init__(
            application_id=APPLICATION_ID,
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # Global accelerators: Ctrl+Q quits, F11 toggles fullscreen.
        self.set_accels_for_action("app.quit", ["<Primary>q"])
        self.set_accels_for_action("win.toggle-fullscreen", ["F11"])
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *a: self.quit())
        self.add_action(quit_action)
        fs_action = Gio.SimpleAction.new("toggle-fullscreen", None)
        fs_action.connect("activate", self._toggle_fullscreen)
        self.add_action(fs_action)

    def do_activate(self):
        if self.window is None:
            self.window = PhantomWindow(self, self.url)
        self.window.present()

    def _toggle_fullscreen(self, action, parameter):  # noqa: ARG002
        win = self.window
        if win is None:
            return
        if win.is_fullscreen():
            win.unfullscreen()
        else:
            win.fullscreen()


def main():
    app = PhantomApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
