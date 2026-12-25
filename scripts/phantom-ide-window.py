#!/usr/bin/env python3
"""Phantom Forge IDE - native GTK4 + WebKitGTK 6.0 Wayland window."""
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
    return host in ("127.0.0.1", "localhost", "::1")


class PhantomWindow(Gtk.ApplicationWindow):
    def __init__(self, app, url):
        super().__init__(application=app)
        self.url = url
        self.set_title("Phantom Forge IDE")
        self.set_default_size(1440, 900)
        self.set_decorated(False)

        css = b"window { background: #08080a; }"
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        rgba = Gdk.RGBA()
        rgba.parse(DARK_BG)

        # Ephemeral session keeps cookies clean per launch
        net_session = WebKit.NetworkSession.new_ephemeral()
        self.webview = WebKit.WebView(network_session=net_session)
        self.webview.set_background_color(rgba)
        self.webview.set_hexpand(True)
        self.webview.set_vexpand(True)

        settings = self.webview.get_settings()
        settings.set_enable_developer_extras(True)

        self.webview.connect("decide-policy", self._on_decide_policy)
        self.set_child(self.webview)
        self.connect("close-request", lambda *_: (app.quit(), False)[1])

        self._install_cookie_and_load(net_session)

    def _install_cookie_and_load(self, net_session):
        token = os.environ.get("PHANTOM_SESSION_TOKEN", "").strip()
        if not token:
            self.webview.load_uri(self.url)
            return

        cookie_manager = net_session.get_cookie_manager()
        if cookie_manager is None:
            self.webview.load_uri(self.url)
            return

        parsed = urlparse(self.url)
        host = parsed.hostname or "127.0.0.1"
        cookie = Soup.Cookie.new(SESSION_COOKIE_NAME, token, host, "/", -1)
        cookie.set_http_only(True)
        cookie.set_secure(False)
        try:
            cookie.set_same_site_policy(Soup.SameSitePolicy.STRICT)
        except Exception:
            pass

        def on_added(source, result):
            try:
                source.add_cookie_finish(result)
            except Exception as exc:
                print(f"phantom-ide-window: cookie warning: {exc}", file=sys.stderr)
            self.webview.load_uri(self.url)

        cookie_manager.add_cookie(cookie, None, on_added)

    def _on_decide_policy(self, webview, decision, decision_type):  # noqa: ARG002
        if decision_type in (
            WebKit.PolicyDecisionType.NAVIGATION_ACTION,
            WebKit.PolicyDecisionType.NEW_WINDOW_ACTION,
        ):
            try:
                uri = decision.get_navigation_action().get_request().get_uri()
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
        self.set_accels_for_action("app.quit", ["<Primary>q"])
        self.set_accels_for_action("app.toggle-fullscreen", ["F11"])

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)

        fs_action = Gio.SimpleAction.new("toggle-fullscreen", None)
        fs_action.connect("activate", self._toggle_fullscreen)
        self.add_action(fs_action)

    def do_activate(self):
        if self.window is None:
            self.window = PhantomWindow(self, self.url)
        self.window.present()

    def _toggle_fullscreen(self, *_args):
        if self.window is None:
            return
        if self.window.is_fullscreen():
            self.window.unfullscreen()
        else:
            self.window.fullscreen()


def main():
    app = PhantomApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
