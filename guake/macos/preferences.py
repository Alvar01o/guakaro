# SPDX-License-Identifier: GPL-2.0-or-later
"""Preferences which only exist on macOS."""

from gi.repository import Gtk

DURATION = 180


def animation_option(settings):
    """Check button to choose if the window slides"""
    settings = settings.general
    button = Gtk.CheckButton(label=_("Slide the window in and out"))
    button.set_active(settings.get_int("window-animation") > 0)
    button.connect(
        "toggled",
        lambda widget: settings.set_int("window-animation", DURATION * widget.get_active()),
    )
    return button
