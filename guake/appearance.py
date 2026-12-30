# SPDX-License-Identifier: GPL-2.0-or-later
"""Layout of the preferences window and of its Appearance page.

The widgets, their handlers and their settings are still those of prefs.glade. This only places
them, so that the changes of Guake in that file can still be merged.
"""

from gi.repository import Gdk
from gi.repository import GObject
from gi.repository import Gtk
from gi.repository import Pango

from guake.gsettings import get_system_monospace_font
from guake.theme_picker import ThemePicker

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

PADDING = 12

# What a day of work looks like, with every color at least once
SAMPLE = "\r\n".join(
    (
        "\033[1;34m~/projects/guakaro\033[0m \033[35mmain\033[0m \033[32m✓\033[0m",
        "\033[1;32m❯\033[0m git status --short",
        " \033[33mM\033[0m README.md   \033[32mA\033[0m  themes.py   \033[31mD\033[0m old.py",
        "\033[1;32m❯\033[0m ls",
        "\033[1;34mdocs\033[0m  \033[1;34msrc\033[0m  \033[36mlatest\033[0m@  \033[1;32mbuild.sh"
        "\033[0m*  README.md  \033[90m.gitignore\033[0m",
        "\033[1;32m❯\033[0m pytest",
        "\033[32m120 passed\033[0m, \033[33m2 skipped\033[0m, \033[91m0 failed\033[0m "
        "\033[90min 2.41s\033[0m",
        "\033[1;32m❯\033[0m ",
    )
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


class Card(Gtk.Box):
    """A group of settings, one per row: its name on the left and its control on the right"""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.get_style_context().add_class("card")

    def add_widget(self, widget):
        if self.get_children():
            self.add(Gtk.Separator())
        self.add(widget)

    def add_row(self, text, *controls):
        row = Gtk.Box(spacing=8, margin=8, margin_start=14, margin_end=14)
        row.set_size_request(-1, 30)
        row.pack_start(Gtk.Label(label=text, xalign=0), True, True, 0)
        for control in controls:
            if control.get_parent():
                control.get_parent().remove(control)
            control.set_property("margin", 0)
            control.set_halign(Gtk.Align.END)
            control.set_valign(Gtk.Align.CENTER)
            row.pack_start(control, False, False, 0)
        self.add_widget(row)
        return row

    def add_switch(self, text, check):
        """Show a check button of the interface of Guake as a switch"""
        switch = Gtk.Switch()
        check.bind_property(
            "active",
            switch,
            "active",
            GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
        )
        return self.add_row(text, switch)


class AppearancePage(Gtk.Box):
    """The theme comes first: the preview and the colors below change with it"""

    SCALE_WIDTH = 220

    def __init__(self, dialog):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=20)
        self.dialog = dialog
        self.get = dialog.get_widget
        self.add_section(_("Theme"), self.create_theme())
        self.add_section(_("Text"), self.create_text())
        self.add_section(_("Background"), self.create_background())

    def add_section(self, title, card):
        label = Gtk.Label(xalign=0, margin_top=8 if self.get_children() else 0)
        label.set_markup(f"<b>{title}</b>")
        self.add(label)
        self.add(card)

    def create_theme(self):
        card = Card()
        terminal = self.dialog.demo_terminal
        terminal.get_parent().remove(terminal)
        # The terminal has its own style, which goes before the one of the window
        provider = Gtk.CssProvider()
        provider.load_from_data(f"vte-terminal {{ padding: {PADDING}px; }}".encode())
        terminal.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        terminal.set_can_focus(False)
        terminal.feed(SAMPLE.encode())
        self.follow_settings(terminal)

        picker = ThemePicker(self.dialog.settings.styleFont, self.dialog.on_theme_changed)
        picker.set_property("margin", 10)
        card.add_widget(picker)
        card.add_widget(terminal)

        colors = Gtk.Grid(row_spacing=6, column_spacing=6, column_homogeneous=True)
        for index in range(16):
            colors.attach(self.create_swatch(index), index % 8, index // 8, 1, 1)
        row = Gtk.Box(spacing=24, margin=14)
        row.pack_start(colors, True, True, 0)
        main = Gtk.Grid(row_spacing=6, column_spacing=10)
        for position, (text, index) in enumerate(((_("Text"), 16), (_("Background"), 17))):
            main.attach(Gtk.Label(label=text, xalign=1), 0, position, 1, 1)
            main.attach(self.create_swatch(index), 1, position, 1, 1)
        row.pack_start(main, False, False, 0)
        card.add_widget(row)
        return card

    def create_swatch(self, index):
        button = self.get(f"palette_{index}")
        button.get_parent().remove(button)
        button.set_size_request(44, 26)
        button.get_style_context().add_class("swatch")
        button.set_tooltip_text(_("Change this color"))
        return button

    def create_text(self):
        card = Card()
        card.add_switch(_("Use the font of the system"), self.get("use_default_font"))
        card.add_row(_("Font"), self.get("font_style"))
        card.add_row(_("Line height"), self.scale("cell_height_scale"))
        card.add_row(_("Character width"), self.scale("cell_width_scale"))
        card.add_switch(_("Bold text"), self.get("allow_bold"))
        card.add_switch(_("Bright colors in bold text"), self.get("bold_is_bright"))
        card.add_row(_("Cursor shape"), self.get("cursor_shape"))
        card.add_row(_("Cursor blinking"), self.get("cursor_blink_mode"))
        return card

    def create_background(self):
        card = Card()
        card.add_row(_("Transparency"), self.scale("background_transparency"))
        image = self.get("background_image_filechooser").get_parent()
        card.add_row(_("Image"), image, self.get("background_image_layout_mode"))
        return card

    def scale(self, name):
        scale = self.get(name)
        scale.set_size_request(self.SCALE_WIDTH, -1)
        return scale

    def follow_settings(self, terminal):
        """Show in the preview the changes in the font and the cursor"""
        settings = self.dialog.settings

        def update(*_args):
            if settings.general.get_boolean("use-default-font"):
                font = get_system_monospace_font()
            else:
                font = settings.styleFont.get_string("style")
            terminal.set_font(Pango.FontDescription(font))
            terminal.set_property("cursor-shape", settings.style.get_int("cursor-shape"))
            terminal.set_allow_bold(settings.styleFont.get_boolean("allow-bold"))
            terminal.configure_terminal()
            lines = SAMPLE.count("\n") + 1
            terminal.set_size_request(-1, lines * terminal.get_char_height() + 2 * PADDING)

        handlers = [
            (group, group.connect("changed", update))
            for group in (settings.general, settings.styleFont, settings.style)
        ]
        self.connect("destroy", lambda _widget: [group.disconnect(id_) for group, id_ in handlers])
        update()
