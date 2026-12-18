#!/usr/bin/env python3
"""Nexora Online: GNOME tray internet monitor for Zorin OS."""
import time
import threading
import subprocess
from datetime import datetime

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("AppIndicator3", "0.1")
from gi.repository import Gtk, GLib, AppIndicator3

try:
    gi.require_version("Notify", "0.7")
    from gi.repository import Notify
    Notify.init("Nexora Online")
    NOTIFY_OK = True
except Exception:
    NOTIFY_OK = False

APP_ID = "nexora-online"
CHECK_EVERY = 8
PING_TARGETS = ["1.1.1.1", "8.8.8.8"]
HTTP_URL = "https://connectivitycheck.gstatic.com/generate_204"

class Monitor:
    def __init__(self):
        self.online = None
        self.last_change = time.time()
        self.online_since = None
        self.events = []
        self.indicator = AppIndicator3.Indicator.new(
            APP_ID, "network-offline", AppIndicator3.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self.menu = Gtk.Menu()
        self.status_item = Gtk.MenuItem(label="Checking internet…")
        self.status_item.set_sensitive(False)
        self.menu.append(self.status_item)
        self.duration_item = Gtk.MenuItem(label="Connection time: —")
        self.duration_item.set_sensitive(False)
        self.menu.append(self.duration_item)
        self.menu.append(Gtk.SeparatorMenuItem())
        self.history_item = Gtk.MenuItem(label="Recent connection changes")
        self.history_item.connect("activate", self.show_history)
        self.menu.append(self.history_item)
        self.menu.append(Gtk.SeparatorMenuItem())
        quit_item = Gtk.MenuItem(label="Quit Nexora Online")
        quit_item.connect("activate", lambda *_: Gtk.main_quit())
        self.menu.append(quit_item)
        self.menu.show_all()
        self.indicator.set_menu(self.menu)
        GLib.timeout_add_seconds(CHECK_EVERY, self.check)
        self.check()

    def internet_ok(self):
        # Test real internet reachability via HTTPS first, then ping fallback.
        try:
            r = subprocess.run(
                ["curl", "-fsS", "--max-time", "4", "-o", "/dev/null", HTTP_URL],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
            )
            if r.returncode == 0:
                return True
        except Exception:
            pass
        for host in PING_TARGETS:
            try:
                r = subprocess.run(
                    ["ping", "-c", "1", "-W", "2", host],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3
                )
                if r.returncode == 0:
                    return True
            except Exception:
                pass
        return False

    def notify(self, title, message):
        if NOTIFY_OK:
            try:
                n = Notify.Notification.new(title, message, "network-wired")
                n.show()
            except Exception:
                pass

    def check(self):
        online = self.internet_ok()
        now = time.time()
        if self.online is None:
            self.online = online
            self.last_change = now
            if online:
                self.online_since = now
                self.events.append((now, "Started online"))
        elif online != self.online:
            self.online = online
            self.last_change = now
            label = "Internet connected" if online else "Internet disconnected"
            self.events.append((now, label))
            self.events = self.events[-20:]
            if online:
                self.online_since = now
                self.notify("Nexora Online", "Internet connection is back.")
            else:
                self.online_since = None
                self.notify("Nexora Online", "Internet connection lost.")
        if online:
            self.indicator.set_icon_full("network-transmit-receive", "Internet online")
            self.status_item.set_label("Status: ONLINE")
            elapsed = int(now - (self.online_since or now))
            self.duration_item.set_label(f"Online for: {elapsed//3600}h {(elapsed%3600)//60}m")
        else:
            self.indicator.set_icon_full("network-offline", "Internet offline")
            self.status_item.set_label("Status: OFFLINE")
            self.duration_item.set_label("Connection time: offline")
        return True

    def show_history(self, *_):
        lines = [datetime.fromtimestamp(t).strftime("%H:%M:%S — ") + e for t, e in self.events[-10:]]
        dialog = Gtk.MessageDialog(
            None, Gtk.DialogFlags.MODAL, Gtk.MessageType.INFO, Gtk.ButtonsType.CLOSE,
            "Recent internet status changes"
        )
        dialog.format_secondary_text("\n".join(lines) if lines else "No connection changes recorded yet.")
        dialog.run()
        dialog.destroy()

Monitor()
Gtk.main()
