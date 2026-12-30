# SPDX-License-Identifier: GPL-2.0-or-later
"""Window shown the first time Guakaro is opened."""

import subprocess

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk
from gi.repository import GdkPixbuf
from gi.repository import Gtk

from guake.common import pixmapfile
from guake.macos import application
from guake.macos import config_dir
from guake.macos.hotkeys import parse_accelerator
from guake.macos.settings import settings_file
from guake.recorder import SessionRecorder
from guake.recordings import DAYS_KEPT

SHORTCUTS = {
    "F12": "F12",
    "<Alt>space": "Option (⌥) + Space",
    "<Control>grave": "Control (⌃) + `",
    "<Primary><Shift>space": "Shift (⇧) + Command (⌘) + Space",
}
# Above the terminal, which is a floating window
WINDOW_LEVEL = application.FLOATING_WINDOW_LEVEL + 1


def is_first_run():
    """Neither the settings nor the tabs have ever been saved."""
    return not settings_file().exists() and not (config_dir() / "session.json").exists()


def function_keys_need_fn():
    """Unless the user changed it, F12 and the others control the volume, the brightness…"""
    result = subprocess.run(
        ["/usr/bin/defaults", "read", "-g", "com.apple.keyboard.fnState"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() != "1"


def describe_shortcut(accelerator, needs_fn):
    label = SHORTCUTS[accelerator]
    return f"fn + {label}" if accelerator == "F12" and needs_fn else label


class WelcomeWindow(Gtk.Window):
    def __init__(self, guake):
        super().__init__(title="Welcome to Guakaro", resizable=False)
        self.guake = guake
        self.settings = guake.settings
        self.set_position(Gtk.WindowPosition.CENTER)

        header = Gtk.Box(spacing=16)
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(pixmapfile("guake-128.png"))
        # Two pixels per point, to look sharp in Retina displays
        logo = Gdk.cairo_surface_create_from_pixbuf(pixbuf, 2, None)
        header.add(Gtk.Image.new_from_surface(logo))
        title = Gtk.Label(xalign=0)
        title.set_markup(
            "<span size='x-large' weight='bold'>Your terminal, one key away</span>\n"
            "Press the shortcut in any app to show it, and again to hide it."
        )
        header.add(title)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=24)
        content.add(header)
        label = Gtk.Label(xalign=0, margin_top=16)
        label.set_markup("<b>Shortcut</b>")
        content.add(label)

        needs_fn = function_keys_need_fn()
        current = self.settings.keybindingsGlobal.get_string("show-hide")
        self.shortcuts = {}
        group = None
        for accelerator in SHORTCUTS:
            if parse_accelerator(accelerator) is None:
                continue  # the keyboard does not have that key
            button = Gtk.RadioButton.new_with_label_from_widget(
                group, describe_shortcut(accelerator, needs_fn)
            )
            group = group or button
            button.set_active(accelerator == current)
            button.connect("toggled", self.on_shortcut_toggled, accelerator)
            self.shortcuts[accelerator] = button
            content.add(button)
        hint = Gtk.Label(label="You can choose any other in the preferences.", xalign=0)
        hint.get_style_context().add_class("dim-label")
        content.add(hint)

        self.login = Gtk.CheckButton(label="Open Guakaro when I log in", margin_top=12)
        self.login.set_active(self.settings.general.get_boolean("start-at-login"))
        content.add(self.login)

        self.record = Gtk.CheckButton(label="Record what every terminal shows")
        self.record.set_active(self.settings.general.get_boolean("record-terminals"))
        if SessionRecorder.is_supported():
            content.add(self.record)
            hint = Gtk.Label(
                label="To find an error that is no longer on the screen. It also saves any\n"
                "password or key that a command shows, in a private folder of this Mac\n"
                f"for {DAYS_KEPT} days.",
                xalign=0,
                margin_start=24,
            )
            hint.get_style_context().add_class("dim-label")
            content.add(hint)

        self.start = Gtk.Button(label="Start", halign=Gtk.Align.END, margin_top=8)
        self.start.get_style_context().add_class("suggested-action")
        self.start.set_can_default(True)
        self.start.connect("clicked", self.on_start)
        content.add(self.start)
        self.add(content)
        self.set_default(self.start)
        self.connect("destroy", self.on_destroy)

    def present_above(self):
        self.show_all()
        self.present()
        application.setup_window(self, on_top=True, level=WINDOW_LEVEL)
        application.activate()
        self.start.grab_focus()

    def on_shortcut_toggled(self, button, accelerator):
        if button.get_active():
            self.settings.keybindingsGlobal.set_string("show-hide", accelerator)

    def on_start(self, *args):
        self.destroy()
        if self.guake.hidden:
            self.guake.show()
        self.guake.set_terminal_focus()

    def on_destroy(self, *args):
        # Saving a setting also prevents this window from being shown again
        self.settings.general.set_boolean("start-at-login", self.login.get_active())
        self.settings.general.set_boolean("record-terminals", self.record.get_active())
