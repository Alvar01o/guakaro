# SPDX-License-Identifier: GPL-2.0-or-later
"""Preferences which only exist on macOS."""

from gi.repository import Gtk

DURATION = 180


def add_animation_option(dialog):
    """Add a check button next to the other options of the main window."""
    settings = dialog.settings.general
    button = Gtk.CheckButton(label=_("Slide the window in and out"))
    button.set_halign(Gtk.Align.START)
    button.set_active(settings.get_int("window-animation") > 0)
    button.connect(
        "toggled",
        lambda widget: settings.set_int("window-animation", DURATION * widget.get_active()),
    )
    grid = dialog.get_widget("window_ontop").get_parent()
    grid.attach_next_to(button, None, Gtk.PositionType.BOTTOM, 1, 1)
    button.show()
    return button
