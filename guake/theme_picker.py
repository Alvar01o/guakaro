# SPDX-License-Identifier: GPL-2.0-or-later
"""A menu to choose the color theme, which shows the colors of each one."""

import math

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import Pango
from gi.repository import PangoCairo

from guake.palettes import PALETTES
from guake.themes import COLLECTIONS

FOREGROUND = 16
BACKGROUND = 17


def parse_colors(palette):
    """Return the colors of a palette. The oldest ones do not have text and background."""
    colors = []
    for text in palette.split(":"):
        color = Gdk.RGBA()
        color.parse(text)
        colors.append(color)
    if len(colors) <= BACKGROUND:
        colors = colors[:16] + [Gdk.RGBA(1, 1, 1, 1), Gdk.RGBA(0, 0, 0, 1)]
    return colors


def is_dark(palette):
    background = parse_colors(palette)[BACKGROUND]
    return 0.299 * background.red + 0.587 * background.green + 0.114 * background.blue < 0.5


class ThemeSample(Gtk.DrawingArea):
    """The name of a theme, written with its colors"""

    DOTS = range(1, 7)
    RADIUS = 5
    PADDING = 12

    def __init__(self, name, palette):
        super().__init__(visible=True, margin=2)
        self.set_size_request(320, 32)
        self.set_theme(name, palette)
        self.connect("draw", self.on_draw)

    def set_theme(self, name, palette):
        self.name = name
        self.colors = parse_colors(palette)
        self.queue_draw()

    def on_draw(self, _widget, context):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        radius = 6
        for x, y, corner in (
            (width - radius, radius, -1),
            (width - radius, height - radius, 0),
            (radius, height - radius, 1),
            (radius, radius, 2),
        ):
            context.arc(x, y, radius, corner * math.pi / 2, (corner + 1) * math.pi / 2)
        context.close_path()
        Gdk.cairo_set_source_rgba(context, self.colors[BACKGROUND])
        context.fill()

        step = self.RADIUS * 2 + 5
        dots = width - self.PADDING - step * len(self.DOTS)
        for index, color in enumerate(self.DOTS):
            context.arc(dots + step * index + self.RADIUS, height / 2, self.RADIUS, 0, 2 * math.pi)
            Gdk.cairo_set_source_rgba(context, self.colors[color])
            context.fill()

        layout = self.create_pango_layout(self.name)
        layout.set_width((dots - self.PADDING * 2) * Pango.SCALE)
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        context.move_to(self.PADDING, (height - layout.get_pixel_size()[1]) / 2)
        Gdk.cairo_set_source_rgba(context, self.colors[FOREGROUND])
        PangoCairo.show_layout(context, layout)
        return False


class ThemeRow(Gtk.ListBoxRow):
    def __init__(self, name, collection):
        super().__init__(visible=True)
        self.name = name
        self.collection = collection
        self.dark = is_dark(PALETTES[name])
        self.get_accessible().set_name(name)
        self.add(ThemeSample(name, PALETTES[name]))


class ThemePicker(Gtk.MenuButton):
    """A button with the current theme, which opens the list of them.

    Moving through the list applies each theme, so it can be seen in the terminal. Escape goes back
    to the one there was.
    """

    def __init__(self, settings, on_change):
        super().__init__(visible=True)
        self.settings = settings
        self.on_change = on_change
        self.initial = None

        self.sample = ThemeSample("", settings.get_string("palette"))
        content = Gtk.Box(spacing=8, visible=True)
        content.pack_start(self.sample, True, True, 0)
        content.pack_start(
            Gtk.Image(icon_name="pan-down-symbolic", icon_size=Gtk.IconSize.BUTTON, visible=True),
            False,
            False,
            0,
        )
        self.add(content)
        self.set_popover(self.create_popover())
        self.update()

        handlers = [
            settings.connect(f"changed::{key}", lambda *_args: self.update())
            for key in ("palette", "palette-name")
        ]
        self.connect("destroy", lambda _widget: [settings.disconnect(id_) for id_ in handlers])

    def create_popover(self):
        self.search = Gtk.SearchEntry(placeholder_text=_("Search themes"))
        self.search.connect("search-changed", lambda _entry: self.filter())
        self.search.connect("activate", lambda _entry: self.choose_first())
        self.search.connect("key-press-event", self.on_search_key)

        kinds = Gtk.ButtonBox(layout_style=Gtk.ButtonBoxStyle.EXPAND)
        self.kinds = {}
        group = None
        for kind, label in (("all", _("All")), ("dark", _("Dark")), ("light", _("Light"))):
            button = Gtk.RadioButton.new_with_label_from_widget(group, label)
            button.set_mode(False)
            button.connect("toggled", lambda widget: widget.get_active() and self.filter())
            kinds.add(button)
            self.kinds[kind] = button
            group = group or button

        self.list = Gtk.ListBox(activate_on_single_click=True)
        self.list.get_style_context().add_class("theme-list")
        self.list.set_filter_func(self.is_visible_row)
        self.list.set_header_func(self.set_header)
        self.list.set_placeholder(Gtk.Label(label=_("No themes found"), margin=24, visible=True))
        rest = set(PALETTES)
        for collection, themes in COLLECTIONS.items():
            for name in themes:
                self.list.add(ThemeRow(name, collection))
            rest -= set(themes)
        for name in sorted(rest, key=str.lower):
            self.list.add(ThemeRow(name, "classic"))
        self.list.connect("row-selected", self.on_selected)
        self.list.connect("row-activated", lambda _list, _row: self.close())

        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scroll.set_size_request(-1, 280)
        self.scroll.add(self.list)

        bar = Gtk.Box(spacing=8)
        bar.pack_start(self.search, True, True, 0)
        bar.pack_start(kinds, False, False, 0)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=8)
        box.pack_start(bar, False, False, 0)
        box.pack_start(self.scroll, True, True, 0)
        box.show_all()

        popover = Gtk.Popover()
        popover.add(box)
        popover.connect("show", self.on_show)
        popover.connect("key-press-event", self.on_key)
        return popover

    def close(self):
        self.get_popover().popdown()

    def update(self):
        """Show the current theme in the button"""
        name = self.settings.get_string("palette-name")
        palette = self.settings.get_string("palette")
        name = name if name in PALETTES else _("Custom")
        self.sample.set_theme(name, palette)
        self.get_accessible().set_name(name)
        self.on_change(palette)

    def set_theme(self, name, palette):
        self.settings.set_string("palette", palette)
        self.settings.set_string("palette-name", name)

    def visible_rows(self):
        return [row for row in self.list.get_children() if self.is_visible_row(row)]

    def choose_first(self):
        """Enter in the search takes its first result"""
        rows = self.visible_rows()
        if self.search.get_text().strip():
            if not rows:
                return
            self.list.select_row(rows[0])
        self.close()

    def is_visible_row(self, row):
        words = self.search.get_text().lower().split()
        kind = self.kinds["all"].get_active() or self.kinds["dark"].get_active() == row.dark
        return kind and all(word in row.name.lower() for word in words)

    @staticmethod
    def set_header(row, before):
        if before is not None and before.collection == row.collection:
            row.set_header(None)
            return
        title, description = {
            "cool": (_("Cool"), _("Blue and violet, with soft colors")),
            "neutral": (_("Neutral"), _("Blacks and grays, with bright colors")),
            "natural": (_("Natural"), _("Tones of earth and forest")),
            "light": (_("Light"), _("For well-lit places")),
            "classic": (_("Classic"), _("All those of Guake")),
        }[row.collection]
        header = Gtk.Box(spacing=8, margin=6, margin_top=12, visible=True)
        label = Gtk.Label(visible=True)
        label.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
        header.add(label)
        label = Gtk.Label(label=description, visible=True)
        label.get_style_context().add_class("dim-label")
        header.add(label)
        row.set_header(header)

    def filter(self):
        self.list.invalidate_filter()
        self.list.invalidate_headers()
        self.scroll.get_vadjustment().set_value(0)

    def on_show(self, popover):
        # On the right, so that the preview below the button can still be seen
        area = Gdk.Rectangle()
        area.x, area.width = self.get_allocated_width() - 40, 40
        area.height = self.get_allocated_height()
        popover.set_pointing_to(area)

        self.search.set_text("")
        self.kinds["all"].set_active(True)
        self.filter()
        self.search.grab_focus()

        name = self.settings.get_string("palette-name")
        # Without this, selecting its row would replace the colors with those of the list
        self.initial = None
        self.list.unselect_all()
        for row in self.list.get_children():
            if row.name == name:
                self.list.select_row(row)
                # The rows have no position until the list has been drawn
                GLib.idle_add(self.scroll_to, row)
        self.initial = (name, self.settings.get_string("palette"))

    def scroll_to(self, row):
        position = row.translate_coordinates(self.list, 0, 0)
        if position:
            self.scroll.get_vadjustment().set_value(position[1] - 100)
        return GLib.SOURCE_REMOVE

    def on_selected(self, _list, row):
        if row is not None and self.initial is not None:
            self.set_theme(row.name, PALETTES[row.name])

    def on_search_key(self, _entry, event):
        """The down arrow goes from the search to the list"""
        if event.keyval != Gdk.KEY_Down:
            return False
        rows = self.visible_rows()
        if rows:
            row = self.list.get_selected_row()
            row = row if row in rows else rows[0]
            self.list.select_row(row)
            row.grab_focus()
        return True

    def on_key(self, _popover, event):
        if event.keyval != Gdk.KEY_Escape:
            return False
        self.set_theme(*self.initial)
        self.close()
        return True
