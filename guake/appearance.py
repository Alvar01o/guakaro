# SPDX-License-Identifier: GPL-2.0-or-later
"""The Appearance page of the preferences"""

from gi.repository import Gio
from gi.repository import Gtk
from gi.repository import Pango

from guake.gsettings import get_system_monospace_font
from guake.prefs_layout import Card
from guake.prefs_layout import Page
from guake.theme_picker import ThemePicker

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


class AppearancePage(Page):
    """The theme comes first: the preview and the colors below change with it"""

    def __init__(self, dialog):
        super().__init__(dialog)
        self.add_section(_("Theme"), self.create_theme())
        self.add_section(_("Text"), self.create_text())
        self.add_section(_("Background"), self.create_background())
        self.add_section(_("Highlighted words"), self.create_highlight())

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
        card.add_row(_("Transparency"), self.percentage(self.get("background_transparency")))
        image = self.get("background_image_filechooser").get_parent()
        card.add_row(_("Image"), image, self.get("background_image_layout_mode"))

        general = self.dialog.settings.general
        opacity = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        general.bind(
            "background-image-opacity",
            opacity.get_adjustment(),
            "value",
            Gio.SettingsBindFlags.DEFAULT,
        )
        row = card.add_row(_("Image opacity"), self.percentage(opacity))

        def update(*_args):
            row.set_sensitive(bool(general.get_string("background-image-file")))

        handler = general.connect("changed::background-image-file", update)
        self.connect("destroy", lambda _page: general.disconnect(handler))
        update()
        return card

    def create_highlight(self):
        card = Card()
        general = self.dialog.settings.general
        card.add_setting(
            _("Highlight words in the terminal"),
            general,
            "highlight-words",
            _("Separated by commas. The ones in lower case match any case."),
        )
        for text, color in ((_("Red"), "red"), (_("Yellow"), "yellow"), (_("Green"), "green")):
            entry = Gtk.Entry(width_chars=36)
            general.bind(f"highlight-{color}", entry, "text", Gio.SettingsBindFlags.DEFAULT)
            row = card.add_row(text, entry)
            general.bind("highlight-words", row, "sensitive", Gio.SettingsBindFlags.GET)
        return card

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
