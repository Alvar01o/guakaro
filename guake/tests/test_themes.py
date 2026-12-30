# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
import gi
import pytest

gi.require_version("Gdk", "3.0")
from gi.repository import Gdk

from guake import palettes
from guake.theme_picker import ThemePicker
from guake.theme_picker import is_dark
from guake.themes import COLLECTIONS
from guake.themes import THEMES

GRAY = 8
TEXT = 16
BACKGROUND = 17


def linear(color):
    values = [int(color[start:end], 16) / 255 for start, end in ((1, 3), (3, 5), (5, 7))]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]


def contrast(one, other):
    """Contrast of WCAG, from 1 to 21"""
    lights = []
    for color in (one, other):
        red, green, blue = linear(color)
        lights.append(0.2126 * red + 0.7152 * green + 0.0722 * blue + 0.05)
    return max(lights) / min(lights)


def difference(one, other):
    """Distance between two colors in Oklab, which is close to how they are seen"""
    points = []
    for color in (one, other):
        red, green, blue = linear(color)
        long = (0.4122214708 * red + 0.5363325363 * green + 0.0514459929 * blue) ** (1 / 3)
        medium = (0.2119034982 * red + 0.6806995451 * green + 0.1073969566 * blue) ** (1 / 3)
        short = (0.0883024619 * red + 0.2817188376 * green + 0.6299787005 * blue) ** (1 / 3)
        points.append(
            (
                0.2104542553 * long + 0.793617785 * medium - 0.0040720468 * short,
                1.9779984951 * long - 2.428592205 * medium + 0.4505937099 * short,
                0.0259040371 * long + 0.7827717662 * medium - 0.808675766 * short,
            )
        )
    return sum((a - b) ** 2 for a, b in zip(*points)) ** 0.5


@pytest.mark.parametrize("name", THEMES)
def test_theme_is_readable(name):
    colors = THEMES[name].split(":")
    background = colors[BACKGROUND]
    assert len(colors) == 18
    assert all(Gdk.RGBA().parse(color) for color in colors)
    assert contrast(colors[TEXT], background) >= 4.5
    assert contrast(colors[GRAY], background) >= 1.75
    # The yellow of a light theme can not be darker and still be yellow
    minimum = 2 if name in COLLECTIONS["light"] else 3
    assert min(contrast(color, background) for color in colors[1:7]) >= minimum


@pytest.mark.parametrize("name", THEMES)
def test_an_error_does_not_look_like_a_success(name):
    colors = THEMES[name].split(":")
    assert difference(colors[1], colors[2]) >= 0.17


def test_collections():
    assert len(THEMES) == sum(len(themes) for themes in COLLECTIONS.values()) >= 20
    for collection, themes in COLLECTIONS.items():
        assert list(themes) == sorted(themes)
        assert all(is_dark(palette) == (collection != "light") for palette in themes.values())


def test_themes_are_in_the_palettes():
    assert all(palettes.PALETTES[name] == palette for name, palette in THEMES.items())
    assert "Tango" in palettes.PALETTES


class FakeSettings:
    def __init__(self):
        self.values = {"palette": palettes.PALETTES["Tango"], "palette-name": "Tango"}
        self.handlers = {}

    def get_string(self, key):
        return self.values[key]

    def set_string(self, key, value):
        self.values[key] = value
        for signal, handler in list(self.handlers.values()):
            if signal == f"changed::{key}":
                handler(self, key)

    def connect(self, signal, handler):
        self.handlers[len(self.handlers)] = (signal, handler)
        return len(self.handlers) - 1

    def disconnect(self, handler_id):
        del self.handlers[handler_id]


class FakeKey:
    keyval = Gdk.KEY_Escape


@pytest.fixture
def picker():
    changes = []
    picker = ThemePicker(FakeSettings(), changes.append)
    picker.changes = changes
    picker.on_show(picker.get_popover())
    return picker


def select(picker, name):
    row = next(row for row in picker.list.get_children() if row.name == name)
    picker.list.select_row(row)


def test_selecting_a_theme_changes_all_the_colors(picker):
    select(picker, "Tokyo Night")
    assert picker.settings.values == {
        "palette": THEMES["Tokyo Night"],
        "palette-name": "Tokyo Night",
    }
    assert picker.sample.name == "Tokyo Night"
    assert picker.changes[-1] == THEMES["Tokyo Night"]


def test_escape_recovers_the_custom_colors(picker):
    custom = ":".join(["#123456"] * 18)
    picker.settings.set_string("palette", custom)
    picker.settings.set_string("palette-name", "Custom")
    picker.on_show(picker.get_popover())
    assert picker.settings.values["palette"] == custom
    select(picker, "Nord")
    picker.on_key(None, FakeKey)
    assert picker.settings.values == {"palette": custom, "palette-name": "Custom"}


def test_search(picker):
    picker.search.set_text("night tok")
    assert [row.name for row in picker.visible_rows()] == [
        "Tokyo Night",
        "Tokyo Night Storm",
        "Tokyo Night Day",
    ]
    picker.kinds["light"].set_active(True)
    picker.choose_first()
    assert picker.settings.values["palette-name"] == "Tokyo Night Day"


def test_enter_without_results_changes_nothing(picker):
    picker.search.set_text("there is no such theme")
    picker.choose_first()
    assert picker.settings.values["palette-name"] == "Tango"


def test_settings_do_not_call_a_closed_window(picker):
    picker.destroy()
    assert not picker.settings.handlers
