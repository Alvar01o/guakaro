# SPDX-License-Identifier: GPL-2.0-or-later
"""Layout of the preferences window.

The widgets, their handlers and their settings are still those of prefs.glade. This only places
them, so that the changes of Guake in that file can still be merged.
"""

from gi.repository import GLib
from gi.repository import GObject
from gi.repository import Gdk
from gi.repository import Gio
from gi.repository import Gtk

CSS = b"""
.guakaro-preferences notebook,
.guakaro-preferences notebook > stack,
.guakaro-preferences notebook > header {
  border: none;
  box-shadow: none;
  background: none;
}
.guakaro-preferences notebook > header {
  padding: 10px;
  background-color: alpha(currentColor, 0.05);
}
.guakaro-preferences notebook > header tab {
  min-height: 20px;
  margin: 1px 0;
  padding: 7px 14px 7px 10px;
  border: none;
  border-radius: 7px;
  box-shadow: none;
  background: none;
}
.guakaro-preferences notebook > header tab:hover {
  background-color: alpha(currentColor, 0.07);
}
.guakaro-preferences notebook > header tab:checked {
  color: @theme_selected_fg_color;
  background-color: @theme_selected_bg_color;
}
.guakaro-preferences .card {
  border: 1px solid alpha(currentColor, 0.1);
  border-radius: 10px;
  background-color: alpha(currentColor, 0.04);
}
.guakaro-preferences .card > separator {
  background-color: alpha(currentColor, 0.08);
}
.guakaro-preferences .theme-list row {
  padding: 1px;
  border-radius: 8px;
}
.guakaro-preferences .swatch {
  min-width: 0;
  min-height: 0;
  padding: 0;
  border: none;
  border-radius: 6px;
  box-shadow: none;
  background: none;
}
.guakaro-preferences .swatch colorswatch,
.guakaro-preferences .swatch colorswatch > overlay {
  border-radius: 6px;
}
"""

ICONS = (
    "preferences-system-symbolic",
    "video-display-symbolic",
    "utilities-terminal-symbolic",
    "view-continuous-symbolic",
    "applications-graphics-symbolic",
    "input-keyboard-symbolic",
    "document-open-symbolic",
    "system-run-symbolic",
    "applications-engineering-symbolic",
)


def set_up_window(dialog):
    """Leave only the pages, with their names in a side bar"""
    window = dialog.get_widget("config-window")
    window.get_style_context().add_class("guakaro-preferences")
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        window.get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    # The title bar already has the name and the close button
    notebook = dialog.get_widget("tabs")
    content = notebook.get_parent()
    content.set_property("margin", 0)
    for box, page in ((content, notebook), (content.get_parent(), content)):
        for child in box.get_children():
            if child is not page:
                child.destroy()
    window.connect_after("key-press-event", close_with_keyboard)

    for index, icon in enumerate(ICONS[: notebook.get_n_pages()]):
        page = notebook.get_nth_page(index)
        text = notebook.get_tab_label(page).get_text()
        label = Gtk.Box(spacing=10)
        label.add(Gtk.Image(icon_name=icon, icon_size=Gtk.IconSize.MENU))
        label.add(Gtk.Label(label=text))
        label.show_all()
        notebook.set_tab_label(page, label)


def close_with_keyboard(window, event):
    command = event.state & window.get_modifier_mask(Gdk.ModifierIntent.PRIMARY_ACCELERATOR)
    if event.keyval == Gdk.KEY_Escape or (command and event.keyval == Gdk.KEY_w):
        window.destroy()
        return True
    return False


def plain(text):
    """Text of a label or a check button, without its shortcut and its colon"""
    return text.replace("_", "").strip().rstrip(":")


class Card(Gtk.Box):
    """A group of settings, one per row: its name on the left and its control on the right"""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.get_style_context().add_class("card")

    def add_widget(self, widget):
        if self.get_children():
            self.add(Gtk.Separator())
        self.add(widget)

    def add_row(self, text, *controls, description=None):
        row = Gtk.Box(spacing=16, margin=8, margin_start=14, margin_end=14)
        row.set_size_request(-1, 30)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        texts.add(Gtk.Label(label=text, xalign=0, wrap=True))
        if description:
            label = Gtk.Label(xalign=0, wrap=True, max_width_chars=50)
            label.set_markup(f"<small>{GLib.markup_escape_text(description)}</small>")
            label.get_style_context().add_class("dim-label")
            texts.add(label)
        row.pack_start(texts, True, True, 0)
        box = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
        for control in controls:
            if control.get_parent():
                control.get_parent().remove(control)
            control.set_property("margin", 0)
            control.set_valign(Gtk.Align.CENTER)
            box.pack_start(control, False, False, 0)
        row.pack_start(box, False, False, 0)
        self.add_widget(row)
        return row

    def add_switch(self, text, check, description=None):
        """Show a check button of the interface of Guake as a switch"""
        switch = Gtk.Switch()
        switch.check = check
        check.bind_property(
            "active",
            switch,
            "active",
            GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
        )
        row = self.add_row(text or plain(check.get_label()), switch, description=description)
        check.bind_property("sensitive", row, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        return row

    def add_setting(self, text, settings, key, description=None):
        """A switch for a setting which is not in the interface of Guake"""
        switch = Gtk.Switch()
        settings.bind(key, switch, "active", Gio.SettingsBindFlags.DEFAULT)
        return self.add_row(text, switch, description=description)

    def add_text(self, text):
        label = Gtk.Label(label=text, xalign=0, wrap=True, margin=14)
        label.set_max_width_chars(70)
        self.add_widget(label)


class Page(Gtk.Box):
    """A column of cards with a title each"""

    SCALE_WIDTH = 220

    def __init__(self, dialog):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=20)
        self.dialog = dialog
        self.get = dialog.get_widget

    def add_section(self, title, card):
        label = Gtk.Label(xalign=0, margin_top=8 if self.get_children() else 0)
        label.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
        self.add(label)
        self.add(card)

    def scale(self, name):
        scale = self.get(name)
        scale.set_size_request(self.SCALE_WIDTH, -1)
        return scale

    def percentage(self, scale):
        """Show the value of a scale from 0 to 100"""
        scale.set_size_request(self.SCALE_WIDTH + 40, -1)
        scale.set_digits(0)
        scale.set_draw_value(True)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        scale.connect("format-value", lambda _scale, value: f"{value:.0f} %")
        return scale


def replace_page(dialog, index, page):
    """Put a page in the place of the one of prefs.glade"""
    viewport = dialog.get_widget("tabs").get_nth_page(index).get_child()
    viewport.remove(viewport.get_child())
    viewport.add(page)
