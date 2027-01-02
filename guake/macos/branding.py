# SPDX-License-Identifier: GPL-2.0-or-later
"""Name of the application in the interface, whose texts and translations come from Guake."""

from gi.repository import Gtk

from guake.macos import IS_MACOS
from guake.naming import NAME
from guake.naming import WEBSITE
from guake.naming import rename


def rename_widgets(widgets):
    for widget in widgets:
        if isinstance(widget, Gtk.AboutDialog):
            continue  # it gives credit to Guake
        if isinstance(widget, Gtk.Label):
            # Setting the text again would lose the markup and the mnemonics
            label = widget.get_label()
            if rename(label) != label:
                widget.set_label(rename(label))
        elif isinstance(widget, (Gtk.Button, Gtk.MenuItem)):
            if widget.get_label() and rename(widget.get_label()) != widget.get_label():
                widget.set_label(rename(widget.get_label()))
        elif isinstance(widget, Gtk.Window) and widget.get_title():
            widget.set_title(rename(widget.get_title()))
        if isinstance(widget, Gtk.Widget) and widget.get_tooltip_text():
            widget.set_tooltip_text(rename(widget.get_tooltip_text()))


def setup_about_dialog(dialog):
    dialog.set_title(f"About {NAME}")
    dialog.set_program_name(NAME)
    dialog.set_comments(
        f"A drop-down terminal for {'macOS' if IS_MACOS else 'Linux'}, based on Guake"
    )
    dialog.set_website(WEBSITE)
    dialog.set_website_label(WEBSITE)
    dialog.set_copyright(f"Guake, https://guake.github.io\n{dialog.get_copyright()}")
