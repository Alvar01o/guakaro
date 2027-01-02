# SPDX-License-Identifier: GPL-2.0-or-later
"""A strip on top of each terminal which says what command it runs when its output is scrolled up.

The strips float over the window (a Gtk.Overlay around the main frame), so showing or hiding one
does not change the size of any terminal, and every panel of a split has its own. Clicking a strip
goes back to the end of the output of its terminal.
"""

import logging
import time

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import Pango

from guake import running
from guake.command_watcher import CommandWatcher
from guake.context import clean
from guake.context import read_arguments
from guake.utils import get_process_name

log = logging.getLogger(__name__)

SECONDS_BETWEEN_CHECKS = 1
CSS = b"""
.guakaro-running {
    padding: 3px 10px;
    background-color: #303030;
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.12);
    border-bottom: 1px solid rgba(128, 128, 128, 0.28);
}
.guakaro-running.guakaro-finished {
    background-color: mix(@theme_bg_color, #30a46c, 0.16);
}
.guakaro-running-dot { color: #f5a524; font-size: 70%; }
.guakaro-finished .guakaro-running-dot { color: #30a46c; }
.guakaro-running-time { font-size: 90%; opacity: 0.7; }
"""


def command_text(pid):
    arguments = read_arguments(pid)
    return clean(" ".join(arguments)) or clean(get_process_name(pid) or "")


class Strip(Gtk.EventBox):
    """The strip of one terminal"""

    def __init__(self, terminal):
        super().__init__(no_show_all=True, halign=Gtk.Align.START, valign=Gtk.Align.START)
        self.terminal = terminal
        self.width = 0
        self.dot = Gtk.Label(label="●")
        self.dot.get_style_context().add_class("guakaro-running-dot")
        self.text = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.time = Gtk.Label()
        self.time.get_style_context().add_class("guakaro-running-time")
        box = Gtk.Box(spacing=8)
        box.pack_start(self.dot, False, False, 0)
        box.pack_start(self.text, True, True, 0)
        box.pack_end(self.time, False, False, 0)
        self.add(box)
        box.show_all()
        self.get_style_context().add_class("guakaro-running")
        self.connect("button-press-event", self.on_click)

    def set_status(self, status):
        self.text.set_text(status.text)
        self.text.set_tooltip_text(status.text)
        duration = running.format_duration(status.seconds)
        self.time.set_text(f"{_('finished')} · {duration}" if status.finished else duration)
        style = self.get_style_context()
        if status.finished:
            style.add_class("guakaro-finished")
        else:
            style.remove_class("guakaro-finished")

    def on_click(self, *_args):
        """Go to the end of the output"""
        adjustment = self.terminal.get_vadjustment()
        adjustment.set_value(adjustment.get_upper() - adjustment.get_page_size())
        return True


class RunningStrip:
    def __init__(self, guake):
        self.guake = guake
        self.trackers = {}
        self.strips = {}
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        # The overlay goes between the window and the main frame, which keeps all its children
        window = guake.window
        self.overlay = Gtk.Overlay()
        window.remove(guake.mainframe)
        self.overlay.add(guake.mainframe)
        window.add(self.overlay)
        self.overlay.connect("size-allocate", lambda *_: GLib.idle_add(self.place_all))
        self.overlay.show()

    def enabled(self):
        return self.guake.settings.general.get_boolean("sticky-command")

    def place(self, strip):
        """Puts the strip at the top of the box of its terminal, with its width.

        A margin is used (not the get-child-position signal) because PyGObject does not pass back
        the allocation that a handler of that signal fills.
        """
        box = strip.terminal.get_parent()
        found = box.translate_coordinates(self.overlay, 0, 0) if box is not None else None
        if found is None:
            return
        width = max(box.get_allocated_width(), 1)
        if (strip.get_margin_start(), strip.get_margin_top(), strip.width) != (*found, width):
            strip.set_margin_start(found[0])
            strip.set_margin_top(found[1])
            strip.width = width
            strip.set_size_request(width, -1)

    def place_all(self):
        for strip in self.strips.values():
            if strip.get_visible():
                self.place(strip)
        return False

    def check(self):
        """Called every second. Returns True so that the timer goes on."""
        if not self.enabled():
            self.hide_all()
            self.trackers.clear()
            return True
        if self.guake.hidden:
            return True
        try:
            self.update()
        except Exception:  # pylint: disable=broad-except
            # Nothing here may break the terminals
            log.debug("running strip", exc_info=True)
            self.hide_all()
        return True

    def hide_all(self):
        for strip in self.strips.values():
            strip.hide()

    def update(self):
        now = time.monotonic()
        terminals = list(self.guake.notebook_manager.iter_terminals())
        self.trackers = {t: v for t, v in self.trackers.items() if t in terminals}
        for terminal in [t for t in self.strips if t not in terminals]:
            self.overlay.remove(self.strips.pop(terminal))
        for terminal in terminals:
            pid = CommandWatcher.foreground_process(terminal)
            status = self.trackers.setdefault(terminal, running.Tracker()).update(
                pid, lambda pid=pid: command_text(pid), now
            )
            adjustment = terminal.get_vadjustment()
            visible = (
                status is not None
                and terminal.get_mapped()
                and adjustment is not None
                and running.is_scrolled_up(
                    adjustment.get_value(), adjustment.get_page_size(), adjustment.get_upper()
                )
            )
            strip = self.strips.get(terminal)
            if not visible:
                if strip is not None:
                    strip.hide()
                continue
            if strip is None:
                strip = self.strips[terminal] = Strip(terminal)
                self.overlay.add_overlay(strip)
            strip.set_status(status)
            self.place(strip)
            strip.show()
