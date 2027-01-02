# pylint: disable=redefined-outer-name
from types import SimpleNamespace

import pytest

from guake.macos import IS_MACOS
from guake.split_utils import FocusMover

WIDTH, HEIGHT = 1000, 600


class FakeTerminal:
    """A terminal inside of a box that occupies a rectangle of the window"""

    def __init__(self, x, y, width, height):
        self.rect = (x, y, width, height)
        self.focused = False
        self.root = None
        box = SimpleNamespace(
            get_allocation=lambda: SimpleNamespace(width=width, height=height),
            translate_coordinates=lambda _window, _x, _y: (x, y),
            get_root_box=lambda: self.root,
        )
        self.get_parent = lambda: box

    def grab_focus(self):
        self.focused = True


@pytest.fixture
def grid():
    """Two columns, and two rows in the one on the right. The terminals have no gaps."""
    left = FakeTerminal(0, 0, 500, 600)
    top_right = FakeTerminal(500, 0, 500, 300)
    bottom_right = FakeTerminal(500, 300, 500, 300)
    terminals = [left, top_right, bottom_right]
    root = SimpleNamespace(iter_terminals=lambda: iter(terminals))
    for terminal in terminals:
        terminal.root = root
    mover = FocusMover(SimpleNamespace(get_size=lambda: (WIDTH, HEIGHT)))
    return mover, left, top_right, bottom_right


def focused(*terminals):
    return [terminal.focused for terminal in terminals]


def test_goes_to_the_terminal_on_the_right_and_on_the_left(grid):
    mover, left, top_right, bottom_right = grid
    assert mover.move_right(left)
    assert focused(left, top_right, bottom_right) == [False, True, False]
    top_right.focused = False
    assert mover.move_left(bottom_right)
    assert focused(left, top_right, bottom_right) == [True, False, False]


def test_goes_up_and_down_in_the_column_that_is_split(grid):
    mover, _, top_right, bottom_right = grid
    assert mover.move_down(top_right)
    assert bottom_right.focused
    assert mover.move_up(bottom_right)
    assert top_right.focused


@pytest.mark.parametrize(
    "move, terminal",
    [
        ("move_left", 0),  # the left edge of the window
        ("move_right", 1),  # the right edge
        ("move_up", 1),  # the top edge
        ("move_down", 2),  # the bottom edge
        ("move_up", 0),  # a terminal without anything above it
        ("move_down", 0),
    ],
)
def test_returns_false_when_there_is_nothing_in_that_direction(grid, move, terminal):
    mover = grid[0]
    assert getattr(mover, move)(grid[1 + terminal]) is False
    assert not any(focused(*grid[1:]))


def test_a_single_terminal_never_takes_the_key():
    only = FakeTerminal(0, 0, WIDTH, HEIGHT)
    only.root = SimpleNamespace(iter_terminals=lambda: iter([only]))
    mover = FocusMover(SimpleNamespace(get_size=lambda: (WIDTH, HEIGHT)))
    assert not any(getattr(mover, move)(only) for move in ("move_left", "move_right"))
    assert not any(getattr(mover, move)(only) for move in ("move_up", "move_down"))


def test_the_arrows_with_control_are_the_default_shortcuts():
    from gi.repository import Gio

    from guake.paths import SCHEMA_DIR

    source = Gio.SettingsSchemaSource.new_from_directory(SCHEMA_DIR, None, False)
    schema = source.lookup("guake.keybindings.local", False)
    for direction in ("up", "down", "left", "right"):
        default = schema.get_key(f"focus-terminal-{direction}").get_default_value().get_string()
        # The Mac keeps its own shortcuts, from its override file
        expected = "<Primary><Alt>" if IS_MACOS else "<Control>"
        assert default == f"{expected}{direction.capitalize()}"
